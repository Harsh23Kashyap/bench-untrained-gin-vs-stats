# Substance

## What an expert learns

Under one reimplementation, a frozen random GIN adds 3.61 points on PROTEINS and 6.88 on IMDB-BINARY over a 7-number statistics vector, but both intervals are too wide for the sealed precision floor and our statistics vector scores 3.29 to 4.92 points below the paper's, so the gain may reflect a weaker control.

## Strongest objection

The control is not the paper's control. The paper names its 7 statistics but not the degree-histogram bin edges, and ours scores 4.92 points below the paper's row on IMDB-BINARY and 3.29 below on PROTEINS, so the "statistics plus GIN minus statistics" gains measure the gap to our guess of the statistics vector, not to the paper's.

## Auditor verdict

Accept. The 12 claims trace to run files and match the site text (gate claims PASS); the primary result is reported as inconclusive under the sealed 2.0-point floor, the failed IMDB-BINARY tie prediction is stated, and the weak-control objection above is shown on the site and in the email. Remaining gaps are named, not hidden: the PROTEINS statistics plus GIN and GIN arms were not rerun (2 of 7 arms), and the statistics vector uses guessed bin edges.
