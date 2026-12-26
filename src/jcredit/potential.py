"""Map where a Tottori town's planted forest might earn J-Credits, with a rough yearly figure.

python -m jcredit.potential 日南町 --species tree_species_31401.gpkg [--output map.html]

This is a first look, not an eligibility decision. The register does not hold every
treatment since 1990, and its certified-plan flag missed the plan of project No. 482.
"""

import argparse
import json
from importlib.resources import files
from pathlib import Path

import geopandas as gpd
import pandas as pd

from jcredit.absorption import yearly_absorption
from jcredit.forest import LIDAR_SUPPORT, lidar_hectares
from jcredit.register import extract_plot_layer, load_plots, load_register

REGISTER_FILE, MAP_FILE = "r6shinrinbo_tottori.csv", "r6shinrinkeikakuzu_tottori.zip"
RULEBOOK = "monitoring_v3.12"
# register name: (rulebook name, LiDAR class). Pine is left out: the register does not
# separate アカマツ from クロマツ, and their coefficients differ.
SPECIES = {"ｽｷﾞ": ("スギ", "スギ"), "ﾋﾉｷ": ("ヒノキ", "ヒノキ類"), "ｶﾗﾏﾂ": ("カラマツ", "マツ類")}
REGISTER_YEAR = 2025  # register as of 2025-04-01
# Treatments count from April 1990, so a stand this young was planted inside the window.
PLANTED_SINCE_1990 = REGISTER_YEAR - 1990 - 1
EVIDENCE = ("planted", "cut", "none")
SIMPLIFY_M = 5


def evidence(age: float, last_harvest: str | None) -> str:
    """What the register itself shows about work since April 1990."""
    if age <= PLANTED_SINCE_1990:
        return "planted"
    if isinstance(last_harvest, str) and last_harvest[:1] == "H" and last_harvest[1:].isdecimal():
        # Older than the cut, so the stand was not cleared and replanted. Probably thinning.
        if age > REGISTER_YEAR - (1988 + int(last_harvest[1:])):
            return "cut"
    return "none"


def estimate(register: pd.DataFrame) -> pd.DataFrame:
    """Keep planted cedar, cypress and larch rows and add evidence and t-CO2 per year.

    growth_raw is the row's total in m3 per year. That is inferred: growth per hectare
    summed over ages follows the register's own volume curve (docs/potential.md).
    """
    rows = register[(register["forest_type"] == "人工林") & register["species"].isin(list(SPECIES))
                    & (register["species_area_ha"] > 0)].copy()
    rows["evidence"] = [evidence(*pair) for pair in zip(rows["age"], rows["last_harvest"])]
    rows["tonnes"] = [
        yearly_absorption(SPECIES[name][0], age, hectares, growth / hectares, RULEBOOK)
        for name, age, hectares, growth in
        zip(rows["species"], rows["age"], rows["species_area_ha"], rows["growth_raw"].fillna(0))]
    rows["town"] = rows["ownership"] == "市町村"
    rows["zone"] = rows["keycode"].str.split("@").str[:3].str.join("@")
    return rows


def lidar_support(rows: pd.DataFrame, plots: gpd.GeoDataFrame, species: gpd.GeoDataFrame) -> pd.Series:
    """True where the LiDAR map shows the register's species on at least half the row's area."""
    found = lidar_hectares(species, plots)
    seen = [found.get(key, {}).get(SPECIES[name][1], 0.0)
            for key, name in zip(rows["keycode"], rows["species"])]
    return pd.Series(seen, index=rows.index) >= rows["species_area_ha"] * LIDAR_SUPPORT


