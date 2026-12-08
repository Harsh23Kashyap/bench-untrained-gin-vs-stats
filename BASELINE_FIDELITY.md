# Baseline fidelity

Written 2026-12-05 before the baseline ran. Evidence label for the numbers below: separately implemented local validation (no author code or released outputs exist, so this is a reimplementation, not a released-output replay).

## Reported

arXiv 2509.01541v1, Table 2 (Appendix C.2), accuracy % as mean ± std over 5 seeds, 10-fold stratified linear SVM probe:

- MUTAG: Untrained GNN 88.26 ± 0.57, Handcrafted statistics 86.19 ± 1.33.
- PROTEINS: Untrained GNN 74.61 ± 0.65, Handcrafted statistics 73.80 ± 0.31.
- IMDB-BINARY: Untrained GNN 68.20 ± 0.22, Handcrafted statistics 70.06 ± 0.45.

Reported ordering: untrained GIN above statistics on MUTAG (by 2.07 points) and PROTEINS (0.81), statistics above untrained GIN on IMDB-BINARY (1.86).

## Ours

Development slice: MUTAG only (188 graphs), both arms, seeds 0 to 4. PROTEINS and IMDB-BINARY are held back for the sealed evaluation and are not run before the seal.

Setting differences, all forced by details the paper does not state:

- GIN written in numpy (not PyTorch Geometric): eps 0, 2-layer MLP per layer, ReLU, BatchNorm in eval mode with initial statistics (a constant scale of 1/sqrt(1 + 1e-5)), sum pooling per layer, 3 layers of width 32 concatenated to 96 numbers. Weights and biases drawn from U(-1/sqrt(fan_in), 1/sqrt(fan_in)), the PyTorch Linear default; the random stream differs from PyTorch's.
- Node input: one-hot node labels for MUTAG (7 values) and PROTEINS (3 values); a constant 1 for IMDB-BINARY.
- Seed: one seed sets both the GIN initialization and the fold split.
- Probe: StandardScaler and LinearSVC (max_iter 20000) fit on the 9 training folds; C from {0.001, 0.01, 0.1, 1, 10, 100, 1000} by inner stratified 5-fold CV. The paper's C grid and whether it scales GIN embeddings are not stated.
- Statistics: node count, mean degree, 5-bin degree histogram as fractions, bin edges equal-width from 0 to the dataset's maximum degree.

## Tolerance

Stated before running. Each arm on MUTAG is within tolerance if our 5-seed mean is within 3.0 points of the reported mean. The 3.0 points is about 1.2 times the binomial standard error of one 188-graph accuracy near 87% (sqrt(0.87 × 0.13 / 188) = 2.5 points). The ordering is reproduced if the untrained GIN mean is at or above the statistics mean; because the reported gap (2.07 points) is smaller than that standard error, a reversed ordering with a paired 95% interval that includes +2.07 is recorded as "ordering not resolved at n = 188", not as a contradiction.

## Verdict

Filled 2026-12-05 after the run (actual local execution; logs in results/baseline/progress.jsonl, gzip receipts in results/baseline/receipts/, per-graph predictions in results/baseline/MUTAG-gin.json and MUTAG-stats.json).

- Untrained GIN on MUTAG: 88.73 ± 1.62 over 5 seeds (reported 88.26 ± 0.57). Difference +0.47 points: within tolerance.
- Statistics on MUTAG: 87.15 ± 0.71 (reported 86.19 ± 1.33). Difference +0.96 points: within tolerance.
- Ordering: untrained GIN above statistics by 1.60 points (reported 2.07), same direction. Paired seed-pooled 95% CI over 188 graphs: [-1.75, +4.94]. The CI includes 0, so the ordering is reproduced in direction but not resolved at n = 188, as anticipated in Tolerance.
- Our GIN seed std (1.62) is about 3 times the reported 0.57; our seed changes both the initialization and the folds, which may account for it (not tested).
- LinearSVC convergence warnings: 3 of 50 GIN folds (seed 1: 1, seed 4: 2), 0 of 50 statistics folds.
- Time: 68.2 s for the GIN arm and 9.9 s for the statistics arm, 5 seeds each, wall clock including process start.

Decision: baseline accepted as within tolerance on the development slice. PROTEINS and IMDB-BINARY baselines were not run before the seal.
