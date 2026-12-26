# Tottori J-Credit Checker

[日本語](README.ja.md)

Finds problems in a Japanese forest carbon credit (J-Credit, FO-001) application before the official validator does.

**Who it is for:** forestry cooperatives, municipalities and consultants preparing an application. It reads the official Excel workbook (登録申請書類一式), checks every plot, and points to the cells to look at. Files stay on your computer.

A finding means "check this", never "this is wrong".

**Status: working prototype with a local Japanese page.** On the official filled-in example it raises no findings and its own absorption figures match the form for all eight years. It has not been tried on a real application in progress. See [docs/precheck.md](docs/precheck.md).

## Find candidate forests

A map of planted forest in Nichinan, Tottori, with a rough yearly CO2 figure and the evidence of past work in the public register. It is a first look, not an eligibility decision. See [docs/potential.md](docs/potential.md).

![Map of possible J-Credit forests in Nichinan](docs/nichinan-map.jpg)

```sh
uv run python -m jcredit.potential 日南町 --species tree_species_31401.gpkg --output data/work/nichinan.html
```

Map data: processed from Tottori Prefecture's 森林簿, 森林計画図 and 樹種ポリゴン (Public Data License 1.0). Background: [地理院タイル](https://maps.gsi.go.jp/development/ichiran.html).

## Use

```sh
uv sync
uv run python -m unittest discover -s tests -t .
```

Open the Japanese page. It listens on this computer only and keeps files in memory.

```sh
uv run python -m jcredit.web --register data/raw/tottori/r6shinrinbo_tottori.csv
```

Or check an application workbook on the command line. Save it in Excel first so its calculated cells are stored. The register option works for Tottori only.

```sh
uv run python -m jcredit.precheck application.xlsx --register data/raw/tottori/r6shinrinbo_tottori.csv
```

Check a published plan PDF. Add `--json` for the full findings.

```sh
uv run python -m jcredit data/raw/jcredit/00482_65_1.pdf
```

Compare a plan's plots with the forest data:

```sh
uv run python -m jcredit.forest data/plans/00100_monitoring_areas.json
```

Join the forest register to the plan map:

```python
from pathlib import Path
from jcredit.register import extract_plot_layer, join, load_plots, load_register

raw = Path("data/raw/tottori")
register = load_register(raw / "r6shinrinbo_tottori.csv", municipality="日南町")
shapefile = extract_plot_layer(raw / "r6shinrinkeikakuzu_tottori.zip", Path("data/work/map"))
plots = join(register, load_plots(shapefile, set(register["keycode"])))
```

Source files stay out of Git. [data/SOURCES.md](data/SOURCES.md) lists where to get them and their hashes.

## Related project

[Cedar](https://github.com/aakashkavuru101/Cedar-llm) maps tree species from Tottori's aerial photos. It installs this package to reuse the register join. This project does not depend on Cedar.

Code is Apache-2.0. Source data follow their publishers' terms.
