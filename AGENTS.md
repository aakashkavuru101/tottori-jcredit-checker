# Working rules

- Never invent a clause, constant, URL or column name. Mark unknowns `TODO: verify`.
- Label facts, hypotheses and proposals separately. A hypothesis becomes a fact only after opening the source file.
- Code decides anything numeric. A language model may extract and interpret text; it does no arithmetic.
- No finding without a clause ID and a page reference. Allowed results: `ok`, `review`, `not_enough_information`.
- Keep registry PDFs and prefecture data out of Git. Record URL, date and SHA-256 in `data/SOURCES.md`.
- Do not copy personal names or addresses from plans into fixtures, logs or screenshots.
- Claim no accuracy figure that the evaluation script did not produce.
- Step 0 is a gate: finish `docs/feasibility.md` and wait for the owner's decision before building checks.
