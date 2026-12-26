import json
import unittest

import geopandas as gpd
import pandas as pd
from shapely.geometry import box

from jcredit.absorption import yearly_absorption
from jcredit.potential import estimate, evidence, lidar_support, summarise, zones


def register(**changes):
    row = {"keycode": "000401@0101@05@0010@0000@0000@0000", "municipality": "日南町", "rinpan": "101",
           "jun_rinpan": "E", "species": "ｽｷﾞ", "forest_type": "人工林", "species_area_ha": 2.0, "age": 40,
           "growth_raw": 20.0, "ownership": "個人", "plan_certified": "0", "last_harvest": None}
    return {**row, **changes}


class Potential(unittest.TestCase):
    def test_evidence_uses_age_then_recorded_cut(self):
        self.assertEqual(evidence(34, None), "planted")
        self.assertEqual(evidence(35, None), "none")
        self.assertEqual(evidence(60, "H26"), "cut")
        self.assertEqual(evidence(60, float("nan")), "none")

    def test_growth_is_a_row_total(self):
        rows = estimate(pd.DataFrame([register()]))
        self.assertAlmostEqual(rows["tonnes"].iloc[0], yearly_absorption("スギ", 40, 2.0, 10.0, "monitoring_v3.12"))

    def test_other_forest_is_left_out(self):
        rows = estimate(pd.DataFrame([register(), register(species="ﾏﾂ"), register(forest_type="天然林"),
                                      register(species_area_ha=0)]))
        self.assertEqual(len(rows), 1)

    def test_zone_keeps_groups_apart_and_hides_plots(self):
        rows = estimate(pd.DataFrame([
            register(), register(keycode="000401@0101@05@0020@0000@0000@0000", ownership="市町村", age=20)]))
        plots = gpd.GeoDataFrame({"keycode": rows["keycode"].tolist()},
                                 geometry=[box(-100000, -90000, -99900, -89800), box(-99900, -90000, -99800, -89800)],
                                 crs="EPSG:6673")
        species = gpd.GeoDataFrame({"解析樹種": ["スギ"]}, geometry=[plots.geometry.iloc[0]], crs="EPSG:6673")
        rows["lidar"] = lidar_support(rows, plots, species)
        self.assertEqual(rows["lidar"].tolist(), [True, False])
        found = zones(rows, plots)
        self.assertEqual(len(found), 1)
        self.assertEqual(sorted(cell[:3] for cell in found[0]["cells"]), [[0, 1, 0], [2, 0, 1]])
        latitude, longitude = found[0]["shape"][0][0][0]
        self.assertTrue(35 < latitude < 36 and 133 < longitude < 134)
        self.assertNotIn("0020@", json.dumps(found))
        self.assertEqual(summarise(rows)["town"]["planted"]["ha"], 2.0)


if __name__ == "__main__":
    unittest.main()
