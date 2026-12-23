"""Pre-check an FO-001 application workbook before it goes to the validator.

python -m jcredit.precheck application.xlsx [--register register.csv] [--json]
"""

import argparse
import json
import math
import re
from collections import Counter, defaultdict
from pathlib import Path

from jcredit.absorption import yearly_absorption
from jcredit.checks import allowed_end, fiscal_year
from jcredit.rules import load_rules
from jcredit.workbook import CIRCLES, Plot, Workbook, load, text

RULES, RULEBOOK = "fo001_v6.6", "monitoring_v3.12"
# Proposed limits. No official tolerance was found.
REGISTER_AREA_EXCESS = 0.10
REGISTER_AGE_YEARS = 1
REGISTER_FISCAL_YEAR = 2025
TONNES = 0.05
NAMES = {"group": "group no.", "area": "area", "species": "species", "age": "age", "site": "site class",
         "used_type": "treatment type", "used_year": "treatment year", "used_area": "treated area",
         "ready_year": "completion year", "area_basis": "area basis", "site_basis": "site class basis"}


class Report:
    def __init__(self, book: Workbook, rules: dict):
        self.book, self.rules, self.found = book, rules, []

    def add(self, check, result, summary, clause, plots=(), fields=(), sheet=None, data=None):
        cells = [f"{plot.cells[name]}={text(plot[name]) or '(blank)'}" for plot in plots[:10]
                 for name in fields if name in plot.cells]
        self.found.append({
            "id": f"F-{len(self.found) + 1:03}", "check": check, "result": result, "summary_en": summary,
            "rule": {"methodology": self.rules["methodology"], "version": self.rules["version"],
                     "clause": self.rules["clauses"][clause], "source_url": self.rules["source_url"]},
            "plan_evidence": [{"sheet": sheet or self.book.sheet, "cells": cells,
                               "rows": [plot.row for plot in plots]}],
            "data_evidence": data or [], "method": "code"})

    def rows(self, check, clause, fields, problems, good):
        """Report one finding per problem row, or a single ok."""
        for plot, message in problems:
            self.add(check, "review", f"Row {plot.row}: {message}", clause, [plot], fields)
        if not problems:
            self.add(check, "ok", good, clause)


def check_entries(report: Report) -> None:
    needed = [name for name in NAMES if name in report.book.plots[0].cells]
    if report.book.older_form:
        needed.remove("ready_year")  # optional on the older form
    problems = []
    for plot in report.book.plots:
        blank = [NAMES[name] for name in needed if plot[name] in ("", None)]
        if blank:
            note = " Without a completion year the form counts no absorption." if "completion year" in blank else ""
            problems.append((plot, f"{', '.join(blank)} missing.{note}"))
    report.rows("ENTRY", "form", needed, problems, "Every plot has the entries the calculation needs.")

    problems = [(plot, f"the {label} is an assumed value (想定値) with no source.")
                for plot in report.book.plots
                for basis, source, label in (("area_basis", "area_source", "area"), ("site_basis", "site_source", "site class"))
                if plot[basis] == "想定値" and not plot[source]]
    report.rows("SOURCE", "form", ("area_basis", "area_source", "site_basis", "site_source"), problems,
                "Every assumed value names its source.")


def check_area(report: Report) -> None:
    problems = []
    for plot in report.book.plots:
        if plot["used_area"] and plot["area"] and plot["used_area"] > plot["area"] + 0.005:
            problems.append((plot, f"treated area {plot['used_area']:g} ha is larger than the plot, {plot['area']:g} ha."))
        for name in ("area", "used_area"):
            if plot[name] is not None and plot[name] <= 0:
                problems.append((plot, f"{NAMES[name]} is {plot[name]:g} ha."))
    report.rows("AREA", "measured_area", ("area", "used_area"), problems, "No treated area is larger than its plot.")


