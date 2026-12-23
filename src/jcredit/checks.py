"""FO-001 checks C2, C3 and C5. Code decides every numeric result."""

import math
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


def check_thinning(plan: Plan, rules: dict) -> dict:
    thinning, statement = plan.schedule.get("間伐"), plan.conditions.get(3)
    if not (plan.period and thinning and statement):
        return finding("C3", "not_enough_information", "No thinning schedule or condition 3 statement was found.",
                       rules, "condition_3", [thinning, statement])
    first, last = (fiscal_year(day) for day in plan.period.value)
    area = sum(value for year, value in thinning.value.items() if first <= year <= last)
    stated = "間伐" in statement.value and "計画され" in statement.value
    return finding("C3", "ok" if area > 0 and stated else "review",
                   f"{area:.2f} ha of thinning is scheduled in the crediting period"
                   + (", and the plan states it is in the project area." if stated
                      else ", but the plan does not state it is in the project area."),
                   rules, "condition_3", [thinning, statement])


def check_period(plan: Plan, rules: dict) -> list[dict]:
    limits = rules["crediting_period"]
    if not plan.period:
        return [finding("C5", "not_enough_information", "No crediting period was found.", rules, "period", [])]
    start, end = plan.period.value
    valid = allowed_end(start, end, limits)
    out = [finding("C5", "ok" if valid else "review",
                   f"The crediting period {start} to {end} is {'an allowed' if valid else 'not an allowed'} length.",
                   rules, "period", [plan.period])]
    statement = plan.conditions.get(5)
    required = {"to continue the management plan": "継続して作成する意思", "to accept the compensation duty": "補填義務"}
    if statement is None:
        out.append(finding("C5-DUTY", "not_enough_information", "No condition 5 statement was found.",
                           rules, "condition_5", []))
    else:
        missing = [name for name, phrase in required.items() if phrase not in statement.value]
        out.append(finding("C5-DUTY", "review" if missing else "ok",
                           f"The plan does not state an intention {' or '.join(missing)}." if missing else
                           "The plan states both the continuation intention and the compensation duty.",
                           rules, "condition_5", [statement]))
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
