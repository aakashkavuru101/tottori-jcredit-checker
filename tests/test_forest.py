import copy
import unittest

import geopandas as gpd
import pandas as pd
from shapely.geometry import box

from jcredit.forest import check, lidar_hectares
from jcredit.rules import load_rules

RULES = load_rules("fo001_v2.1")
PLAN = {"age_fiscal_year": 2013, "register_fiscal_year": 2025, "areas": [
    {"area_no": "1", "lot": "10N1", "letters": ["ロ"], "species": "スギ", "age": 40, "area_ha": 1.0, "page": 5},
    {"area_no": "2", "lot": "10N1", "letters": ["ロ"], "species": "スギ", "age": 40, "area_ha": 0.9, "page": 5}]}
REGISTER = pd.DataFrame([{"keycode": "K", "lot": "10N1", "branch": "2", "species": "ｽｷﾞ", "age": 52,
                          "species_area_ha": 2.0},
                         {"keycode": "X", "lot": "10N1", "branch": "1", "species": "ﾋﾉｷ", "age": 9,
                          "species_area_ha": 9.0}])
LIDAR = {"K": {"スギ": 1.8, "その他L": 0.2}}


def reviews(plan=PLAN, register=REGISTER, lidar=LIDAR):
    found = check(plan, register, lidar, 2019, RULES)
    return {item["check"] for item in found if item["result"] == "review"}, found


class ForestCheckTest(unittest.TestCase):
    def test_matching_plot_raises_nothing(self):
        flagged, found = reviews()
        self.assertEqual(flagged, set())
        self.assertEqual({item["result"] for item in found}, {"ok"})
        self.assertTrue(all(item["plan_evidence"][0]["page"] and item["rule"]["clause"] for item in found))

    def test_areas_sharing_a_plot_are_summed(self):
        plan = copy.deepcopy(PLAN)
        plan["areas"][1]["area_ha"] = 1.4  # each fits alone, 2.4 ha together does not
        self.assertEqual(reviews(plan)[0], {"AREA"})

    def test_wrong_age(self):
        plan = copy.deepcopy(PLAN)
        plan["areas"][0]["age"] = 30
        self.assertEqual(reviews(plan)[0], {"AGE"})

    def test_wrong_species_is_flagged_by_both_sources(self):
        plan = copy.deepcopy(PLAN)
        for area in plan["areas"]:
            area["species"] = "ヒノキ"
        self.assertEqual(reviews(plan)[0], {"SPECIES-REGISTER", "SPECIES-LIDAR"})

    def test_oversized_claim_is_not_flagged_twice(self):
        plan = copy.deepcopy(PLAN)
        plan["areas"][0]["area_ha"] = 9.0
        self.assertEqual(reviews(plan)[0], {"AREA"})

    def test_unknown_plot_and_missing_lidar_are_not_guessed(self):
        plan = copy.deepcopy(PLAN)
        plan["areas"][0]["letters"] = ["ハ"]
        self.assertEqual(reviews(plan)[1][0]["result"], "not_enough_information")
        last = reviews(lidar={})[1][-1]
        self.assertEqual((last["check"], last["result"]), ("SPECIES-LIDAR", "not_enough_information"))

    def test_lidar_hectares(self):
        plots = gpd.GeoDataFrame({"keycode": ["K"]}, geometry=[box(0, 0, 200, 100)], crs=6673)
        species = gpd.GeoDataFrame({"解析樹種": ["スギ", "ヒノキ類"]},
                                   geometry=[box(-50, 0, 150, 100), box(150, 0, 400, 100)], crs=6673)
        self.assertEqual({k: round(v, 6) for k, v in lidar_hectares(species, plots)["K"].items()},
                         {"スギ": 1.5, "ヒノキ類": 0.5})


if __name__ == "__main__":
    unittest.main()