def check_treatment(report: Report) -> None:
    allowed, period = report.rules["treatments"], report.book.period
    problems = []
    for plot in report.book.plots:
        used = tuple(plot[f"used_{part}"] for part in ("type", "year", "area"))
        if None in used or "" in used:
            continue
        kind, year, _ = used
        if kind not in allowed:
            problems.append((plot, f"{kind} is not a treatment that counts for a managed stand."))
        if year < report.rules["first_treatment_year"]:
            problems.append((plot, f"the treatment is dated {year:g}; only work from April 1990 counts."))
        options = [tuple(plot[f"{source}_{part}"] for part in ("type", "year", "area")) for source in ("done", "planned")]
        if used not in options:
            problems.append((plot, f"the credited treatment ({kind} {year:g}, {used[2]:g} ha) matches neither the "
                                   "history nor the plan columns."))
        if period and plot["planned_year"]:
            first, last = (fiscal_year(day) for day in period)
            if not first <= plot["planned_year"] <= last:
                problems.append((plot, f"the planned treatment year {plot['planned_year']:g} is outside FY{first}-{last}."))
    fields = [f"{source}_{part}" for source in ("done", "planned", "used") for part in ("type", "year", "area")]
    report.rows("TREATMENT", "project_area", fields, problems,
                "Every credited treatment matches the history or plan and falls in an allowed year.")


def check_age(report: Report) -> None:
    year, problems = report.book.age_year, []
    if year is None:
        report.add("AGE", "not_enough_information", "The sheet does not say which year the ages refer to.", "form")
        return
    for plot in report.book.plots:
        if plot["age"] is None:
            continue
        planting = next((plot[f"{source}_year"] for source in ("planned", "done")
                         if plot[f"{source}_type"] in ("造林", "植栽") and plot[f"{source}_year"]), None)
        if planting is not None:
            expected = year - planting + 1
            if abs(plot["age"] - expected) > 1:
                problems.append((plot, f"planted in {planting:g}, so the age in {year} should be about "
                                       f"{expected:g}, not {plot['age']:g}."))
        elif plot["age"] <= 0:
            problems.append((plot, f"age {plot['age']:g} with no planting year."))
    report.rows("AGE", "form", ("age", "done_year", "planned_year"), problems,
                "Ages agree with the planting years where planting is recorded.")


def check_groups(report: Report, rulebook: dict) -> None:
    limit, groups, species = rulebook["hectares_per_plot"], defaultdict(list), defaultdict(list)
    for plot in report.book.plots:
        if plot["group"]:
            groups[plot["group"]].append(plot)
        species[plot["species"]].append(plot)
    before = len(report.found)
    fields = ("group", "plot_mark", "species", "area")
    for name, plots in groups.items():
        total = sum(plot["area"] or 0 for plot in plots)
        if total > limit:
            report.add("GROUP", "review", f"Group {name} covers {total:g} ha; groups are limited to {limit} ha.",
                       "plots", plots, fields)
        if not any(plot["plot_mark"] in CIRCLES for plot in plots):
            report.add("GROUP", "review", f"Group {name} has no monitoring plot marked. That is allowed only when "
                       "the whole group is measured by airborne laser.", "plots", plots, fields)
    for name, plots in species.items():
        total, marked = sum(plot["area"] or 0 for plot in plots), sum(plot["plot_mark"] in CIRCLES for plot in plots)
        if name and marked and marked < math.ceil(total / limit):
            report.add("GROUP", "review", f"{name} covers {total:g} ha and needs {math.ceil(total / limit)} monitoring "
                       f"plots; {marked} marked.", "plots", plots, fields)
    small = [plot for plot in report.book.plots
             if plot["plot_mark"] in CIRCLES and plot["area"] and plot["area"] < rulebook["plot_minimum_ha"]]
    for plot in small:
        report.add("GROUP", "review", f"Row {plot.row}: the monitoring plot is in a stand of {plot['area']:g} ha. "
                   "Below 1 ha a reason must be given.", "plots", [plot], fields)
    if len(report.found) == before:
        report.add("GROUP", "ok", "Groups and monitoring plots meet the 30 ha rule.", "plots")


def check_duplicates(report: Report) -> None:
    seen = defaultdict(list)
    for plot in report.book.plots:
        if any(plot.place):
            seen[plot.place, plot["species"]].append(plot)
    repeated = [plots for plots in seen.values() if len(plots) > 1]
    for plots in repeated:
        report.add("DUPLICATE", "review", f"Rows {', '.join(str(p.row) for p in plots)} list the same place and species. "
                   "Check that the area is not counted twice.", "project_area", plots, ("municipality", "lot", "rinpan", "shohan", "area"))
    if not repeated:
        report.add("DUPLICATE", "ok", "No place and species is listed twice.", "project_area")


