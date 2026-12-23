# Tottori J-Credit Checker

A pre-review checker for Japanese forest carbon credit plans. It will read a J-Credit project plan (プロジェクト計画書), check it against methodology FO-001 (森林経営活動), and compare its forest claims with Tottori Prefecture's open forest data. Each finding will cite the rule, the plan page and the data it used.

**Status: Step 3.** The [rule check](docs/step1.md) reads plans under FO-001 version 5.1 and has run on 17 real plans. The [forest check](docs/step2.md) has run on one. The [evaluation](docs/step3.md) shows the rule check catches the planted errors it was built for, and that most problems validators record cannot be seen in a published plan.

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
