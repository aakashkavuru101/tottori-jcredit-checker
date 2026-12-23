"""Extract a J-Credit forest project plan (standard form) with page references."""

import re
from dataclasses import dataclass, field
from datetime import date
from pathlib import Path

import pdfplumber

YEAR_ROW = re.compile(r"^(\d{4})年度$")
DATE = re.compile(r"(\d{4})年\s*(\d{1,2})月\s*(\d{1,2})日")
# Yearly tables are told apart by width. The form merges above and below ground in 6.3.
YEARLY = {5: ("baseline", "gross", "emissions", "net"),
          7: ("growth", None, "replant_above", "replant_below", "wood_products", "gross_detail"),
          4: ("emissions_above", "emissions_below", "emissions_detail")}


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
    conditions: dict[int, Fact] = field(default_factory=dict)
    schedule: dict[str, Fact] = field(default_factory=dict)
    yearly: dict[int, dict[str, float]] = field(default_factory=dict)
    yearly_pages: dict[str, int] = field(default_factory=dict)


def number(text: str | None) -> float | None:
    text = (text or "").replace(",", "").strip()
    return float(text) if re.fullmatch(r"-?\d+(\.\d+)?", text) else None


def dates(text: str) -> list[date]:
    return [date(*map(int, match)) for match in DATE.findall(text)]


def read_schedule(table: list, page: int, plan: Plan) -> None:
    header = next((row for row in table if row[0] == "施業種"), None)
    if header is None or not all(re.fullmatch(r"\d{4}", cell) for cell in header[2:] if cell):
        return  # older forms use another layout; leave the schedule missing
    years = [int(cell) for cell in header[2:] if cell]
    work = None
    for row in table[table.index(header) + 1:]:
        work = row[0] or work
        if row[1] == "小計":
            areas = dict(zip(years, (number(cell) or 0.0 for cell in row[2:])))
            plan.schedule[work] = Fact(areas, page, f"{work} 小計 " + " ".join(row[2:]))


def read_yearly(table: list, page: int, plan: Plan) -> None:
    for row in table:
        label = (row[0] or "").strip()
        match, names = YEAR_ROW.match(label), YEARLY.get(len(row))
        if match and names:
            for name, cell in zip(names, row[1:]):
                if name and number(cell) is not None:
                    plan.yearly.setdefault(int(match[1]), {})[name] = number(cell)
                    plan.yearly_pages.setdefault(name, page)
        elif label == "合計" and len(row) == 5 and number(row[-1]) is not None:
            plan.stated_net_total = Fact(number(row[-1]), page, f"合計 {row[-1]}")


def extract(path: Path) -> Plan:
    plan = Plan()
    with pdfplumber.open(path) as pdf:
        for index, sheet in enumerate(pdf.pages, 1):
            text = sheet.extract_text() or ""
            if plan.methodology is None and (m := re.search(r"FO-001\s*Ver\.\s*(\d+\.\d+)", text)):
                plan.methodology = Fact(m[1], index, m[0])
            for table in sheet.extract_tables():
                read_schedule(table, index, plan)
                read_yearly(table, index, plan)
                for row in table:
                    cells = [(cell or "").replace("\n", "") for cell in row]
                    line = " ".join(cell for cell in cells if cell)
                    if plan.period is None and line.startswith("認証対象期間") and len(dates(line)) == 2:
                        plan.period = Fact(tuple(dates(line)), index, line)
                    if "覚書の有効期間" in line and dates(line):
                        plan.agreement_end = Fact(dates(line)[-1], index, line)
            if "2.5 方法論への適用条件" in text:
                read_conditions(sheet, index, plan)
    return plan


def read_conditions(sheet, page: int, plan: Plan) -> None:
    """Condition labels sit beside their text, sometimes on a later table row."""
    pending = ""
    for table in sheet.extract_tables():
        for row in table:
            cells = [(cell or "").replace("\n", "") for cell in row]
            line = "".join(cells)
            match = re.search(r"条件\s*([１-６1-6])(?!に)", cells[0])
            if match:
                known = int(match[1])
                body = "".join(cells[1:])
                plan.conditions[known] = Fact(pending + body, page, (pending + body)[:80])
                pending = ""
            else:
                pending = line if not cells[0] else ""
