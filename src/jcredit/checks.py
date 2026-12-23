"""FO-001 checks C2, C3 and C5. Code decides every numeric result."""

import math
import re
from datetime import date, timedelta

from jcredit.plan import Fact, Plan


def finding(check: str, result: str, summary: str, rules: dict, clause: str,
            evidence: list[Fact | None]) -> dict:
    pages = [{"page": fact.page, "quote": fact.quote} for fact in evidence if fact]
    if result != "not_enough_information" and not pages:
        raise ValueError(f"{check}: a finding needs a page reference")
    return {"check": check, "result": result, "summary_en": summary,
            "rule": {"methodology": rules["methodology"], "version": rules["version"],
                     "clause": rules["clauses"][clause], "source_url": rules["source_url"]},
            "plan_evidence": pages, "method": "code"}


def add_years(day: date, years: int) -> date:
    try:
        return day.replace(year=day.year + years)
    except ValueError:
        return day.replace(year=day.year + years, day=28)


def fiscal_year(day: date) -> int:
    return day.year if day.month >= 4 else day.year - 1


def fiscal_year_end(day: date) -> date:
    return date(fiscal_year(day) + 1, 3, 31)


def allowed_end(start: date, end: date, limits: dict) -> bool:
    def elapsed(years: int) -> date:
        return add_years(start, years) - timedelta(days=1)

    if end == fiscal_year_end(elapsed(limits["fixed_years"])):
        return True
    in_range = elapsed(limits["flexible_from_years"]) <= end <= elapsed(limits["flexible_to_years"])
    return in_range and end == fiscal_year_end(end)


def yearly_fact(plan: Plan, name: str, years: list[int]) -> Fact:
    values = " ".join(f"{year}:{plan.yearly[year].get(name)}" for year in years)
    return Fact(None, plan.yearly_pages[name], f"{name} {values}")


def check_absorption(plan: Plan, rules: dict) -> list[dict]:
    needed = ("baseline", "gross", "emissions", "net")
    if not plan.period or not plan.stated_net_total:
        return [finding("C2", "not_enough_information", "No crediting period or net total was found.",
                        rules, "condition_2", [plan.period, plan.stated_net_total])]
    start, end = plan.period.value
    years = list(range(fiscal_year(start), fiscal_year(end) + 1))
    if any(name not in plan.yearly.get(year, {}) for year in years for name in needed):
        return [finding("C2", "not_enough_information", "A crediting year has no absorption figures.",
                        rules, "condition_2", [plan.period])]
    wrong, total = [], 0
    for year in years:
        row = plan.yearly[year]
        # Net absorption is truncated to whole tonnes; the inner round removes float noise.
        net = math.floor(round(row["gross"] - row["emissions"] - row["baseline"], 6))
        total += net
        if net != row["net"]:
            wrong.append(year)
    evidence = [yearly_fact(plan, name, years) for name in ("gross", "emissions")] + [plan.stated_net_total]
    out = [finding("C2", "ok" if total > 0 else "review",
                   f"Recomputed net absorption over FY{years[0]}-{years[-1]} is {total:,} t-CO2.",
                   rules, "condition_2", evidence)]
    matches = not wrong and total == plan.stated_net_total.value
    detail = "match" if matches else f"differ (years {wrong}, total {total:,})"
    out.append(finding("C2-SUM", "ok" if matches else "review",
                       f"Yearly net figures and the stated total {plan.stated_net_total.value:,.0f} {detail}.",
                       rules, "net_absorption", evidence))
    out += check_detail_tables(plan, rules, years)
    harvest = plan.schedule.get("皆伐")
    if harvest is None:
        out.append(finding("C2-HARVEST", "not_enough_information", "No final harvest schedule was found.",
                           rules, "harvest_scope", []))
        return out
    gaps = [y for y in years if harvest.value.get(y, 0) > 0 and plan.yearly[y]["emissions"] == 0]
    area = sum(harvest.value[y] for y in gaps)
    text = (f"Final harvest is scheduled in {gaps} ({area:.2f} ha) but those years count no harvest "
            "emissions. Ask whether these stands lie in the registered forest."
            if gaps else "Every crediting year with scheduled final harvest counts emissions.")
    out.append(finding("C2-HARVEST", "review" if gaps else "ok", text, rules, "harvest_scope",
                       [harvest, yearly_fact(plan, "emissions", years)]))
    return out


