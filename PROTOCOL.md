# Protocol: does an untrained GIN add information beyond handcrafted graph statistics?

## Status at registration

UNRUN; locally frozen on 2026-12-05 by results/freeze.json. Before the seal only the MUTAG development slice was run (BASELINE_FIDELITY.md, results/exposure-ledger.md). No PROTEINS or IMDB-BINARY probe has been run.

## Question

In arXiv 2509.01541v1 (Table 2), a frozen random GIN and a 7-number statistics vector score within about 2 points of each other. Does the untrained GIN carry information that the statistics vector lacks, and does that depend on whether nodes carry labels?

## Hypothesis

With one-hot node labels (PROTEINS), concatenating the untrained GIN embedding to the statistics vector raises probe accuracy by at least 1.5 points with a 95% CI above 0. With constant node input (IMDB-BINARY), the same concatenation changes accuracy by less than the 3.0-point equivalence margin (a tie), because a sum-pooled GIN on structure alone mostly re-encodes node count and degree distribution.

## Data

TU Dortmund PROTEINS (1,113 graphs, 2 classes, 3 node labels) and IMDB-BINARY (1,000 graphs, 2 classes, no node features), sha256 pinned in FEASIBILITY.md. Node input: one-hot node labels for PROTEINS, constant 1 for IMDB-BINARY.

## Evaluation cohort

Rule fixed now: every graph of PROTEINS and IMDB-BINARY, seeds 0, 1, 2, 3, 4. The development slice used before the seal is MUTAG (188 graphs), which is not part of the evaluation cohort. The power check (results/power_check.json) gives the smallest cohort that clears the precision floor of a 2.0-point CI half-width: 988 graphs at a 15% discordant rate, 540 at the 8.2% rate seen on MUTAG. The full datasets (1,000 and 1,113 graphs) are therefore the smallest cohort that clears the floor at the higher rate; no subsampling.

## Methods

src/tugraph.py, run by scripts/run_extension.py through scripts/worker.py, scored by scripts/endpoint.py. Arms:

- stats: node count, mean degree, 5-bin degree histogram as fractions (equal-width bins from 0 to the dataset's maximum degree).
- stats_gin: stats concatenated with the 96-number untrained GIN embedding.
- gin: (both datasets) frozen random 3-layer GIN (eps 0, 2-layer MLP of width 32, ReLU, eval-mode BatchNorm), sum pooling per layer, concatenated.
- gin_mean: the same GIN with mean pooling (IMDB-BINARY only, mechanism check).

Probe for every arm: 10-fold stratified CV; on each training split StandardScaler then LinearSVC (max_iter 20000) with C in {0.001, 0.01, 0.1, 1, 10, 100, 1000} chosen by inner stratified 5-fold CV. Seed s sets both the GIN weights and both fold splits. Out-of-fold predictions are kept for every graph.

Mechanism check: on IMDB-BINARY, accuracy(gin_mean) minus accuracy(gin). If sum pooling carries a size signal, the difference is negative with a 95% CI below 0.

## Control

The statistics vector alone (arm stats), on the same folds and seeds. It is the strongest equally informed baseline in the paper's Table 2 summary for these datasets, uses the same probe, and sees the same graphs.

## Primary endpoint

Per dataset, the seed-pooled accuracy difference stats_gin minus stats in points, over all graphs. Numerical targets: PROTEINS difference at least +1.5 with CI lower bound above 0 ("gain"); IMDB-BINARY CI inside (-3.0, +3.0) ("tie").

## Analysis plan

- Independent unit: the graph. For each graph, correctness is averaged over the 5 seeds; the difference of these averages between arms is the per-graph score. Seeds and folds are not independent units; they are averaged inside each graph.
- Clustering: none beyond seeds, which are averaged within graph.
- Estimate: mean per-graph difference times 100; SE from the per-graph standard deviation over sqrt(n); 95% CI as mean ± 1.96 SE (scripts/analyze.py, seed_pooled).
- Minimum detectable effect and sample size: from the MUTAG development slice, 8.2% of graphs were discordant per seed and seed pooling cut the SE to 0.83 of the per-seed SE. At n = 1,000 this gives a projected CI half-width of 1.47 points (8.2% discordant) to 1.99 points (15%), and an MDE at 80% power of 2.10 to 2.84 points. The 1.5-point gain target is below the MDE, so a true 1.5-point gain may be classified as inconclusive; this is accepted and stated.
- Discordant-pair floor: at least 20 discordant graphs per seed on a dataset, on average, for a "gain" or "loss" verdict; below that the dataset is inconclusive.
- Equivalence margin for a tie: ±3.0 points (both CI bounds inside). The pre-power-check draft had ±1.5 points; the power check showed a CI half-width near 1.5 to 2.0 points, which would make a tie nearly impossible to declare, so the margin was widened to 3.0 before the seal.
- Precision floor: if the observed CI half-width exceeds 2.0 points, the dataset verdict is "inconclusive".
- Verdicts (scripts/endpoint.py): gain, tie, loss, inconclusive per dataset. Hypothesis "supported" if PROTEINS is gain and IMDB-BINARY is tie; "contradicted" if IMDB-BINARY is gain; "not supported" if both are tie; otherwise "inconclusive".
- Seeds: 0 to 4, fixed.

## Secondary measures

- Accuracy mean ± std over seeds for every arm (comparable to Table 2 for stats and gin).
- Untrained GIN and stats on PROTEINS and IMDB-BINARY versus the paper's Table 2 values (fidelity on the evaluation datasets, read only after the primary endpoint is computed).
- Convergence warning counts per arm.
- Per-seed discordant counts.

## Costs

35 probes (PROTEINS 3 arms, IMDB-BINARY 4 arms, 5 seeds each). Estimated 10 to 45 minutes on CPU, not timed; MUTAG's 10 probes took 78 s. Run under the shared heavy-job lock.

## Rerun tolerance

A clean rerun (same code, seeds, data) must reproduce every out-of-fold prediction exactly; LinearSVC with a fixed random_state and fixed folds is deterministic on one machine. Allowed drift if the platform changes: 0.5 points per arm mean and the same verdict per dataset.

## Failure handling

- A worker that exits non-zero stops the run; its receipt and progress line are kept; a fix goes into AMENDMENT-1.md and a new run directory (run-2), never an overwrite of run-1.
- If convergence warnings exceed 20% of folds in an arm, that arm's result is reported with the count and marked as a caveat; the analysis is not changed.
- If the seal check fails, the runner refuses to start.

## Validation scope

Validated before the seal: unit tests on toy graphs (tests/test_core.py, 8 passed, including the discordant-pair floor), the MUTAG baseline within 3.0 points of Table 2 for both arms. Not validated: agreement with PyTorch Geometric's GIN numerically, the paper's unstated details (C grid, IMDB-BINARY input, histogram bins), and any GCL row. The result speaks to this reimplementation and these 2 datasets only.

## Unrun

- The evaluation run: cd <workspace>/toolkit && python3 -m prt heavy -- ./environment/.venv/bin/python ./scripts/run_extension.py
- The endpoint: ./environment/.venv/bin/python ./scripts/endpoint.py ./results/extension/run-1
- PROTEINS and IMDB-BINARY baselines against Table 2 (covered by the evaluation run's stats and gin arms).
- Novelty search (quick depth).
