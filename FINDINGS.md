# Findings

Question: in arXiv 2509.01541v1 (Table 2), does a frozen, untrained GIN carry information that a 7-number handcrafted statistics vector lacks? Everything below is from our numpy reimplementation, run on this laptop on 2026-12-05 (actual local execution, results/extension/run-1). No author code exists, so none of it is a replay of the authors' outputs.

## Primary result

Both datasets came out inconclusive under the sealed protocol, so the hypothesis is inconclusive.

- PROTEINS (1,113 graphs, 5 seeds): adding the untrained GIN embedding to the statistics vector raised probe accuracy by +3.61 points, 95% CI [+1.33, +5.89]. On average 211.4 graphs per seed were classified correctly by one arm and not the other. The CI half-width is 2.28 points, above the sealed 2.0-point precision floor, so the verdict is inconclusive even though the interval lies above 0.
- IMDB-BINARY (1,000 graphs, 5 seeds): +6.88 points, 95% CI [+4.26, +9.50], 224.4 discordant graphs per seed. Half-width 2.62 points, above the floor: inconclusive.

## Control beside it

The control is the statistics vector alone, on the same folds and seeds. Mean accuracy over 5 seeds:

- PROTEINS: statistics 70.51, statistics plus GIN 74.12, GIN alone 73.69.
- IMDB-BINARY: statistics 65.14, statistics plus GIN 72.02, GIN alone 71.56, GIN with mean pooling 71.00.

## What failed

- The IMDB-BINARY prediction failed outright. We predicted a tie inside a 3.0-point margin; the whole interval lies above +3.0. Without the precision floor, the sealed rules would have scored IMDB-BINARY a gain and the hypothesis "contradicted". The floor was sealed before the run and was applied as written.
- The mechanism check did not support the size-signal explanation. On IMDB-BINARY, mean pooling minus sum pooling was -0.56 points, 95% CI [-1.13, +0.01]; the prediction needed the upper bound below 0.
- The PROTEINS gain target (at least +1.5 points with the CI above 0) was met in the point estimate and the interval, but the precision floor rules it inconclusive.

## Comparison with the paper (secondary, read after the endpoint)

Our arms against Table 2 (paper value in parentheses):

- PROTEINS: GIN 73.69 (74.61), statistics 70.51 (73.80).
- IMDB-BINARY: GIN 71.56 (68.20), statistics 65.14 (70.06).

On IMDB-BINARY the paper reports statistics 1.86 points above the untrained GIN; we find the GIN 6.42 points above statistics. We read this as a difference in setup, not as an error in the paper. Our statistics vector (node count, mean degree, 5-bin degree histogram) is a guess at the paper's unstated definition, and it scores 4.92 points below the paper's statistics row on IMDB-BINARY and 3.29 points below on PROTEINS. Both gaps exceed the 3.0-point tolerance we used on the MUTAG development slice. A weaker control would inflate every "statistics plus GIN minus statistics" difference above, so the size of the gains may reflect our statistics vector more than the GIN.

## Limits

- Reimplementation, not the authors' code: GIN in numpy with PyTorch-style uniform initialization but a different random stream; constant node input on IMDB-BINARY; our own C grid and feature scaling. None of these is checked against PyTorch Geometric numerically.
- The MUTAG baseline (188 graphs) matched Table 2 within 3.0 points for both arms (GIN 88.73 versus 88.26, statistics 87.15 versus 86.19), but that slice says little about the other 2 datasets, as the statistics gaps above show.
- One seed sets both the GIN weights and the fold split, so seed variance mixes the two.
- LinearSVC convergence warnings: at most 6 of 50 folds per arm (PROTEINS statistics plus GIN), under the 20% caveat level.
- The result covers 2 datasets and this one encoder. No graph contrastive learning arm was run.

## Validation and rerun

- A separately written validator (no imports from the producer code) recomputed both endpoints, the mechanism check, the verdict, 35 per-seed accuracies and every per-seed discordant count from raw out-of-fold predictions; all matched. It rejected 9 of 9 planted corruptions (separately implemented local validation).
- Clean rerun: 5 of 7 arms rerun in the same locked environment, 120 of 120 compared fields identical (clean rerun). The PROTEINS statistics plus GIN and GIN arms were not rerun, so the PROTEINS endpoint has a validated computation but only its control arm was rerun.

## Unrun

- Clean rerun of PROTEINS statistics plus GIN and GIN (about 34 minutes of worker time in run-1): mkdir results/rerun-2, then cd <workspace>/toolkit && python3 -m prt heavy -- bash -c 'for a in stats_gin gin; do PYTHONDONTWRITEBYTECODE=1 ./environment/.venv/bin/python -B ./scripts/worker.py PROTEINS $a --seeds 0 1 2 3 4 --out ./results/rerun-2/PROTEINS-$a.json; done', then python3 validate/compare_rerun.py results/rerun-2 results/rerun-2.json.
- Novelty search (skipped at quick depth).
- Any graph contrastive learning arm, and any check of our statistics vector against the paper's definition.
