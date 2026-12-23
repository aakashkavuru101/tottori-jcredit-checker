"""Join No. 100's monitoring areas to register plots and compare species, age and area.

The annex names plots as lot plus イロハ letter. The letter's position is the
register's branch number (枝番) within that lot.
"""

import json
from pathlib import Path

import pandas as pd

from jcredit.register import load_register

IROHA = "イロハニホヘトチリヌルヲワカヨタレソツネナラム"
KANA = {"スギ": "ｽｷﾞ", "ヒノキ": "ﾋﾉｷ"}
YEARS = 12  # annex ages are for FY2013; the register is dated 2025-04-01
ROOT = Path(__file__).resolve().parents[1]


def compare(areas: list[dict], register: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for area in areas:
        branches = [str(IROHA.index(letter) + 1) for letter in area["letters"]]
        hits = register[(register["lot"] == area["lot"]) & register["branch"].isin(branches)]
        claimed = {KANA[name] for name in area["species"].split("/")}
        same = hits[hits["species"].isin(claimed)]
        rows.append({
            "area_no": area["area_no"], "plot": area["lot"] + "".join(area["letters"]),
            "found": hits["branch"].nunique() == len(branches),
            "species_ok": set(hits["species"]) == claimed,
            "register_species": "/".join(sorted(set(hits["species"].fillna("none")))),
            "age_gap": sorted({int(a) - area["age_fy2013"] - YEARS for a in same["age"]}),
            "claimed_ha": area["area_ha"], "register_ha": round(same["species_area_ha"].sum(), 2),
            "keycodes": sorted(set(hits["keycode"])),
        })
    return pd.DataFrame(rows)


def main() -> None:
    plan = json.loads((ROOT / "data/plans/00100_monitoring_areas.json").read_text())
    register = load_register(ROOT / "data/raw/tottori/r6shinrinbo_tottori.csv", "日野町")
    result = compare(plan["areas"], register[register["ownership"] == "都道府県"])
    print(result.drop(columns="keycodes").to_string(index=False))
    per_plot = result.groupby("plot").agg(claimed=("claimed_ha", "sum"), register=("register_ha", "max"))
    print("areas", len(result), "found", result.found.sum(), "species ok", result.species_ok.sum(),
          "age exact", sum(gap == [0] for gap in result.age_gap))
    print("plots claimed above register area:",
          per_plot[per_plot.claimed > per_plot.register + 0.005].to_dict("index"))


if __name__ == "__main__":
    main()
