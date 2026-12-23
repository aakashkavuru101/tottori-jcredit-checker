# Step 1: rule checks on No. 482

2026-12-24. Rules come from FO-001 version 5.1 and the forest monitoring rulebook version 3.10, read from the PDFs. No language model is used: this form's tables extract cleanly. Step 3 later added two checks that compare the summary with the detail tables.

| Check | Result | Basis |
|---|---|---|
| C2 net absorption above zero | ok | Recomputed 29,350 t-CO2 over FY2025 to FY2032 |
| C2 yearly sums | ok | All eight years and the total match |
| C2 harvest emissions | **review** | 15.53 ha of final harvest in 2027 to 2031 has no emissions |
| C3 thinning planned | ok | 86.70 ha scheduled |
| C5 period length | ok | 2025-04-01 to 2033-03-31 |
| C5 continuation and compensation duty | ok | Both stated |
| C5 permanence agreement | **review** | Ends 2042-03-31. The duties run to 2043-03-31 |

## The two review items

**Harvest emissions.** The methodology counts every stand harvested in the crediting period within the registered forest (p.1). The schedule on plan p.6 covers that forest. A possible explanation is that the current management plan ends in March 2027. Condition 2 would probably still pass: at the plan's own highest rate, about 473 t-CO2 per ha in FY2025, the missing area is roughly 7,400 t-CO2 against 29,350. That is an estimate, not a finding.

**Permanence agreement.** Appendix 4-1 asks rights holders to accept the implementer's duties, which run until ten years after the period ends. The stated agreement stops one year earlier. The agreement itself is not published, so it may contain a renewal term.

The plan was validated and registered. These are questions for a reviewer, not proof of an error.

## Limits

- Only version 5.1 rules are encoded. Other versions stop with a message.
- C1, C4, C6 and A1 are not checked. The thinning check relies on the plan's own statement about location.
- The schedule's year labels are treated as fiscal years. `TODO: verify`.
- Tests use synthetic plans with one injected error each. They test the code and are not an accuracy measurement.
- The formula reproduces the reference value: cedar, age 40, 1.0 ha, 10 m³/ha/year gives 8.1251 t-CO2/year.
