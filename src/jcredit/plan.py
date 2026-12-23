"""Extract a J-Credit forest project plan (standard form) with page references."""

import re
import unicodedata
from dataclasses import dataclass, field
from datetime import date
from pathlib import Path

import pdfplumber

YEAR_ROW = re.compile(r"^(\d{4})年度$")
DATE = re.compile(r"(令和)?\s*(\d{1,4})\s*[年/]\s*(\d{1,2})\s*[月/]\s*(\d{1,2})\s*日?")
SUMMARY = ("baseline", "gross", "emissions", "net")


@dataclass
class Page:
    text: str
    tables: list


@dataclass
class Fact:
    value: object
    page: int
    quote: str


@dataclass
class Plan:
    methodology: Fact | None = None
    period: Fact | None = None
    agreement_end: Fact | None = None
    stated_net_total: Fact | None = None
    conditions: list[Fact] = field(default_factory=list)
    schedule: dict[str, Fact] = field(default_factory=dict)
    yearly: dict[int, dict[str, float]] = field(default_factory=dict)
    yearly_pages: dict[str, int] = field(default_factory=dict)


def clean(text: str | None) -> str:
    return unicodedata.normalize("NFKC", text or "")


def number(text: str) -> float | None:
    text = text.replace(",", "").strip()
    return float(text) if re.fullmatch(r"-?\d+(\.\d+)?", text) else None


def dates(text: str) -> list[date]:
    found = []
    for era, year, month, day in DATE.findall(text):
        year = int(year) + (2018 if era else 0)
        if year >= 1900 and 1 <= int(month) <= 12 and 1 <= int(day) <= 31:
            found.append(date(year, int(month), int(day)))
    return found


def read_pages(path: Path) -> list[Page]:
    with pdfplumber.open(path) as pdf:
        return [Page(clean(sheet.extract_text()),
                     [[[clean(cell).replace("\n", "") for cell in row] for row in table]
                      for table in sheet.extract_tables()]) for sheet in pdf.pages]


def read_schedule(table: list, page: int, plan: Plan) -> None:
    header = next((row for row in table if row[0] == "施業種"), None)
    if header is None or not all(re.fullmatch(r"\d{4}", cell) for cell in header[2:] if cell):
        return  # many plans use their own layout; leave the schedule missing
    years = [int(cell) for cell in header[2:] if cell]
    work = None
    for row in table[table.index(header) + 1:]:
        work = row[0] or work
        if row[1] == "小計":
            areas = dict(zip(years, (number(cell) or 0.0 for cell in row[2:])))
            plan.schedule[work] = Fact(areas, page, f"{work} 小計 " + " ".join(row[2:]))


def yearly_columns(header: list[str]) -> dict[int, str]:
    """Name the columns of a yearly table from its headings, not its width."""
    if "ベースライン" in header[1]:
        return dict(enumerate(SUMMARY, 1)) if len(header) == 5 else {}
    # Continuation pages can lose a merged column, so take the total from the end.
    if "排出量" in header[-1]:
        return {-1: "emissions_detail"}
    if "総吸収量" in header[-1]:
        return {-1: "gross_detail"}
    return {}


def read_yearly(table: list, page: int, columns: dict[int, str], plan: Plan) -> dict[int, str]:
    """Read one table. A table without a heading continues the previous one."""
    for row in table:
        label = row[0].strip()
        if label == "年度":
            columns = yearly_columns(row)
            continue
        match = YEAR_ROW.match(label)
        if match or label == "合計":
            for index, name in columns.items():
                value = number(row[index]) if index < len(row) else None
                if value is None:
                    continue
                if match:
                    plan.yearly.setdefault(int(match[1]), {})[name] = value
                    plan.yearly_pages.setdefault(name, page)
                elif name == "net":
                    plan.stated_net_total = Fact(value, page, f"合計 {row[index]}")
    return columns


def read_conditions(pages: list[Page], plan: Plan) -> None:
    """Keep section 2.5 as text per page. Labels sit beside the wrong lines too often to split it."""
    inside = False
    for index, page in enumerate(pages, 1):
        text = page.text
        if not inside:
            start = re.search(r"2\.5\s*方法論への適用条件", text)
            if not start:
                continue
            inside, text = True, text[start.start():]
        end = re.search(r"2\.6\s*モニタリング", text)
        plan.conditions.append(Fact("".join(text[:end.start() if end else None].split()), index, "2.5 方法論への適用条件"))
        if end:
            return


def parse(pages: list[Page]) -> Plan:
    plan, columns = Plan(), {}
    for index, page in enumerate(pages, 1):
        if plan.methodology is None and (m := re.search(r"FO-001\s*Ver\.?\s*(\d+\.\d+)", page.text, re.I)):
            plan.methodology = Fact(m[1], index, m[0])
        for table in page.tables:
            read_schedule(table, index, plan)
            columns = read_yearly(table, index, columns, plan)
            for row in table:
                line = " ".join(cell for cell in row if cell)
                if plan.period is None and line.startswith("認証対象期間") and len(dates(line)) == 2:
                    plan.period = Fact(tuple(dates(line)), index, line)
                if "覚書の有効期間" in line and dates(line):
                    plan.agreement_end = Fact(dates(line)[-1], index, line)
    read_conditions(pages, plan)
    return plan


def extract(path: Path) -> Plan:
    return parse(read_pages(path))
