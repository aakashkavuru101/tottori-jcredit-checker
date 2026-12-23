import unittest
from datetime import date

from jcredit.plan import Page, clean, dates, parse


class PlanParsingTest(unittest.TestCase):
    def test_dates_in_western_and_reiwa_years(self):
        self.assertEqual(dates("2024年7月22日から2043年3月31日"), [date(2024, 7, 22), date(2043, 3, 31)])
        self.assertEqual(dates(clean("令和２４年３月３１日")), [date(2042, 3, 31)])

    def test_yearly_tables_are_named_by_heading(self):
        summary = [["年度", "ベースライン吸収量", "総吸収量", "排出量", "純吸収量"], ["2024年度", "0.0", "10.5", "1.0", "9"]]
        # Same width as the summary, but a different table.
        growth = [["年度", "地上部", "地下部", "伐採木材", "実施後吸収量(総吸収量)"], ["2024年度", "8.0", "2.0", "0.5", "10.5"]]
        shorter = [["2025年度", "8.0", "2.5", "10.5"], ["合計", "16.0", "4.5", "21.0"]]
        plan = parse([Page("", [summary]), Page("", [growth]), Page("", [shorter])])
        self.assertEqual(plan.yearly[2024], {"baseline": 0.0, "gross": 10.5, "emissions": 1.0, "net": 9.0,
                                             "gross_detail": 10.5})
        self.assertEqual(plan.yearly[2025], {"gross_detail": 10.5})
        self.assertIsNone(plan.stated_net_total)

    def test_conditions_span_pages_and_stop_at_the_next_section(self):
        plan = parse([Page("前文\n2.5 方法論への適用条件\n間伐が計画\nされている", []),
                      Page("補填義務\n2.6 モニタリング・算定方法\n対象外", [])])
        self.assertEqual([(c.page, c.value) for c in plan.conditions],
                         [(1, "2.5方法論への適用条件間伐が計画されている"), (2, "補填義務")])


if __name__ == "__main__":
    unittest.main()
