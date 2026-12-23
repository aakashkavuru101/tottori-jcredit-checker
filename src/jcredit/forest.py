"""Compare a plan's monitoring areas with the forest register and LiDAR species map.

python -m jcredit.forest data/plans/00100_monitoring_areas.json [--json]

A mismatch is a prompt to look. The register can be out of date, LiDAR species are
an indirect measurement, and plan areas are measured in the field.
"""

import argparse
import json
from collections import defaultdict
from pathlib import Path

import geopandas as gpd
import pandas as pd

from jcredit.register import extract_plot_layer, load_plots, load_register
from jcredit.rules import load_rules

IROHA = "イロハニホヘトチリヌルヲワカヨタレソツネナラム"
REGISTER_NAMES = {"スギ": "ｽｷﾞ", "ヒノキ": "ﾋﾉｷ"}
LIDAR_NAMES = {"スギ": "スギ", "ヒノキ": "ヒノキ類"}
# Proposed review limits. No official tolerance was found.
AREA_EXCESS = 0.10
AGE_YEARS = 1
LIDAR_SUPPORT = 0.50


def branches(area: dict) -> list[str]:
    """The イロハ letter's position is the register branch number within the lot."""
    return [str(IROHA.index(letter) + 1) for letter in area["letters"]]


def match(area: dict, register: pd.DataFrame) -> pd.DataFrame:
    wanted = branches(area)
    hits = register[(register["lot"] == area["lot"]) & register["branch"].isin(wanted)]
    return hits if hits["branch"].nunique() == len(wanted) else hits.iloc[0:0]


def lidar_hectares(species: gpd.GeoDataFrame, plots: gpd.GeoDataFrame) -> dict:
    """Return {keycode: {LiDAR class: hectares}} for the given plots."""
    species = species.to_crs(plots.crs)
    species = species.assign(geometry=species.geometry.make_valid())
    parts = gpd.overlay(species, plots, how="intersection", keep_geom_type=True)
    totals = (parts.area / 1e4).groupby([parts["keycode"], parts["解析樹種"]]).sum()
    found = defaultdict(dict)
    for (keycode, name), hectares in totals.items():
        found[keycode][name] = float(hectares)
    return dict(found)


