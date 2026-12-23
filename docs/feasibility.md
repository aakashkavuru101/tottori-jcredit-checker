# Step 0 feasibility

Updated 2026-12-24. **Gate passed; see the decision below.** All 13 documents were downloaded; plans were read for the forest location, conditions and corrections, not in full.

**Recommendation: use No. 100 as the first project for the forest check, and keep No. 482 for the rule checks.**

| Question | Answer |
|---|---|
| Are the documents text? | 12 of 13. No. 100's annex is a scan and needs OCR or transcription |
| Do the plans list plots? | **Only No. 100**, in its annex. See the table below |
| Do the register and plan map share a key? | Yes, `KEYCODE` |
| Can ten plots be joined? | Yes. All 28 of No. 100's monitoring areas join |
| Is the published plan the corrected version? | Supported. All five validation reports read say the listed issues were resolved before the opinion was given |

## What each plan reveals about location

| No. | Forest named by | Plot-level check |
|---|---|---|
| 100 | Compartments, plus lot and イロハ letter for each monitoring area | Possible |
| 329 | Certified plan number. States 409.86 ha, the same area as No. 100 | Possible for the whole forest. The 180.73 ha project area is not listed by plot |
| 230 | Seven compartments and a private owner | Not from open data: the register omits owners |
| 482 | One example plot and an unlabelled map | Totals only |

## No. 100 join test

Prefecture-owned plots in Hino compartments 47 to 54 total **409.86 ha** in the register, exactly the area stated by No. 100 and No. 329.

The annex names plots as in `734N1(1)ト`. The first part is the register's 地番. The letter's place in イロハ order is the 枝番, so ト is 7. This was a one-off feasibility test. The maintained check is described in [step2.md](step2.md).

| Check on 28 areas | Result |
|---|---:|
| Found in the register | 28 |
| Species equal to the register | 27 |
| Age equal, after adding the 12 years from FY2013 to April 2025 | 26 |
| Largest LiDAR class equal to the claim, single-species areas only | 24 of 27 |

Items a reviewer would want to see. Each is a prompt to look, not an error.

- **Area 19-2:** claimed cypress (0.58 ha). The register has only cedar on that branch.
- **Areas 5 and 7:** claimed cypress. In the 2019 LiDAR data the largest class is cedar for area 5 and broadleaf for area 7. The annex notes that ages for 5, 7 and 17 came from planting records.
- **Six plots** claim more area than the register holds, for example 9.83 against 8.44 ha. Plan areas are field-measured, so some difference is expected.

The register dates from 2025 and the plan from 2016. This was one project, checked by the same process that found the link.

## Corrections listed in the validation reports

| No. | Issue raised |
|---|---|
| 482 | Errors in treatment history |
| 329 | Missing statement accepting the compensation duty under condition 5 |
| 230 | Site class assumption, annual growth values, investment recovery calculation, monitoring parameters |
| 230, re-validation | Stem volume errors, treated area errors |
| 100 | Thinning year and stand age differed from the management plan in some areas |

The reports give categories, not plot numbers or values. That supports testing with injected errors.

## Register and map join

| Area | Register keys | Found on map |
|---|---:|---:|
| 日南町 | 34,824 | 99.5% |
| 日野町 | 16,912 | 99.6% |
| 倉吉市 | 34,655 | 92.6% |
| Whole prefecture | 419,053 | 96.1% |

- Drawn area over registered area in 日南町: median 1.00, 10th to 90th percentile 0.98 to 1.03.
- Area and age on the map equal the register's on every joined plot. They look like copies, so they are not independent evidence. The LiDAR species polygons are.
- 3,837 map keys cover several polygons, and 26,216 register keys have several species rows.
- The shapefiles have no `.prj`. Their bounds match Tottori in EPSG:6673.
- The register includes growth (成長量) and site class (地位級). The growth unit is `TODO: verify`.

## Can register attributes identify the No. 482 plots?

Not on the two fields tried. The plan registers 2,109.38 ha.

- Municipal ownership (所有形態 = 市町村) in 日南町 totals 2,716.9 ha.
- The certified-plan flag (森林経営認定有無 = 1) totals 3,017.9 ha, and covers no row in 407林班, which the plan names.

## Observations in the No. 482 plan

Candidates for review, not errors. No methodology text has been checked yet.

- Registered area is 2,109.38 ha (p.3), while the species table totals 2,108.80 ha (p.5).
- Final harvest is 9.91 ha in the area table (p.3), while the condition 2 text says 26.14 ha of stands with planned harvest (p.8). The definitions may differ.
- The schedule lists clear-cutting every year to 2031 (p.6), while project emissions are zero from FY2027 (p.18). Those stands may lie outside the project area.
- **False-alarm trap:** the p.6 table shows cypress clear-cutting of "1" ha in 2025 with a subtotal of 7.90 ha, beside 7.40 ha of cedar. The cell is probably 0.50 rounded for display. Sum checks need a rounding tolerance.

## Decision

2026-12-24, owner: use No. 100 for the plot-level forest check and No. 482 for the rule checks. Step 1 can start.

Still open: Tottori's yield table and the 20 m mesh columns. The FO-001 PDFs for versions 2.1, 2.4, 3.2 and 5.1 have been downloaded. Step 1 results are in [step1.md](step1.md).
