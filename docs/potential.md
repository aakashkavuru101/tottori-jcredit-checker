# Which forests might qualify: Nichinan

Updated 2026-12-27. `python -m jcredit.potential 日南町 --species tree_species_31401.gpkg` writes one HTML page to `data/work/`. The page has Japanese and English text. It needs a network connection for Leaflet and the 地理院タイル background.

**It is a first look, not an eligibility decision.**

## Result

Planted cedar, cypress and larch, register as of 2025-04-01. Absorption is gross: final-harvest emissions are not subtracted.

| Evidence in the register | Municipal ha | Municipal t-CO2/yr | Other ha | Other t-CO2/yr |
|---|---:|---:|---:|---:|
| Planted since April 1990 (age 34 or less) | 148.1 | 1,233 | 1,035.9 | 9,144 |
| Cut recorded since 2007, stand older than the cut | 704.4 | 3,595 | 4,560.4 | 21,529 |
| No work recorded | 565.5 | 2,746 | 7,959.3 | 36,343 |

The page opens with the first two rows of "Other": 5,596 ha and about 30,700 t-CO2 a year. Municipal forest is off by default because the town already has project No. 482. Other registered projects in the town have not been searched for.

## Comparison with a registered project

No. 482 is the town's own project. For FY2028 to FY2032, when it counts no harvested wood, its plan states 4,154 to 4,284 t-CO2 a year. Divided by its 729.59 ha project area, that is 5.69 to 5.87 t per ha.

This method gives 5.66 t per ha for municipal stands with evidence of work (852.5 ha). The two sets of stands are not the same, and the plan may use the same prefecture growth tables. The match supports the arithmetic and the growth unit; it is not an accuracy figure.

## Inferred: the growth unit

The register does not state the unit of 成長量. Treating it as the row's total in m3 per year fits its own volumes. For cedar and cypress in site classes 1 and 2, growth per hectare summed over ages 25 to 55 is 3.9 to 4.9% above the rise in volume per hectare. An official definition is still `TODO: verify`.

## Known limits

- **Certified plans:** condition 1 needs a certified forest management plan. The register flag covers no municipal planted cedar, cypress or larch here, although No. 482 has a certified plan. The page shows the flag but does not filter on it.
- **Recorded cuts** have no type in the register. A standing older stand suggests thinning; it does not prove it.
- **No record is not a no.** Subsidy papers may show older work, and work done after the start of the crediting period also counts (FO-001 v6.6, p.1).
- **LiDAR** shows the listed species on at least half of the listed area for 11,735 of 14,974 ha: 87% of cedar, 63% of cypress, 16% of larch. The survey is from 2018, so later planting cannot match.
- **Register areas** exceed the drawn plot by more than 20% and 0.5 ha on 15 plots, about 25 ha in total. They are used as published.
- **Young stands** rank high because growth peaks at about 10 to 20 years. Their absorption falls later.
- **Left out:** pine, because the register does not separate アカマツ and クロマツ; broadleaf; and natural forest, which can count only in restricted zones. 27.4 ha have no shape on the plan map.

The map groups plots into 準林班 and shows no lot numbers. The source data has no owner names.
