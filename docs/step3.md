# Step 3: evaluation

2026-12-24. Two questions: does the rule check catch errors it is meant to catch, and how much of what validators find could it catch at all?

## Planted errors

Each copy of a published plan gets one known error in its page text or tables. The reader and the checks then run as usual. Plans are split by project.

| | Development | Held out |
|---|---:|---:|
| Plans | 9 | 8 |
| Planted errors caught | 66 of 66 | **63 of 63** |
| Results on unmodified plans: ok | 65 | 61 |
| Not enough information | 13 | 10 |
| Review | 3 | 1 |

The nine error types cover wrong yearly and total figures, tables that disagree, a period that ends mid-year, an agreement that ends too early, and missing statements. Reading and checking take under one second per plan. No language model is used, so there is no model cost.

**Do not read this as 100% accuracy.** The planted errors were written to match the checks, by the same author. The result shows that reading works across 17 plans from different applicants and that the checks fire. It says nothing about errors no check looks for.

The reader was committed before the held-out plans ran with it. An earlier version had run on those plans, and its pass or fail lines were seen, though not their text. They were run once with the final code.

## What validators record

21 validation and re-validation reports list 44 issues. One of the 21 found none. The list is in `eval/taxonomy.json`; the grouping is one person's reading.

| Could a check on public documents address it? | Issues |
|---|---:|
| Rule check on the plan | 3 |
| Forest check, only where the plan publishes its plots | 11 |
| No: needs unpublished sheets, or no check exists | 30 |

Area is the most common topic. Stand age, site class and growth values also recur. These live in calculation sheets that most projects do not publish. Of the four Tottori projects, only No. 100 publishes its plots.

**Consequence:** used on published plans, this tool covers a small part of a validator's work. Someone preparing an application has the full sheets, so checking those sheets would cover far more.

## Items raised on unmodified plans

| No. | Item | Reading |
|---|---|---|
| 482 | Harvest scheduled with no emissions, 2027 to 2031 | See Step 1 |
| 482, 588 | Permanence agreement ends 2042-03-31, duties run to 2043-03-31 | Same one-year gap in two projects. No. 588's report mentions the crediting period setting, so a late change to the period may have left the agreement date behind. That is a guess |
| 505 | No statement of intent to continue the management plan | The plan states the compensation duty and cites an agreement instead |

Whether these are false alarms needs someone who knows the scheme. Until then, no false-alarm rate is claimed.

## Not done

- The single-prompt language model baseline from the project brief. It needs a model provider and a budget.
- An evaluation of the forest check, whose limits were set on the only project it has run on.
- Harvest schedules: only No. 482's layout is read, so that check returns "not enough information" elsewhere.
