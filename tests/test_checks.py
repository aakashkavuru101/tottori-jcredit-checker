import copy
import unittest
from datetime import date

from jcredit.absorption import yearly_absorption
from jcredit.checks import allowed_end, run
from jcredit.plan import Fact, Plan
from jcredit.rules import load_rules

RULES = load_rules("fo001_v5.1")
CONDITIONS = "森林経営計画に基づく間伐が計画されている。森林経営計画を継続して作成する意思があり補填義務を負う。"


def clean_plan() -> Plan:
    years = range(2025, 2033)
    plan = Plan(
        methodology=Fact("5.1", 3, "FO-001 Ver. 5.1"),
        period=Fact((date(2025, 4, 1), date(2033, 3, 31)), 14, "period"),
        agreement_end=Fact(date(2043, 3, 31), 8, "agreement"),
        stated_net_total=Fact(719.0, 15, "total"),
        conditions=[Fact(CONDITIONS, 8, "2.5")],
        schedule={"間伐": Fact({2025: 5.0}, 6, "thin"), "皆伐": Fact({2026: 1.0}, 6, "cut")},
        yearly={y: {"baseline": 0.0, "gross": 100.9, "emissions": 0.0, "net": 100.0,
                    "gross_detail": 100.9, "emissions_detail": 0.0} for y in years},
        yearly_pages=dict.fromkeys(("baseline", "gross", "emissions", "net", "gross_detail", "emissions_detail"), 14),
    )
    plan.yearly[2026].update(emissions=81.7, emissions_detail=81.7, net=19.0)
    return plan


def results(plan: Plan) -> dict:
    return {item["check"]: item["result"] for item in run(plan, RULES)}


class ChecksTest(unittest.TestCase):
    def test_clean_plan_raises_nothing(self):
        self.assertEqual(set(results(clean_plan()).values()), {"ok"})

    def test_each_injected_error_is_caught_alone(self):
        def edit(**changes):
            return lambda plan: [setattr(plan, name, value) for name, value in changes.items()]

        cases = {
            "C2-SUM": edit(stated_net_total=Fact(720.0, 15, "total")),
            "C2-HARVEST": lambda p: p.schedule["皆伐"].value.update({2030: 2.0}),
            "C3": lambda p: p.schedule["間伐"].value.update({2025: 0.0, 2024: 5.0}),
            "C2-GROSS": lambda p: p.yearly[2028].update(gross_detail=150.0),
            "C2-EMISSIONS": lambda p: p.yearly[2026].update(emissions_detail=8.17),
            "C5-DUTY": edit(conditions=[Fact(CONDITIONS.replace("補填義務", ""), 8, "2.5")]),
            "C5-AGREEMENT": edit(agreement_end=Fact(date(2042, 3, 31), 8, "agreement")),
        }
        for check, inject in cases.items():
            with self.subTest(check):
                plan = copy.deepcopy(clean_plan())
                inject(plan)
                self.assertEqual([k for k, v in results(plan).items() if v != "ok"], [check])

    def test_unplanned_thinning_is_not_read_as_planned(self):
        plan = clean_plan()
        plan.conditions = [Fact(CONDITIONS.replace("計画されている", "計画されていない"), 8, "2.5")]
        self.assertEqual(results(plan)["C3"], "review")

    def test_negative_net_absorption_needs_review(self):
        plan = clean_plan()
        for row in plan.yearly.values():
            row.update(gross=10.0, gross_detail=10.0, emissions=20.0, emissions_detail=20.0, net=-10.0)
        plan.stated_net_total = Fact(-80.0, 15, "total")
        self.assertEqual(results(plan)["C2"], "review")

    def test_missing_facts_are_not_guessed(self):
        found = results(Plan(methodology=Fact("5.1", 3, "v")))
        self.assertEqual(set(found.values()), {"not_enough_information"})

    def test_rules_must_match_the_plan_version(self):
        plan = clean_plan()
        plan.methodology = Fact("3.2", 3, "v")
        with self.assertRaises(ValueError):
            run(plan, RULES)
        with self.assertRaises(ValueError):
            load_rules("fo001_v3.2")

    def test_period_end_dates(self):
        limits, start = RULES["crediting_period"], date(2025, 4, 1)
        for end, valid in ((date(2033, 3, 31), True), (date(2041, 3, 31), True), (date(2036, 3, 31), True),
                           (date(2032, 3, 31), False), (date(2042, 3, 31), False), (date(2036, 9, 30), False)):
            with self.subTest(end):
                self.assertEqual(allowed_end(start, end, limits), valid)


class AbsorptionTest(unittest.TestCase):
    def test_cedar_reference_value(self):
        self.assertAlmostEqual(yearly_absorption("スギ", 40, 1.0, 10.0), 8.1251, places=4)

    def test_young_factor_applies_through_age_20(self):
        ratio = yearly_absorption("スギ", 20, 1, 1) / yearly_absorption("スギ", 21, 1, 1)
        self.assertAlmostEqual(ratio, 1.57 / 1.23)

    def test_unknown_species_is_rejected(self):
        with self.assertRaises(ValueError):
            yearly_absorption("ブナ", 40, 1, 1)


if __name__ == "__main__":
    unittest.main()
