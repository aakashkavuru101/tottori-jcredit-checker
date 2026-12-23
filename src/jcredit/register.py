"""Load Tottori's forest register (森林簿) and plan map (森林計画図) and join them.

Both files carry KEYCODE. The plan map's plot attributes repeat the register's,
so agreement between the two is a check on the join, not independent evidence.
"""

from pathlib import Path
from zipfile import ZipFile

import geopandas as gpd
import pandas as pd

# The shapefiles ship without a .prj. Their bounds match Tottori in this CRS
# (JGD2011 plane rectangular zone V).
MAP_CRS = "EPSG:6673"
PLOT_LAYER = "小班_"

COLUMNS = {
    "KEYCODE": "keycode", "市町村": "municipality", "林班": "rinpan",
    "準林班": "jun_rinpan", "小班": "shohan", "枝番": "branch",
    "樹種": "species", "林種": "forest_type", "小班面積": "plot_area_ha",
    "樹種面積": "species_area_ha", "林齢": "age", "成長量": "growth_raw",
    "地位級": "site_class", "所有形態": "ownership",
    "地番1": "lot", "森林経営認定有無": "plan_certified", "直近伐採年": "last_harvest",
}
NUMERIC = ["plot_area_ha", "species_area_ha", "age", "growth_raw"]


def load_register(path: Path, municipality: str | None = None) -> pd.DataFrame:
    """Return register rows. A plot has one row per species, so keycode repeats.

    growth_raw keeps the source value: its unit is not confirmed yet.
    """
    frame = pd.read_csv(
        path, encoding="cp932", encoding_errors="replace", dtype=str, usecols=list(COLUMNS)
    ).rename(columns=COLUMNS)
    if municipality is not None:
        frame = frame[frame["municipality"] == municipality].reset_index(drop=True)
    for column in NUMERIC:
        frame[column] = pd.to_numeric(frame[column], errors="coerce")
    return frame


def extract_plot_layer(archive: Path, directory: Path) -> Path:
    """Extract the 小班 shapefile under a plain name, whose ZIP names are cp932."""
    directory.mkdir(parents=True, exist_ok=True)
    found = set()
    with ZipFile(archive) as source:
        for item in source.infolist():
            name = item.filename
            if not item.flag_bits & 0x800:
                name = name.encode("cp437").decode("cp932")
            name = Path(name).name
            suffix = Path(name).suffix.lower()
            if name.startswith(PLOT_LAYER) and suffix in {".shp", ".shx", ".dbf"}:
                (directory / f"plots{suffix}").write_bytes(source.read(item))
                found.add(suffix)
    if found != {".shp", ".shx", ".dbf"}:
        raise ValueError(f"{archive.name}: incomplete 小班 layer, found {sorted(found)}")
    return directory / "plots.shp"


def load_plots(path: Path, keycodes: set[str] | None = None) -> gpd.GeoDataFrame:
    """Return one geometry per keycode, merging plots drawn as several polygons."""
    plots = gpd.read_file(path, encoding="cp932", columns=["KEYCODE"])
    plots = plots.rename(columns={"KEYCODE": "keycode"}).dropna(subset=["keycode"])
    if keycodes is not None:
        plots = plots[plots["keycode"].isin(keycodes)]
    plots = plots.set_crs(MAP_CRS, allow_override=True)
    repeated = plots["keycode"].duplicated(keep=False)
    if repeated.any():
        merged = plots[repeated].dissolve(by="keycode", as_index=False)
        plots = pd.concat([plots[~repeated], merged[plots.columns]])
    return plots.reset_index(drop=True)


def join(register: pd.DataFrame, plots: gpd.GeoDataFrame) -> gpd.GeoDataFrame:
    """Attach geometry to every register row; unmatched rows keep a null geometry.

    Sum species_area_ha for totals. plot_area_ha repeats on multi-species plots.
    """
    joined = register.merge(plots, on="keycode", how="left", validate="many_to_one")
    return gpd.GeoDataFrame(joined, geometry="geometry", crs=plots.crs)
