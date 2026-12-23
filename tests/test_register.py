import tempfile
import unittest
from pathlib import Path
from zipfile import ZipFile

import geopandas as gpd
import pandas as pd
from shapely.geometry import box

from jcredit import register as reg


class RegisterJoinTest(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)

    def write_csv(self):
        base = dict.fromkeys(reg.COLUMNS, "")
        rows = [
            {**base, "KEYCODE": "K1", "市町村": "日南町", "樹種": "ｽｷﾞ", "樹種面積": "0.6", "小班面積": "1.0"},
            {**base, "KEYCODE": "K1", "市町村": "日南町", "樹種": "ﾋﾉｷ", "樹種面積": "0.4", "小班面積": "1.0"},
            {**base, "KEYCODE": "K2", "市町村": "日南町", "樹種": "ﾏﾂ", "樹種面積": "2.0", "小班面積": "2.0"},
            {**base, "KEYCODE": "K3", "市町村": "倉吉市", "樹種": "ﾏﾂ", "樹種面積": "3.0", "小班面積": "3.0"},
        ]
        path = self.root / "register.csv"
        pd.DataFrame(rows).to_csv(path, index=False, encoding="cp932")
        return path

    def plots(self):
        frame = gpd.GeoDataFrame(
            {"KEYCODE": ["K1", "K1", None]},
            geometry=[box(0, 0, 1, 1), box(5, 5, 6, 6), box(9, 9, 10, 10)],
        )
        path = self.root / "plots.shp"
        frame.to_file(path, encoding="cp932")
        return reg.load_plots(path)

    def test_split_plots_merge_and_species_rows_stay_separate(self):
        register = reg.load_register(self.write_csv(), "日南町")
        plots = self.plots()
        self.assertEqual(list(plots["keycode"]), ["K1"])
        self.assertAlmostEqual(plots.geometry.iloc[0].area, 2.0)
        joined = reg.join(register, plots)
        self.assertEqual(len(joined), 3)
        self.assertAlmostEqual(joined["species_area_ha"].sum(), 3.0)
        self.assertEqual(joined["geometry"].isna().tolist(), [False, False, True])
        self.assertEqual(joined.crs.to_epsg(), 6673)

    def test_extract_reads_cp932_names_and_rejects_missing_parts(self):
        def archive(name, suffixes):
            path = self.root / name
            with ZipFile(path, "w") as target:
                for suffix in suffixes:
                    target.writestr(f"AAAA_x.{suffix}", suffix)
            # Same byte length, so offsets hold: gives raw cp932 names with no UTF-8 flag.
            path.write_bytes(path.read_bytes().replace(b"AAAA", "小班".encode("cp932")))
            return path

        out = reg.extract_plot_layer(archive("whole.zip", ["SHP", "SHX", "DBF"]), self.root / "out")
        self.assertEqual(out.read_text(), "SHP")
        with self.assertRaises(ValueError):
            reg.extract_plot_layer(archive("part.zip", ["SHP"]), self.root / "part")


if __name__ == "__main__":
    unittest.main()
