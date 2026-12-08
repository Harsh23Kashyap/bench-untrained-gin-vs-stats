# Paper selection

Checked 2026-12-05. Quick depth: 2 candidates read against the feasibility gate, first pass taken.

Gate: verified authorship with the professor as an author, open access, code with a readable license or a mechanism small enough to reimplement with licensed pip packages, public data, CPU-only Apple laptop with free tools, primary experiment plus its clean rerun under about 30 minutes (about 15 minutes each, estimated conservatively), and a scale at which the reported effect still shows.

## Candidate 1: Graph Contrastive Learning versus Untrained Baselines: The Role of Dataset Size

- Venue and year: arXiv 2509.01541v1, 2025 (12 pages, 5 figures).
- Authors: Smayan Khanna, Doruk Efe Gökmen, Risi Kondor, Vincenzo Vitelli. Kondor is author 3 of 4. All four listed under University of Chicago in the arXiv source (main.tex author block, uchicago.edu addresses).
- Open access: https://arxiv.org/abs/2509.01541 (PDF and LaTeX source bundle).
- Code: none released. Appendix F: "We will release all code upon acceptance." The mechanism (frozen randomly initialized 3-layer GIN, a 7-number graph statistics descriptor, linear SVM with 10-fold stratified cross-validation) can be reimplemented with PyTorch Geometric (MIT license, read at https://raw.githubusercontent.com/pyg-team/pytorch_geometric/master/LICENSE) and scikit-learn (BSD-3-Clause). PyGCL (Apache-2.0, read at https://raw.githubusercontent.com/PyGCL/PyGCL/main/LICENSE) implements GraphCL if a trained GCL arm is needed.
- Data: TU Dortmund graph classification datasets (MUTAG 188 graphs, PROTEINS 1113, IMDB-BINARY 1000, per the paper's Table 1), downloadable through PyG's TUDataset loader. The TU collection page does not state one license for all datasets; record each dataset's source citation at download.
- Feasibility gate:
  - Authorship: pass.
  - Access: pass.
  - Artifact: partial. No author code; a reimplementation from the stated protocol with licensed pip packages is needed.
  - Data: pass (public, small).
  - Compute fit: pass by estimate. The untrained GIN and statistics baselines need one forward pass and an SVM grid per fold; on MUTAG, PROTEINS and IMDB-BINARY with 5 seeds this is estimated at under 10 minutes on CPU. Not yet timed here.
  - Scale: pass. The reported TU result is itself at small scale (188 to 1113 graphs), so the effect is tested at the size where the paper reports it.
  - Gate result: pass (with a reimplementation, labeled as such).
- Substance scores: scientific value 18/30 (a sanity check of a common evaluation protocol), centrality 12/25 (Kondor is a middle author; the topic is graph learning rather than his core equivariance or MMF work, though the GIN encoder is a permutation-invariant network), headroom 14/20 (the paper quotes most GCL numbers from prior work and reports one protocol; the untrained-encoder gap can be tested for sensitivity), scale invariance 13/15, application and fit 6/10. Total 63/100.

## Candidate 2: Fast Temporal Wavelet Graph Neural Networks

- Venue and year: arXiv 2302.08643v3; PMLR volume 228 (NeurIPS 2023 workshop on Symmetry and Geometry in Neural Representations), 2024.
- Authors: Duc Thien Nguyen, Manh Duc Tuan Nguyen, Truong Son Hy, Risi Kondor. Kondor is author 4 of 4 (per arXiv metadata and the repository's citation block).
- Open access: https://arxiv.org/abs/2302.08643
- Code: https://github.com/HySonLab/TWGNN. No LICENSE file (raw.githubusercontent.com returned 404 on both main and master, 2026-12-05). Code would stay in private/.
- Data: METR-LA, PEMS-BAY traffic and AJILE12 ECoG.
- Feasibility gate:
  - Authorship: pass.
  - Artifact: fail for public use (no license).
  - Compute fit: fail by estimate. Training spatio-temporal forecasters on METR-LA (207 sensors, several months of 5-minute readings) on CPU is not expected to fit 15 minutes.
  - Gate result: fail.
- Substance scores: scientific value 20/30, centrality 18/25 (uses MMF, his method), headroom 12/20, scale invariance 6/15, application and fit 7/10. Total 63/100. Not considered further because it fails the gate.

## Chosen paper

Chosen paper: Candidate 1, "Graph Contrastive Learning versus Untrained Baselines: The Role of Dataset Size" (arXiv 2509.01541v1).

Why: it is the first candidate that passes the gate. Its primary TU-dataset result (Table 2 rows for the untrained GNN and handcrafted statistics, set against the GCL rows) runs on public data of at most 1113 graphs per dataset with pip packages, at the same scale the paper reports. Candidate 2 is closer to Kondor's MMF work but has no license and does not fit the CPU budget. The cost of the choice: no author code, so any reproduction is a separately implemented reimplementation of the stated protocol, and the GCL comparison numbers in Table 2 are partly quoted by the authors from earlier papers.