def check(plan: dict, register: pd.DataFrame, lidar: dict, survey_year: int, rules: dict) -> list[dict]:
    years = plan["register_fiscal_year"] - plan["age_fiscal_year"]
    claimed = defaultdict(float)  # areas split by thinning year share a plot
    for area in plan["areas"]:
        claimed[area["lot"], tuple(area["letters"]), area["species"]] += area["area_ha"]
    found = []

    def add(area, name, result, summary, clause, dataset, keys, value, year):
        plot = area["lot"] + "".join(area["letters"])
        found.append({
            "id": f"F-{len(found) + 1:03}", "check": name, "result": result,
            "summary_en": f"Area {area['area_no']} ({plot}): {summary}",
            "rule": {"methodology": rules["methodology"], "version": rules["version"],
                     "clause": rules["clauses"][clause], "source_url": rules["source_url"]},
            "plan_evidence": [{"page": area["page"], "quote":
                               f"{plot} {area['species']} 林齢{area['age']} {area['area_ha']}ha"}],
            "data_evidence": [{"dataset": dataset, "key": ", ".join(keys) or plot,
                               "value": value, "survey_year": year}],
            "method": "code"})

    for area in plan["areas"]:
        names = area["species"].split("/")
        total = claimed[area["lot"], tuple(area["letters"]), area["species"]]
        hits, record = match(area, register), plan["register_fiscal_year"]
        keys = sorted(set(hits["keycode"]))
        if hits.empty:
            add(area, "PLOT", "not_enough_information", "no register plot matches this name.",
                "stratum", "森林簿", [], "", record)
            continue
        listed = sorted(set(hits["species"].dropna()))
        absent = [name for name in names if REGISTER_NAMES[name] not in listed]
        add(area, "SPECIES-REGISTER", "review" if absent else "ok",
            f"claims {area['species']}; the register lists {'/'.join(listed) or 'no species'}.",
            "stratum", "森林簿", keys, "/".join(listed), record)

        same = hits[hits["species"].isin([REGISTER_NAMES[name] for name in names])]
        if absent:
            for name, clause in (("AGE", "growth"), ("AREA", "area")):
                add(area, name, "not_enough_information", "the claimed species is not in the register.",
                    clause, "森林簿", keys, "", record)
        else:
            ages = sorted({int(age) for age in same["age"]})
            gap = max(abs(age - area["age"] - years) for age in ages)
            add(area, "AGE", "review" if gap > AGE_YEARS else "ok",
                f"expected age {area['age'] + years} at the register date; the register has {ages}.",
                "growth", "森林簿", keys, str(ages), record)
            size = float(same["species_area_ha"].sum())
            over = total > size * (1 + AREA_EXCESS)
            add(area, "AREA", "review" if over else "ok",
                f"claims {total:.2f} ha on this plot; the register has {size:.2f} ha.",
                "area", "森林簿", keys, f"{size:.2f}", record)

        if any(key not in lidar for key in keys):
            add(area, "SPECIES-LIDAR", "not_enough_information", "part of the plot has no LiDAR species data.",
                "stratum", "樹種ポリゴン", keys, "", survey_year)
            continue
        seen = sum(lidar[key].get(LIDAR_NAMES[name], 0.0) for key in keys for name in names)
        # The area check already reports claims larger than the plot, so do not count that twice.
        possible = min(total, sum(sum(lidar[key].values()) for key in keys))
        add(area, "SPECIES-LIDAR", "review" if seen < possible * LIDAR_SUPPORT else "ok",
            f"claims {total:.2f} ha of {area['species']}; the {survey_year} LiDAR map has {seen:.2f} ha.",
            "stratum", "樹種ポリゴン", keys, f"{seen:.2f}", survey_year)
    return found


def load_and_check(plan_path: Path, root: Path) -> list[dict]:
    plan, raw = json.loads(plan_path.read_text(encoding="utf-8")), root / "data/raw/tottori"
    register = load_register(raw / plan["register_file"], plan["municipality"])
    register = register[register["ownership"] == plan["ownership"]]
    keys = {key for area in plan["areas"] for key in match(area, register)["keycode"]}
    shapefile = root / "data/work/map/plots.shp"
    if not shapefile.exists():
        extract_plot_layer(raw / plan["map_file"], shapefile.parent)
    plots = load_plots(shapefile, keys)
    species = gpd.read_file(raw / plan["species_file"], layer=plan["species_layer"],
                            bbox=tuple(plots.total_bounds))
    surveyed = species["森林計測年"].dt.year.unique()
    if len(surveyed) != 1:
        raise ValueError(f"Expected one survey year, found {sorted(surveyed)}")
    return check(plan, register, lidar_hectares(species, plots), int(surveyed[0]),
                 load_rules(f"fo001_v{plan['methodology_version']}"))


def main() -> None:
    parser = argparse.ArgumentParser(prog="jcredit.forest", description=__doc__.splitlines()[0])
    parser.add_argument("plan", type=Path)
    parser.add_argument("--root", type=Path, default=Path.cwd(), help="repository root holding data/")
    parser.add_argument("--json", action="store_true", help="print every finding as JSON")
    args = parser.parse_args()
    findings = load_and_check(args.plan, args.root)
    if args.json:
        print(json.dumps(findings, ensure_ascii=False, indent=2))
        return
    for name in dict.fromkeys(item["check"] for item in findings):
        counts = defaultdict(int)
        for item in findings:
            if item["check"] == name:
                counts[item["result"]] += 1
        print(f"{name}: " + ", ".join(f"{count} {result}" for result, count in counts.items()))
    for item in findings:
        if item["result"] == "review":
            print(f"{item['id']} [review] {item['check']}: {item['summary_en']}")


if __name__ == "__main__":
    main()
