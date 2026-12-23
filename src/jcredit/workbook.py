"""Read the official FO-001 application workbook (登録申請書類一式, .xlsx).

Columns are found by heading, so the current form and the older official example
both load. Excel must have saved the file once, or calculated cells are empty.
"""

import re
import unicodedata
from dataclasses import dataclass, field
from datetime import date, datetime
from pathlib import Path
from typing import BinaryIO

import openpyxl

PLACE = ("municipality", "district", "lot", "rinpan", "shohan", "branch",
         "other1", "other2", "other3", "other4", "other5")
# (heading group, heading) on rows 7 and 8 of the plot sheet. ① and ② are read as [1] and [2].
COLUMNS = {
    ("", "モニタリングエリアグループ"): "group", ("", "モニタリングプロット設定"): "plot_mark",
    ("", "面積"): "area", ("", "樹種"): "species", ("", "林齢"): "age",
    ("[1]", "施業種"): "done_type", ("[1]", "年度"): "done_year", ("[1]", "面積"): "done_area",
    ("[2]", "施業種"): "planned_type", ("[2]", "年度"): "planned_year", ("[2]", "面積"): "planned_area",
    ("クレジット", "施業種"): "used_type", ("クレジット", "施業実施"): "used_year", ("クレジット", "施業面積"): "used_area",
    ("クレジット", "完了"): "ready_year", ("クレジット", "保護計画"): "ready_year",
    ("クレジット", "【面積"): "area_basis", ("クレジット", "根拠"): "area_source",
    ("地位", "地位"): "site", ("地位", "実測値"): "site_basis", ("地位", "根拠"): "site_source",
    ("", "重複の有無"): "overlap",
}
CIRCLES = ("○", "〇")
NUMBERS = {"area", "age", "done_year", "done_area", "planned_year", "planned_area", "used_year",
           "used_area", "ready_year"}


@dataclass
class Plot:
    row: int
    values: dict
    cells: dict

    def __getitem__(self, name: str):
        return self.values.get(name)

    @property
    def place(self) -> tuple:
        return tuple(self.values.get(name) or "" for name in PLACE)


@dataclass
class Workbook:
    plots: list[Plot]
    sheet: str
    age_year: int | None
    period: tuple[date, date] | None
    volumes: dict[str, dict[int, float]] = field(default_factory=dict)
    growth: dict[str, dict[int, float]] = field(default_factory=dict)
    calculated: dict[int, tuple] = field(default_factory=dict)
    calculated_sheet: str = ""
    summary: dict[int, dict[str, float]] = field(default_factory=dict)
    summary_sheet: str = ""
    older_form: bool = False


def text(value) -> str:
    if value is None:
        return ""
    if isinstance(value, float) and value.is_integer():
        value = int(value)
    return unicodedata.normalize("NFKC", str(value)).strip()


def number(value) -> float | None:
    if isinstance(value, bool) or value is None:
        return None
    try:
        return float(text(value).replace(",", ""))
    except ValueError:
        return None


def find_sheet(book, *parts):
    names = [name for name in book.sheetnames if all(part in name for part in parts)]
    return book[names[0]] if names else None


def rows(sheet, first, last, width):
    return [list(row) for row in sheet.iter_rows(min_row=first, max_row=last, max_col=width, values_only=True)]


def map_columns(group_row: list, head_row: list) -> dict[int, str]:
    columns, group = {}, ""
    for index, (top, head) in enumerate(zip(group_row, head_row)):
        top, head = text(top), text(head)
        group = top or group
        label = head or top
        if not label:
            continue
        for (section, start), name in COLUMNS.items():
            section = unicodedata.normalize("NFKC", section)
            in_section = group.startswith(section) if section else not head
            # The first plain "地位" column also carries the group heading.
            if in_section and unicodedata.normalize("NFKC", start) in label and name not in columns.values():
                columns[index] = name
                break
    places = next(i for i, top in enumerate(group_row) if "土地の所在" in text(top))
    columns.update({places + offset: name for offset, name in enumerate(PLACE)})
    return columns