def check_growth(report: Report, rulebook: dict) -> None:
    """Each plot needs a coefficient and a yield table column for its species and site class."""
    book, problems = report.book, []
    for plot in book.plots:
        name, key = plot["species"], f"{plot['species']}{plot['site']}"
        if name and name not in rulebook["species"]:
            problems.append((plot, f"no coefficient is recorded here for {name}. Check the name."))
        elif name and plot["site"] and book.growth and key not in book.growth:
            problems.append((plot, f"the yield table sheet has no column for {key}."))
    report.rows("YIELD", "coefficients", ("species", "site"), problems,
                "Every plot has coefficients and a yield table column.")
    odd = [name for name, volumes in book.volumes.items()
           if any(volumes[age + 1] < volumes[age] for age in volumes if age + 1 in volumes)]
    if odd:
        report.add("YIELD", "review", f"Stem volume falls with age in the yield table for {', '.join(odd)}.",
                   "coefficients", sheet="幹材積量算定シート_育成林")


def recompute(book: Workbook, year: int) -> float | None:
    """Growth absorption for one year from the plot sheet. None when a value is missing."""
    total = 0.0
    for plot in book.plots:
        if None in (plot["age"], plot["used_year"], plot["used_area"]) or book.age_year is None:
            return None
        ready = plot["ready_year"]
        if ready is None and not book.older_form:
            continue
        if plot["used_year"] > year or (ready is not None and ready > year):
            continue
        age = int(plot["age"] + year - book.age_year)
        growth = book.growth.get(f"{plot['species']}{plot['site']}", {}).get(age)
        if growth is None:
            return None
        total += yearly_absorption(plot["species"], age, plot["used_area"], growth, RULEBOOK)
    return total


def check_calculation(report: Report) -> None:
    book = report.book
    if not book.period or not book.calculated or not any(sum(row) for row in book.calculated.values()):
        report.add("CALC", "not_enough_information", "The calculation sheet holds no saved results. Open the file in "
                   "Excel, save it and run this again.", "coefficients")
        return
    years = range(fiscal_year(book.period[0]), fiscal_year(book.period[1]) + 1)
    wrong, unknown = [], []
    for year in years:
        mine, form = recompute(book, year), book.calculated.get(year, (0, 0, 0))[2]
        if mine is None:
            unknown.append(year)
        elif abs(mine - form) > TONNES:
            wrong.append(f"FY{year}: form {form:.1f}, recomputed {mine:.1f}")
    if unknown:
        report.add("CALC", "not_enough_information", f"Growth could not be recomputed for {unknown}.", "coefficients")
    if wrong:
        report.add("CALC", "review", f"The calculation sheet differs from the plot sheet. {'; '.join(wrong)}. "
                   "A formula may have been overwritten.", "coefficients", sheet=book.calculated_sheet)
    elif not unknown:
        report.add("CALC", "ok", f"Growth absorption for FY{years[0]}-{years[-1]} matches an independent recalculation.",
                   "coefficients", sheet=book.calculated_sheet)


def check_plan(report: Report) -> None:
    book = report.book
    if not book.period:
        report.add("PERIOD", "not_enough_information", "No crediting period was found.", "period")
        return
    start, end = book.period
    valid = allowed_end(start, end, report.rules["crediting_period"])
    report.add("PERIOD", "ok" if valid else "review", f"The crediting period {start} to {end} is "
               f"{'an allowed' if valid else 'not an allowed'} length.", "period", sheet=book.summary_sheet)
    years = range(fiscal_year(start), fiscal_year(end) + 1)
    figures = [book.summary.get(year) for year in years]
    if None in figures:
        report.add("NET", "not_enough_information", "The summary sheet holds no saved results for every year.", "condition_2")
    else:
        total = sum(row["net"] for row in figures)
        report.add("NET", "ok" if total > 0 else "review", f"Net absorption over the period is {total:,.0f} t-CO2.",
                   "condition_2", sheet=book.summary_sheet)
    thinning = [plot for plot in book.plots if plot["planned_type"] == "間伐" and plot["planned_year"] in years]
    report.add("THINNING", "ok" if thinning else "review",
               f"{len(thinning)} plots plan thinning in the crediting period." if thinning else
               "No plot plans thinning in the crediting period. One is required unless no stand qualifies.",
               "condition_3", thinning, ("planned_type", "planned_year"))


