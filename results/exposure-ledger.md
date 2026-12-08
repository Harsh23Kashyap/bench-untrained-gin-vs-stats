# Exposure ledger

Which data each step saw before the seal. The evaluation cohort (PROTEINS, IMDB-BINARY) must show no rows here before results/freeze.json exists.

| Date | Step | Data touched | Labels seen | Purpose |
|---|---|---|---|---|
| 2026-12-05 | Download | MUTAG, PROTEINS, IMDB-BINARY zip files to the shared cache | No (files listed and the first 3 edge lines of MUTAG printed; label value sets printed with sort -u) | Pin sha256 |
| 2026-12-05 | Unit tests | Synthetic toy graphs only | n/a | Code checks |
| 2026-12-05 | Baseline | MUTAG, all 188 graphs, arms gin and stats, seeds 0 to 4 | Yes | Fidelity check |
| 2026-12-05 | Power check | MUTAG baseline predictions | Yes | Discriminating-power calculation |
| 2026-12-05 | Seal | results/freeze.json written at 16:41 +0530; no evaluation-cohort probe before it | n/a | Freeze |