def read_plots(sheet) -> tuple[list[Plot], int | None]:
    # NFKC turns ① into 1, so keep the circled digits apart before normalising.
    head = [[(value.replace("①", "[1]").replace("②", "[2]") if isinstance(value, str) else value)
             for value in row] for row in rows(sheet, 5, 8, 40)]
    columns = map_columns(head[2], head[3])
    missing = {"area", "species", "age", "used_type", "used_year", "used_area", "site"} - set(columns.values())
    if missing:
        raise ValueError(f"{sheet.title}: columns not found: {sorted(missing)}")
    reference = [number(head[0][i + 1]) or number(head[0][i + 2]) for i, value in enumerate(head[0][:-2])
                 if text(value).startswith("林齢は")]
    plots = []
    for offset, row in enumerate(rows(sheet, 10, 1100, 40)):
        values = {name: (number(row[i]) if name in NUMBERS else text(row[i])) for i, name in columns.items()}
        entered = [value for name, value in values.items() if name != "overlap" and value not in ("", None)]
        if not entered or not text(row[0]).isdecimal():
            continue
        cells = {name: f"{openpyxl.utils.get_column_letter(i + 1)}{offset + 10}" for i, name in columns.items()}
        plots.append(Plot(offset + 10, values, cells))
    return plots, int(reference[0]) if reference and reference[0] else None


def read_growth(sheet) -> tuple[dict, dict]:
    """Return stem volume and yearly growth by "species + site" and age."""
    table = rows(sheet, 8, 164, 82)
    yearly = text(table[0][5]) in CIRCLES
    volumes, growth = {}, {}
    for index, name in enumerate(table[4]):
        if index == 0 or not text(name):
            continue
        shift = 0 if yearly else 2
        key = text(name).replace(" ", "")
        volumes[key], growth[key] = {}, {}
        for row in table[7:]:
            age = number(row[0])
            if age is None:
                continue
            for target, value in ((volumes, row[index + shift]), (growth, row[index + shift + 1])):
                if number(value) is not None:
                    target[key][int(age)] = number(value)
    return volumes, growth


def as_date(value) -> date | None:
    return value.date() if isinstance(value, datetime) else None


def load(path: Path | BinaryIO) -> Workbook:
    book = openpyxl.load_workbook(path, data_only=True, read_only=True)
    try:
        sheet = find_sheet(book, "【吸収量（育成林", "情報記入シート")
        if sheet is None:
            raise ValueError("This is not an FO-001 application workbook: the plot sheet is missing")
        plots, age_year = read_plots(sheet)
        result = Workbook(plots, sheet.title, age_year, None, older_form="算定用" in sheet.title)
        if summary := find_sheet(book, "6.吸収量の算定方法"):
            result.summary_sheet = summary.title
            top = rows(summary, 1, 60, 8)
            start, end = as_date(top[2][4]), as_date(top[2][6])
            result.period = (start, end) if start and end and start.year > 1900 else None
            for row in top[18:]:
                if match := re.fullmatch(r"(\d{4})年度", text(row[1])):
                    figures = [number(value) for value in row[2:6]]
                    if None not in figures:
                        result.summary[int(match[1])] = dict(zip(("baseline", "gross", "emissions", "net"), figures))
        if table := find_sheet(book, "幹材積量算定シート_育成林"):
            result.volumes, result.growth = read_growth(table)
        if calculated := find_sheet(book, "（自動計算）吸収量（育成林）"):
            result.calculated_sheet = calculated.title
            for row in rows(calculated, 3, 41, 7):
                if number(row[1]) and number(row[4]) is not None:
                    result.calculated[int(number(row[1]))] = tuple(number(value) or 0.0 for value in row[2:5])
        return result
    finally:
        book.close()
