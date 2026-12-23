# Application pre-check

2026-12-24. Step 3 showed that validators mostly correct plot areas, ages, site class and growth, which published plans leave out. The applicant's workbook contains all of them, so this check reads the workbook.

## What it checks

| Check | Question |
|---|---|
| ENTRY, SOURCE | Is anything missing that the calculation needs? Do assumed values name a source? |
| AREA | Is the treated area larger than the plot? |
| TREATMENT | Does the credited work match the history or plan, count as a treatment, and fall in an allowed year? |
| AGE | Does the age fit the planting year? |
| GROUP | One monitoring plot per 30 ha per species? Groups within 30 ha? |
| DUPLICATE | Is a place listed twice? |
| YIELD | Does each species and site class have coefficients and a yield table column? |
| CALC | Does an independent calculation give the form's yearly growth absorption? |
| PERIOD, NET, THINNING | Period length, positive net absorption, planned thinning |
| REGISTER | Tottori only: do species, age and area agree with the forest register? |

Rules come from FO-001 version 6.6 and the forest rulebook version 3.12.

## Evidence so far

- **Official filled-in example:** 7 plots, no findings. Growth absorption matches the form within 0.05 t-CO2 in each year from FY2025 to FY2032.
- **Current form, version 1.4.0:** No. 100's 28 published areas were typed into the blank form with placeholder groups. 22 matched the register. Real differences appeared, including a cypress area that the register lists as cedar.
- **Tests:** ten single entry errors, plus grouping, duplicate, overwritten calculation and register errors, each caught by the expected check. These were written to match the checks.
- **Validators' issues:** 30 of the 44 issues in `eval/taxonomy.json` fall in topics with a related check here, up from 3 for the published-plan check. A related check does not mean the actual error would have been caught: the reports do not give enough detail to test that.

## Japanese page

`python -m jcredit.web` opens a page where the user drops in the workbook. It shows the same findings in Japanese with the cells and the source document.

- The server listens on 127.0.0.1, refuses other host names and other sites, limits files to 60 MB, writes nothing to disk and logs no file names.
- Tried in Chrome on a filled current form and an unrelated Excel file. A 28-plot workbook took about 1.7 seconds.
- The Japanese wording has not been reviewed by a native speaker or a forestry practitioner.
- It still needs `uv` and a terminal to start. A double-click version does not exist yet.

## Limits

- Not tried on a real application in progress. That is the most useful next test.
- Reads managed-stand growth only. Natural forest, harvest emissions and wood products are not recomputed.
- It cannot see whether a measured area or tree height is true, only whether the workbook agrees with itself and the register.
- Values from the yield table are taken from the workbook. They are not compared with the prefecture's table.
- The register limits (10% area, one year of age) are proposals.
- The example uses an older layout without a version 6.6 mention. Both layouts load by heading.
