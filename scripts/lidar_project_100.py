"""Measure LiDAR species shares inside No. 100's matched register plots.

Needs data/work/map/plots.shp from jcredit.register.extract_plot_layer.
"""

import json

import geopandas as gpd
from compare_project_100 import ROOT, compare

from jcredit.register import load_plots, load_register

CLAIM = {"スギ": "スギ", "ヒノキ": "ヒノキ類"}


def main() -> None:
    raw = ROOT / "data/raw/tottori"
    plan = json.loads((ROOT / "data/plans/00100_monitoring_areas.json").read_text())
    register = load_register(raw / "r6shinrinbo_tottori.csv", "日野町")
    result = compare(plan["areas"], register[register["ownership"] == "都道府県"])
    plots = load_plots(ROOT / "data/work/map/plots.shp", {k for keys in result.keycodes for k in keys})
    species = gpd.read_file(
        raw / "tree_species_31402.gpkg", layer="tree_species_31402_hino", bbox=tuple(plots.total_bounds)
    )
    species["geometry"] = species.geometry.make_valid()
    parts = gpd.overlay(species, plots, how="intersection", keep_geom_type=True)
    parts["ha"] = parts.area / 1e4
    print("survey years", sorted(parts["森林計測年"].dt.year.unique().tolist()))
    agree = single = 0
    for area, row in zip(plan["areas"], result.itertuples()):
        inside = parts[parts["keycode"].isin(row.keycodes)].groupby("解析樹種")["ha"].sum()
        shares = (inside / inside.sum()).sort_values(ascending=False).round(2)
        verdict = "mixed claim"
        if "/" not in area["species"]:
            single += 1
            matches = shares.index[0] == CLAIM[area["species"]]
            agree += matches
            verdict = "agrees" if matches else "review"
        print(row.area_no, row.plot, area["species"], shares.head(3).to_dict(), verdict)
    print(f"largest LiDAR class equals the claim in {agree} of {single} single-species areas")


if __name__ == "__main__":
    main()
