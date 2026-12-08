# Gap

Source: arXiv 2509.01541v1 (Khanna, Gökmen, Kondor, Vitelli), Section 2 and Appendix C, read 2026-12-05.

## Demonstrated

On 7 TU graph classification datasets (188 to 5,000 graphs), under the embedding-probe protocol (frozen encoder, linear SVM, 10-fold stratified CV, 5 seeds), the paper reports that a randomly initialized frozen 3-layer GIN and a 7-number handcrafted statistics vector (node count, mean degree, 5-bin degree histogram) match or beat five GCL methods on several datasets (Table 2, Figure 1). Example: on PROTEINS the untrained GIN scores 74.61 ± 0.65 against GraphCL's 74.39 ± 0.45. The authors read this as a sign that part of GCL's TU advantage comes from labels that correlate with simple graph statistics. Assumptions: one evaluation protocol only, some GCL rows quoted from earlier papers, GIN input features and SVM details not given for every dataset.

## Reproducible here

The two baseline rows (untrained GIN, statistics) on MUTAG, PROTEINS and IMDB-BINARY: public data of at most 1,113 graphs, one forward pass per seed, a small SVM grid, CPU only. No author code, so this is a separately implemented reimplementation from the protocol text. The GCL rows are not retrained here.

## Weakness

The paper shows that an untrained GIN scores close to the statistics vector but does not test whether the GIN carries information beyond those statistics. If a sum-pooled random GIN is mostly a random projection of size and degree structure, its accuracy is explained by the same statistics, and "untrained GNN" and "handcrafted statistics" are one baseline counted twice. The paper does not combine the two feature sets or remove size information from the GIN (for example by mean pooling). It also reports no paired, per-graph comparison: Table 2 gaps of 1 to 2 points on 188 to 1,113 graphs are inside one binomial standard error.

## Prior work

Not searched (quick depth). Within the paper, Table 3 ablates the statistics vector (a random Gaussian vector of the same size gives 65.95 ± 0.58 on MUTAG; the degree histogram alone gives 87.15 ± 0.22 on MUTAG) but does not ablate or combine the GIN. The closest paper met in the reading is InfoGraph (Sun et al., ICLR 2020), cited by the paper as the source of the embedding-probe protocol; it does not run this test either, as far as the paper's description goes.

## Outcomes

- Useful: on the dataset with informative node labels (PROTEINS), adding the untrained GIN to the statistics raises accuracy by at least the precision floor, while on IMDB-BINARY (constant node input) it does not. That separates "the GIN adds node-label information" from "the GIN repeats size and degree statistics".
- Tie: both differences fall inside the equivalence margin on both datasets; the two baselines are then interchangeable here.
- Failure: the GIN adds accuracy on IMDB-BINARY, where it sees only graph structure; then the statistics vector misses structure the GIN captures, and the mechanism proposed here is wrong.
