"""Plant one known error per copy of a published plan and measure what the rule check catches.

uv run python eval/run.py            # held-out plans
uv run python eval/run.py --split dev

Errors go into the page text and tables, so reading and checking are both tested.
They are synthetic. Plans are split by project.
"""

import argparse
import copy
import json
import re
import time
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
from datetime import timedelta
from pathlib import Path

from jcredit.checks import add_years, fiscal_year, run
from jcredit.plan import YEAR_ROW, number, parse, read_pages, yearly_columns
from jcredit.rules import load_rules

ROOT = Path(__file__).resolve().parents[1]
SPLITS = {"dev": (449, 452, 482, 501, 505, 511, 550, 573, 591),
          "test": (480, 518, 553, 562, 567, 576, 588, 616)}


def edit_yearly(pages, column, label, change):
    """Change one cell of a yearly table. Return False when it is absent."""
    columns = {}
    for page in pages:
        for table in page.tables:
            for row in table:
                if row[0].strip() == "年度":
                    columns = yearly_columns(row)
                elif row[0].strip() == label:
                    for index, name in columns.items():
                        if name == column and number(row[index]) is not None:
                            row[index] = change(number(row[index]))
                            return True
    return False


def edit_text(pages, pattern, replacement):
    done = False
    for page in pages:
        page.text, count = re.subn(pattern, replacement, page.text)
        done |= bool(count)
    return done


def edit_line(pages, marker, build):
    """Rewrite the table row that holds a labelled date."""
    for page in pages:
        for table in page.tables:
            for row in table:
                line = " ".join(cell for cell in row if cell)
                if (new := build(line)) and marker in line:
                    row[:] = [new] + [""] * (len(row) - 1)
                    return True
    return False


def spaced(phrase):
    return r"\s*".join(map(re.escape, phrase))


def injections(plan):
    """Return {error: (check expected to flag it, edit)} for errors this plan can hold."""
    start, end = plan.period.value
    years = range(fiscal_year(start), fiscal_year(end) + 1)
    middle = years[len(years) // 2]
    emitting = [year for year in years if plan.yearly[year]["emissions"] > 0]
    day = "{0.year}年{0.month}月{0.day}日".format
    short_end = add_years(end, 10) - timedelta(days=366)

    def bump(value):
        return f"{value + max(5, round(abs(value) * 0.1)):,.1f}"

    def whole(value):
        return f"{value + max(5, round(abs(value) * 0.1)):,.0f}"

    cases = {
        "one year's net figure wrong": ("C2-SUM", lambda p: edit_yearly(p, "net", f"{middle}年度", whole)),
        "stated total wrong": ("C2-SUM", lambda p: edit_yearly(p, "net", "合計", whole)),
        "gross differs between tables": ("C2-GROSS", lambda p: edit_yearly(p, "gross_detail", f"{middle}年度", bump)),
        "period ends mid-year": ("C5", lambda p: edit_line(p, "認証対象期間", lambda line: (
            f"認証対象期間 {day(start)} {day(end.replace(month=1, day=31))}"
            if line.startswith("認証対象期間") else None))),
        "compensation duty not stated": ("C5-DUTY", lambda p: edit_text(p, spaced("補填義務"), "手続")),
        "continuation not stated": ("C5-DUTY", lambda p: edit_text(p, spaced("継続して"), "")),
        "thinning not stated": ("C3", lambda p: edit_text(p, r"間\s*伐", "巡視")),
    }
    if emitting:
        cases["harvest emissions left out of the summary"] = ("C2-EMISSIONS", lambda p: edit_yearly(
            p, "emissions", f"{emitting[0]}年度", lambda value: "0.0"))
    if plan.agreement_end:
        cases["agreement ends a year early"] = ("C5-AGREEMENT", lambda p: edit_line(
            p, "覚書の有効期間", lambda line: f"覚書の有効期間 {day(short_end)}"))
    return cases


def evaluate(project):
    path = next((ROOT / "data/raw/jcredit").glob(f"{project:05}_6*_1.pdf"))
    rules, started = load_rules("fo001_v5.1"), time.perf_counter()
    pages = read_pages(path)
    plan = parse(pages)
    clean = {item["check"]: item for item in run(plan, rules)}
    seconds = time.perf_counter() - started
    rows = []
    for error, (target, edit) in injections(plan).items():
        broken = copy.deepcopy(pages)
        if not edit(broken):
            rows.append({"error": error, "outcome": "could not plant"})
        elif clean[target]["result"] == "review":
            rows.append({"error": error, "outcome": "already flagged"})
        else:
            found = {item["check"]: item["result"] for item in run(parse(broken), rules)}
            rows.append({"error": error, "outcome": "caught" if found[target] == "review" else "missed",
                         "flagged": [name for name, result in found.items()
                                     if result == "review" and clean[name]["result"] != "review"]})
    return {"project": project, "seconds": round(seconds, 2), "clean": {k: v["result"] for k, v in clean.items()},
            "clean_reviews": [v["summary_en"] for v in clean.values() if v["result"] == "review"], "planted": rows}


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--split", choices=SPLITS, default="test")
    args = parser.parse_args()
    with ProcessPoolExecutor(4) as pool:
        plans = list(pool.map(evaluate, SPLITS[args.split]))
    table = defaultdict(Counter)
    for plan in plans:
        for row in plan["planted"]:
            table[row["error"]][row["outcome"]] += 1
    totals = sum(table.values(), Counter())
    clean = Counter(result for plan in plans for result in plan["clean"].values())
    issues = Counter(issue[3] for issue in json.loads((ROOT / "eval/taxonomy.json").read_text())["issues"])
    report = {"split": args.split, "projects": SPLITS[args.split], "planted": dict(totals),
              "by_error": {name: dict(counts) for name, counts in table.items()},
              "clean_checks": dict(clean), "validator_issue_coverage": dict(issues), "plans": plans}
    target = ROOT / f"eval/results-{args.split}.json"
    target.write_text(json.dumps(report, ensure_ascii=False, indent=1) + "\n")
    print(f"{args.split}: caught {totals['caught']} of {totals['caught'] + totals['missed']} planted errors")
    for name, counts in table.items():
        print(f"  {name}: {dict(counts)}")
    print("checks on unmodified plans:", dict(clean))
    for plan in plans:
        for text in plan["clean_reviews"]:
            print(f"  No. {plan['project']} review: {text}")
    print("slowest plan:", max(plan["seconds"] for plan in plans), "s")
    print("validator issues by coverage:", dict(issues))


if __name__ == "__main__":
    main()