def find_in_register(plot: Plot, register):
    """Match on every place entry the plot gives. A letter after 林班 is the sub-compartment."""
    hits = register[register["municipality"] == plot["municipality"]]
    compartment = re.fullmatch(r"(\d+)\s*-?\s*([A-Za-z]?)", plot["rinpan"] or "")
    wanted = {"lot": plot["lot"], "shohan": plot["shohan"], "branch": plot["branch"]}
    if compartment:
        wanted |= {"rinpan": compartment[1], "jun_rinpan": compartment[2].upper()}
    elif plot["rinpan"]:
        return hits.iloc[0:0]
    given = {name: value for name, value in wanted.items() if value}
    for name, value in given.items():
        hits = hits[hits[name] == value]
    return hits if len(given) >= 2 else hits.iloc[0:0]


def check_register(report: Report, register) -> None:
    half_width = {"ｽｷﾞ": "スギ", "ﾋﾉｷ": "ヒノキ", "ｶﾗﾏﾂ": "カラマツ", "ﾏﾂ": "アカマツ"}
    year, counts = report.book.age_year, Counter()
    claimed = defaultdict(float)
    for plot in report.book.plots:
        claimed[plot.place, plot["species"]] += plot["area"] or 0
    for plot in report.book.plots:
        hits = find_in_register(plot, register)
        if hits["keycode"].nunique() != 1:
            counts["unmatched" if hits.empty else "ambiguous"] += 1
            continue
        counts["matched"] += 1
        data = [{"dataset": "森林簿", "key": hits["keycode"].iloc[0], "value": "", "survey_year": REGISTER_FISCAL_YEAR}]
        listed = {half_width.get(name, name) for name in hits["species"].dropna()}
        if plot["species"] not in listed:
            report.add("REGISTER", "review", f"Row {plot.row}: the register lists {'/'.join(sorted(listed)) or 'no species'}, "
                       f"not {plot['species']}.", "project_area", [plot], ("species",), data=data)
            continue
        same = hits[[half_width.get(name, name) == plot["species"] for name in hits["species"]]]
        if plot["age"] is not None and year:
            expected = plot["age"] + REGISTER_FISCAL_YEAR - year
            if min(abs(same["age"] - expected)) > REGISTER_AGE_YEARS:
                report.add("REGISTER", "review", f"Row {plot.row}: expected age {expected:g} at the register date; the "
                           f"register has {same['age'].iloc[0]:g}.", "project_area", [plot], ("age",), data=data)
        size, total = float(same["species_area_ha"].sum()), claimed[plot.place, plot["species"]]
        if total > size * (1 + REGISTER_AREA_EXCESS):
            report.add("REGISTER", "review", f"Row {plot.row}: {total:.2f} ha entered for this place; the register has "
                       f"{size:.2f} ha.", "measured_area", [plot], ("area",), data=data)
    summary = ", ".join(f"{count} {name}" for name, count in counts.items())
    report.add("REGISTER-MATCH", "ok" if set(counts) == {"matched"} else "not_enough_information",
               f"Plots compared with the forest register: {summary}.", "project_area")


def precheck(book: Workbook, register=None) -> list[dict]:
    if not book.plots:
        raise ValueError("The plot sheet has no entries")
    report, rulebook = Report(book, load_rules(RULES)), load_rules(RULEBOOK)
    check_entries(report)
    check_area(report)
    check_treatment(report)
    check_age(report)
    check_groups(report, rulebook)
    check_duplicates(report)
    check_growth(report, rulebook)
    check_calculation(report)
    check_plan(report)
    if register is not None:
        check_register(report, register)
    return report.found


def main() -> None:
    parser = argparse.ArgumentParser(prog="jcredit.precheck", description=__doc__.splitlines()[0])
    parser.add_argument("workbook", type=Path)
    parser.add_argument("--register", type=Path, help="Tottori forest register CSV")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()
    try:
        book = load(args.workbook)
        register = None
        if args.register:
            from jcredit.register import load_register
            register = load_register(args.register)
        findings = precheck(book, register)
    except ValueError as error:
        parser.error(str(error))
    if args.json:
        print(json.dumps(findings, ensure_ascii=False, indent=2))
        return
    counts = Counter(item["result"] for item in findings)
    print(f"{len(book.plots)} plots. " + ", ".join(f"{count} {result}" for result, count in counts.items()))
    for item in sorted(findings, key=lambda item: ("review", "not_enough_information", "ok").index(item["result"])):
        print(f"[{item['result']}] {item['check']}: {item['summary_en']}")
        if item["result"] == "review":
            print(f"    {item['plan_evidence'][0]['sheet']}: {', '.join(item['plan_evidence'][0]['cells'])}")
            print(f"    rule: {item['rule']['clause']}")


if __name__ == "__main__":
    main()