def zones(rows: pd.DataFrame, plots: gpd.GeoDataFrame) -> list[dict]:
    """Group plots into 準林班 (usually a few hectares), so the map does not single out one owner's plot."""
    shapes = plots.assign(zone=plots["keycode"].str.split("@").str[:3].str.join("@"))
    shapes = shapes.dissolve(by="zone")[["geometry"]]
    shapes["geometry"] = shapes.geometry.simplify(SIMPLIFY_M).make_valid()
    shapes = shapes.to_crs("EPSG:4326")
    result = []
    for zone, part in rows.groupby("zone"):
        if zone not in shapes.index:
            continue
        first = part.iloc[0]
        cells = [[EVIDENCE.index(kind), int(town), int(ok), round(cell["species_area_ha"].sum(), 2),
                  round(cell["tonnes"].sum(), 2)]
                 for (kind, town, ok), cell in part.groupby(["evidence", "town", "lidar"])]
        result.append({"name": f"{first['rinpan']}-{first['jun_rinpan']}", "cells": cells,
                       "species": {SPECIES[name][0]: round(area, 1) for name, area in
                                   part.groupby("species")["species_area_ha"].sum().items()},
                       "certified": round(part.loc[part["plan_certified"] == "1", "species_area_ha"].sum(), 1),
                       "shape": _rings(shapes.loc[zone, "geometry"])})
    return result


def _rings(shape) -> list:
    """[[ring, hole, ...], ...] as [lat, lon], rounded to about a metre."""
    polygons = [part for part in getattr(shape, "geoms", [shape]) if part.geom_type == "Polygon"]
    nested = [part for item in getattr(shape, "geoms", []) if item.geom_type == "MultiPolygon"
              for part in item.geoms]
    return [[[[round(y, 5), round(x, 5)] for x, y in ring.coords]
             for ring in (part.exterior, *part.interiors)] for part in polygons + nested]


def summarise(rows: pd.DataFrame) -> dict:
    groups = {"all": rows, "town": rows[rows["town"]], "not_town": rows[~rows["town"]]}
    return {name: {kind: {"ha": round(part.loc[part["evidence"] == kind, "species_area_ha"].sum(), 1),
                          "t": round(part.loc[part["evidence"] == kind, "tonnes"].sum(), 1)}
                   for kind in EVIDENCE} for name, part in groups.items()}


def build(town: str, species_file: str, root: Path) -> tuple[dict, dict]:
    raw, shapefile = root / "data/raw/tottori", root / "data/work/map/plots.shp"
    rows = estimate(load_register(raw / REGISTER_FILE, town))
    if rows.empty:
        raise ValueError(f"No planted cedar, cypress or larch found for {town}")
    if not shapefile.exists():
        extract_plot_layer(raw / MAP_FILE, shapefile.parent)
    plots = load_plots(shapefile, set(rows["keycode"]))
    plots["geometry"] = plots.geometry.make_valid()
    path = raw / species_file
    layer = next(name for name, _ in gpd.list_layers(path).itertuples(index=False)
                 if name.startswith("tree_species"))
    species = gpd.read_file(path, layer=layer)
    surveyed = species["森林計測年"].dt.year.unique()
    if len(surveyed) != 1:
        raise ValueError(f"Expected one survey year, found {sorted(surveyed)}")
    rows["lidar"] = lidar_support(rows, plots, species)
    summary = {"town": town, "survey_year": int(surveyed[0]), "groups": summarise(rows),
               "unmapped_ha": round(rows.loc[~rows["keycode"].isin(plots["keycode"]), "species_area_ha"].sum(), 1),
               "lidar_ha": round(rows.loc[rows["lidar"], "species_area_ha"].sum(), 1)}
    return summary, {"town": town, "survey": summary["survey_year"], "zones": zones(rows, plots)}


def main() -> None:
    parser = argparse.ArgumentParser(prog="jcredit.potential", description=__doc__.splitlines()[0])
    parser.add_argument("town", help="municipality as written in the register, for example 日南町")
    parser.add_argument("--species", required=True, help="LiDAR species file in data/raw/tottori")
    parser.add_argument("--root", type=Path, default=Path.cwd(), help="repository root holding data/")
    parser.add_argument("--output", type=Path, default=Path("data/work/potential.html"))
    args = parser.parse_args()
    summary, data = build(args.town, args.species, args.root)
    # "<" is escaped so that no register text can close the script element.
    text = json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c")
    page = files("jcredit.maps").joinpath("potential.html").read_text(encoding="utf-8")
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(page.replace("__DATA__", text), encoding="utf-8")
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    print(f"{args.output}: {args.output.stat().st_size / 1e6:.1f} MB, {len(data['zones'])} areas")


if __name__ == "__main__":
    main()
