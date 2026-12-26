import copy
import tempfile
import unittest
from datetime import date
from pathlib import Path

import openpyxl
import pandas as pd

from jcredit.absorption import yearly_absorption
from jcredit.precheck import precheck, recompute
from jcredit.workbook import Plot, Workbook, load

BASE = {"group": "1", "plot_mark": "○", "area": 10.0, "species": "スギ", "age": 40.0, "done_type": "間伐",
        "done_year": 2015.0, "done_area": 10.0, "planned_type": "", "planned_year": None, "planned_area": None,
        "used_type": "間伐", "used_year": 2015.0, "used_area": 10.0, "ready_year": 2025.0, "area_basis": "実測値",
        "area_source": "", "site": "2", "site_basis": "実測値", "site_source": "", "municipality": "日野町",
        "lot": "1N1", "rinpan": "47B", "branch": "1"}
CELLS = {name: f"X{index}" for index, name in enumerate(BASE)}
REGISTER = pd.DataFrame([
    {"keycode": "K1", "municipality": "日野町", "lot": "1N1", "rinpan": "47", "jun_rinpan": "B", "shohan": "10",
     "branch": "1", "species": "ｽｷﾞ", "age": 41, "species_area_ha": 10.0},
    {"keycode": "K2", "municipality": "日野町", "lot": "1N1", "rinpan": "47", "jun_rinpan": "B", "shohan": "10",
     "branch": "2", "species": "ﾋﾉｷ", "age": 1, "species_area_ha": 5.0}])


def clean_book() -> Workbook:
    second = {**BASE, "branch": "2", "species": "ヒノキ", "area": 5.0, "age": 0.0, "done_type": "", "done_year": None,
              "done_area": None, "planned_type": "植栽", "planned_year": 2025.0, "planned_area": 5.0,
              "used_type": "植栽", "used_year": 2025.0, "used_area": 5.0, "ready_year": 2026.0}
    third = {**BASE, "branch": "3", "planned_type": "間伐", "planned_year": 2027.0, "planned_area": 9.0}
    volumes = {name: {age: 10.0 * age for age in range(1, 101)} for name in ("スギ2", "ヒノキ2")}
    book = Workbook([Plot(row, dict(values), CELLS) for row, values in enumerate((BASE, second, third), 10)],
                    "plots", 2024, (date(2025, 4, 1), date(2033, 3, 31)), volumes,
                    {name: dict.fromkeys(range(1, 100), 10.0) for name in volumes},
                    summary={year: {"net": 10.0} for year in range(2025, 2033)})
    book.calculated = {year: (0.0, 0.0, recompute(book, year)) for year in range(2025, 2033)}
    return book


def flagged(book, register=None):
    return {item["check"] for item in precheck(book, register) if item["result"] == "review"}


class PrecheckTest(unittest.TestCase):
    def test_clean_workbook_raises_nothing(self):
        found = precheck(clean_book())
        self.assertEqual({item["result"] for item in found}, {"ok"})
        self.assertTrue(all(item["summary_ja"] != item["summary_en"] for item in found))

    def test_each_entry_error_is_caught(self):
        cases = {  # changed values of the first plot -> checks that must flag it
            "missing completion year": ({"ready_year": None}, {"ENTRY", "CALC"}),
            "assumed area without source": ({"area_basis": "想定値"}, {"SOURCE"}),
            "treated area above plot": ({"area": 8.0}, {"AREA"}),
            "treatment before 1990": ({"done_year": 1985.0, "used_year": 1985.0}, {"TREATMENT"}),
            "selection cutting counted": ({"done_type": "択伐", "used_type": "択伐"}, {"TREATMENT"}),
            "credited area differs from history": ({"used_area": 9.0}, {"TREATMENT", "CALC"}),
            "area typo after calculation": ({"area": 100.0, "done_area": 100.0, "used_area": 100.0}, {"GROUP", "CALC"}),
            "age does not fit planting": ({"done_type": "造林", "used_type": "造林"}, {"AGE"}),
            "no yield column for site class": ({"site": "5"}, {"YIELD"}),
            "species misspelled": ({"species": "すぎ"}, {"YIELD"}),
        }
        for name, (changes, expected) in cases.items():
            with self.subTest(name):
                book = copy.deepcopy(clean_book())
                book.plots[0].values.update(changes)
                self.assertEqual(flagged(book), expected)

    def test_group_without_plot_and_too_few_plots(self):
        book = clean_book()
        for plot in book.plots:
            plot.values["plot_mark"] = ""
        self.assertEqual(flagged(book), {"GROUP"})
        book = clean_book()
        book.plots[2].values.update(area=25.0, group="2", plot_mark="")
        messages = [item["summary_en"] for item in precheck(book) if item["check"] == "GROUP"]
        self.assertTrue(any("needs 2 monitoring plots; 1 marked" in message for message in messages))

    def test_findings_link_to_the_document_they_cite(self):
        book = clean_book()
        book.plots[0].values.update(area=8.0, plot_mark="", done_year=1985.0, used_year=1985.0)
        for item in precheck(book):
            rule = item["rule"]
            wanted = "05_monitoring_shinrin_v3.12" if rule["clause"].startswith("モニタリング・算定規程") else (
                "application/document" if rule["clause"].startswith("登録申請") else "FO-001_v6.6")
            self.assertIn(wanted, rule["source_url"], item["check"])

    def test_duplicate_place(self):
        book = clean_book()
        book.plots[2].values["branch"] = "1"
        self.assertEqual(flagged(book), {"DUPLICATE"})

    def test_overwritten_calculation_and_unsaved_file(self):
        book = clean_book()
        book.calculated[2028] = (0.0, 0.0, book.calculated[2028][2] + 5)
        self.assertEqual(flagged(book), {"CALC"})
        book.calculated = {}
        self.assertIn("not_enough_information", {i["result"] for i in precheck(book) if i["check"] == "CALC"})

    def test_register_differences(self):
        book = clean_book()
        book.plots = book.plots[:2]
        self.assertFalse(flagged(book, REGISTER) & {"REGISTER"})
        for changes in ({"species": "ヒノキ"}, {"age": 30.0}, {"area": 12.0}):
            changed = clean_book()
            changed.plots[0].values.update(changes)
            self.assertIn("REGISTER", flagged(changed, REGISTER))

    def test_recompute_starts_when_treatment_and_monitoring_are_done(self):
        book = clean_book()
        old = 2 * yearly_absorption("スギ", 41, 10.0, 10.0, "monitoring_v3.12")
        young = yearly_absorption("ヒノキ", 2, 5.0, 10.0, "monitoring_v3.12")
        self.assertAlmostEqual(recompute(book, 2025), old)
        self.assertAlmostEqual(recompute(book, 2026), old + young)

    def test_other_files_are_rejected(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "other.xlsx"
            openpyxl.Workbook().save(path)
            with self.assertRaises(ValueError):
                load(path)


if __name__ == "__main__":
    unittest.main()
