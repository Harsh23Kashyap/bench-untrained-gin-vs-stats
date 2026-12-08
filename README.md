# Untrained GIN versus handcrafted statistics on TU graph benchmarks

An independent reimplementation study of one baseline comparison in "Graph Contrastive Learning versus Untrained Baselines: The Role of Dataset Size" (Khanna, Gökmen, Kondor, Vitelli; arXiv 2509.01541v1, 2025).

## Question

Does a frozen, randomly initialized 3-layer GIN carry information about graph labels that a 7-number handcrafted statistics vector lacks? We measure the linear-probe accuracy of statistics plus GIN minus statistics alone, on the same folds and seeds.

## Finding

Inconclusive on both datasets under the sealed protocol (actual local execution, 5 seeds, 10-fold stratified cross-validation):

- PROTEINS (1,113 graphs): +3.61 points, 95% CI [+1.33, +5.89]. Control (statistics alone) 70.51; statistics plus GIN 74.12.
- IMDB-BINARY (1,000 graphs): +6.88 points, 95% CI [+4.26, +9.50]. Control 65.14; statistics plus GIN 72.02.

Both CI half-widths (2.28 and 2.62 points) exceed the 2.0-point precision floor sealed before the run, so neither counts as a gain. The predicted IMDB-BINARY tie failed outright. A mean-pooling check (-0.56 points, CI [-1.13, +0.01]) did not support the size-signal explanation. Details: FINDINGS.md, CLAIMS.md.

## What was reproduced, extended and built

- Reproduced: the untrained GIN and statistics rows of Table 2 on a MUTAG development slice (188 graphs): GIN 88.73 against the reported 88.26, statistics 87.15 against 86.19, both within the 3.0-point tolerance.
- Extended and measured: the sealed comparison above on PROTEINS and IMDB-BINARY, plus the pooling check. On PROTEINS and IMDB-BINARY our statistics arm scores 3.29 and 4.92 points below the paper's statistics row, and the IMDB-BINARY ordering of GIN and statistics is reversed from the paper. We read this as a difference in setup: the paper does not define its statistics vector, and ours is a guess.
- Application: website/ shows 16 disagreement graphs per dataset with a degree strip, a 5-seed correctness grid, a compare picker, seed step-through and JSON export.

## Install, test, validate, rerun

```
cd environment && uv sync --frozen && .venv/bin/python -m pytest -q ../tests
```

Data: TU Dortmund zips for MUTAG, PROTEINS and IMDB-BINARY (sha256 in FEASIBILITY.md); set TU_ROOT to the unzipped folder.

- Extension run: `environment/.venv/bin/python scripts/run_extension.py --run run-1`
- Validator (separate code, no producer imports): `environment/.venv/bin/python validate/validate_extension.py`
- Rerun comparison: `python3 validate/compare_rerun.py results/rerun-1 results/rerun.json`

## Site

```
cd website && npm ci && npm run build && npm run check && npm run preview
```

SITE_BASE sets the base path (default `./`).

## Evidence labels

"actual local execution" (run on our machine), "separately implemented local validation" (validate/), "clean rerun" (results/rerun-1). Nothing here replays author outputs; no author code exists.

## Limits

- Reimplementation in numpy, not the authors' code and not checked numerically against PyTorch Geometric.
- Our statistics vector (node count, mean degree, 5-bin degree histogram) uses our own guess at the degree-histogram bin edges, which the paper does not state.
- One seed sets both GIN weights and fold split.
- 2 datasets, 1 encoder, no contrastive learning arm.
- The clean rerun covers 5 of 7 arms (120 of 120 fields identical); the PROTEINS statistics plus GIN and GIN arms were not rerun.

## Licenses and credits

Our code: MIT (LICENSE). Dependencies and data: DATA_AND_LICENSES.md and THIRD_PARTY_NOTICES.md.

Built by Harsh Kashyap. An independent study of arXiv 2509.01541v1; not affiliated with or endorsed by its authors.

## Running the scripts from this repository

The scripts import one helper module, prt.integrity (file hashes and run receipts), which is included in vendor/prt/. Run them from the repository root with PYTHONPATH=vendor, for example `PYTHONPATH=vendor python3 -B scripts/<script>.py`. Where a command above sets PYTHONPATH=../../toolkit, use PYTHONPATH=vendor instead.
