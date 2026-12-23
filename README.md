# Tottori J-Credit Checker

A pre-review checker for Japanese forest carbon credit plans. It will read a J-Credit project plan (プロジェクト計画書), check it against methodology FO-001 (森林経営活動), and compare its forest claims with Tottori Prefecture's open forest data. Each finding will cite the rule, the plan page and the data it used.

**Status: Step 1.** The command line checks net absorption, thinning, the crediting period and permanence for plans under FO-001 version 5.1. It has run on one real plan. The forest register comparison works as a separate script for one project. See [docs/step1.md](docs/step1.md) and [docs/feasibility.md](docs/feasibility.md).

A mismatch means "review this", never "the plan is wrong".

## Use

```sh
uv sync
uv run python -m unittest discover -s tests
```

Check a plan. Add `--json` for the full findings.

```sh
uv run python -m jcredit data/raw/jcredit/00482_65_1.pdf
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
