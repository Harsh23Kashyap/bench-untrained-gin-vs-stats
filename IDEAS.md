# Ideas

## Candidates

1. Redundancy test: concatenate the statistics vector with the untrained GIN embedding and measure the paired per-graph accuracy change over statistics alone, on a dataset with node labels (PROTEINS) and one without (IMDB-BINARY). Cost: one extra probe per seed.
2. Size ablation: replace the GIN's sum pooling with mean pooling, which removes node count from the embedding, and measure the accuracy drop. Tests how much of the untrained GIN's score comes from graph size.
3. Seed sensitivity: separate the GIN initialization seed from the fold seed and report the spread of untrained GIN accuracy across 20 initializations at a fixed split. Tests whether the 0.2 to 0.7 point stds in Table 2 understate initialization variance.
4. Paired re-analysis of Table 2 gaps: report McNemar discordant counts for untrained GIN versus statistics instead of seed std. Needs no new method, only per-graph predictions.

## Novelty check

Not searched (quick depth). Closest paper met in the reading: the paper itself (arXiv 2509.01541v1), whose Table 3 ablates the statistics vector but not the GIN, and InfoGraph (Sun et al., ICLR 2020), the source of the probe protocol. No claim of novelty is made.

## Chosen hypothesis

Candidate 1, with candidate 2 as the mechanism check.

Mechanism: with constant node input (IMDB-BINARY), a frozen sum-pooled GIN can only encode graph structure reached by 3 rounds of neighbor summation, much of which is node count and degree distribution, which the statistics vector already holds. With one-hot node labels (PROTEINS), the GIN also encodes counts of node-label neighborhoods, which the statistics vector lacks.

Prediction: accuracy(statistics + GIN) minus accuracy(statistics) is at least +1.5 points on PROTEINS and inside ±1.5 points on IMDB-BINARY. Mechanism check: on IMDB-BINARY, mean pooling lowers untrained GIN accuracy relative to sum pooling, showing that size carries part of the GIN's signal there.

Outcomes that can be told apart: (a) gain on PROTEINS and tie on IMDB-BINARY supports the hypothesis; (b) a tie on both says the GIN adds nothing beyond statistics even with node labels; (c) a gain on IMDB-BINARY contradicts the mechanism.