def check_detail_tables(plan: Plan, rules: dict, years: list[int]) -> list[dict]:
    """Sections 6.3 and 6.4 repeat the totals used in 6.2."""
    out = []
    for name, detail in (("gross", "gross_detail"), ("emissions", "emissions_detail")):
        check = f"C2-{name.upper()}"
        if any(detail not in plan.yearly[year] for year in years):
            out.append(finding(check, "not_enough_information", f"The detailed {name} table was not found.",
                               rules, "net_absorption", []))
            continue
        wrong = [y for y in years if abs(plan.yearly[y][name] - plan.yearly[y][detail]) > 0.051]
        out.append(finding(check, "review" if wrong else "ok",
                           f"The {name} figures in the summary and detail tables "
                           + (f"differ in {wrong}." if wrong else "match."), rules, "net_absorption",
                           [yearly_fact(plan, name, years), yearly_fact(plan, detail, years)]))
    return out


def stated(plan: Plan, pattern: str) -> Fact | None:
    """Return the place in section 2.5 that matches, with a short quote."""
    for fact in plan.conditions:
        if match := re.search(pattern, fact.value):
            return Fact(match[0], fact.page, fact.value[max(0, match.start() - 20):match.end() + 20])
    return None


def check_thinning(plan: Plan, rules: dict) -> dict:
    schedule = plan.schedule.get("間伐")
    if not plan.conditions:
        return finding("C3", "not_enough_information", "Section 2.5 was not found.", rules, "condition_3", [])
    planned = stated(plan, r"間伐[^。]{0,25}計画され(?!てい?ない)")
    if not planned:
        return finding("C3", "review", "Section 2.5 does not state that thinning is planned.",
                       rules, "condition_3", plan.conditions[:1])
    if not schedule or not plan.period:
        return finding("C3", "ok", "The plan states that thinning is planned. No yearly schedule was read.",
                       rules, "condition_3", [planned])
    first, last = (fiscal_year(day) for day in plan.period.value)
    area = sum(value for year, value in schedule.value.items() if first <= year <= last)
    return finding("C3", "ok" if area > 0 else "review",
                   f"{area:.2f} ha of thinning is scheduled in the crediting period, and the plan states it.",
                   rules, "condition_3", [schedule, planned])


def check_period(plan: Plan, rules: dict) -> list[dict]:
    limits = rules["crediting_period"]
    if not plan.period:
        return [finding("C5", "not_enough_information", "No crediting period was found.", rules, "period", [])]
    start, end = plan.period.value
    valid = allowed_end(start, end, limits)
    out = [finding("C5", "ok" if valid else "review",
                   f"The crediting period {start} to {end} is {'an allowed' if valid else 'not an allowed'} length.",
                   rules, "period", [plan.period])]
    required = {"to continue the management plan": r"森林経営計画を?継続して", "to accept the compensation duty": r"補填義務"}
    if not plan.conditions:
        out.append(finding("C5-DUTY", "not_enough_information", "Section 2.5 was not found.",
                           rules, "condition_5", []))
    else:
        places = {name: stated(plan, pattern) for name, pattern in required.items()}
        missing = [name for name, place in places.items() if place is None]
        out.append(finding("C5-DUTY", "review" if missing else "ok",
                           f"Section 2.5 does not state an intention {' or '.join(missing)}." if missing else
                           "The plan states both the continuation intention and the compensation duty.",
                           rules, "condition_5", list(filter(None, places.values())) or plan.conditions[:1]))
    last_day = add_years(end, limits["permanence_years"])
    if plan.agreement_end is None:
        out.append(finding("C5-AGREEMENT", "not_enough_information",
                           f"No permanence agreement end date was found. Duties run to {last_day}.",
                           rules, "permanence_agreement", [plan.period]))
    else:
        short = plan.agreement_end.value < last_day
        out.append(finding("C5-AGREEMENT", "review" if short else "ok",
                           f"The permanence agreement ends {plan.agreement_end.value}; duties run to {last_day}.",
                           rules, "permanence_agreement", [plan.agreement_end, plan.period]))
    return out


def run(plan: Plan, rules: dict) -> list[dict]:
    if plan.methodology is None or plan.methodology.value != rules["version"]:
        found = plan.methodology.value if plan.methodology else "none"
        raise ValueError(f"Plan uses FO-001 version {found}, rules are {rules['version']}")
    found = [*check_absorption(plan, rules), check_thinning(plan, rules), *check_period(plan, rules)]
    return [{"id": f"F-{number:03}", **item} for number, item in enumerate(found, 1)]
