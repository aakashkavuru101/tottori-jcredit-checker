# Step 2: forest check on No. 100

2026-12-24. Compares the 28 monitoring areas in No. 100's annex with the forest register (April 2025) and the LiDAR species map (surveyed 2019).

| Check | ok | review | not enough information |
|---|---:|---:|---:|
| Species against the register | 27 | 1 | 0 |
| Age against the register | 27 | 0 | 1 |
| Area against the register | 22 | 5 | 1 |
| Species against LiDAR | 26 | 2 | 0 |

## Review items

| Area | Claim | Data |
|---|---|---|
| 5 | 5.60 ha cypress | LiDAR shows 1.32 ha of cypress |
| 7 | 5.93 ha cypress | LiDAR shows 2.13 ha of cypress |
| 19-2 | 0.58 ha cypress | The register lists only cedar. LiDAR does show some cypress there |
| 4, 10, 13, 14, 18 | 1.62 to 9.83 ha | 14 to 38% less area in the register |

The project was validated and registered. Field-measured areas can exceed register areas, and the register and LiDAR can both be wrong, so each item is a question.

## How it decides

- **Area:** review when the claim is more than 10% above the register. Areas split by thinning year are summed per plot first.
- **Age:** review when it differs by more than one year after adding the years between the two dates.
- **LiDAR:** review when the claimed species covers less than half of the claimed area, capped at the plot's size.

These three limits are proposals. They were chosen while looking at this project, so its results do not measure accuracy. Test them on another project before relying on them.

## Limits

- The annex is a scan and was transcribed by hand into `data/plans/00100_monitoring_areas.json`. Its areas sum to the plan's 76.86 ha.
- The register was updated after the plan was written. Agreement may mean both came from the same records.
- The plot naming rule (lot number plus イロハ letter) is confirmed for this project only.
- FO-001 version 2.1 uses a carbon factor of 0.5. The formula in `jcredit.absorption` uses 0.51 from a later rulebook, so do not apply it to No. 100 yet.
