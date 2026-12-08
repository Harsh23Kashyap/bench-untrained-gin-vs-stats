# Feasibility

Checked 2026-12-05 on this laptop (Apple Silicon, macOS, CPU only).

## Tools

- Python 3.14.6 (Homebrew), uv 0.11.31.
- numpy 2.3.5, scipy 1.16.3, scikit-learn 1.9.1, pytest 8.4.2. Full pin set in environment/uv.lock.
- No PyTorch or PyTorch Geometric: the frozen GIN is a forward pass only, written in numpy and scipy.sparse (src/tugraph.py), which avoids a large install. This is a separately implemented reimplementation.

## Install commands used

```
cd environment
UV_CACHE_DIR=<workspace>/cache/uv uv lock
UV_CACHE_DIR=<workspace>/cache/uv uv sync
```

## Inputs

TU Dortmund datasets, downloaded 2026-12-05 from https://www.chrsmrrs.com/graphkerneldatasets/ into the shared cache at cache/datasets/tudataset/:

| File | sha256 |
|---|---|
| MUTAG.zip | c419bdc853c367d2d83da4973c45100954ae15e10f5ae2cddde6ca431f8207f6 |
| PROTEINS.zip | 2da8de15284b88edabca2888ce5444d62f364ed41159260977088c4e53d4d848 |
| IMDB-BINARY.zip | b291ec8b26d85c70faa2ba0a2433e1f407ed2ef5d0fc072d36b9a95e49a1bb27 |

Graph counts after loading: MUTAG 188, PROTEINS 1,113, IMDB-BINARY 1,000 (match Table 1 of the paper).

## Preflight

- Unit tests: 8 of 8 passed (tests/test_core.py): statistics values on toy graphs, GIN shape, seed determinism and permutation invariance, mean pooling removes size, probe on separable data, paired analysis counts, extension runner refuses to start without a seal, open_new refuses to overwrite, endpoint classification.
- Baseline on MUTAG: 68.2 s (GIN arm) and 9.9 s (statistics arm) for 5 seeds each.
- Evaluation run time: not timed. PROTEINS and IMDB-BINARY have 5.3 to 5.9 times as many graphs as MUTAG; the SVM grid cost grows faster than linearly, so the 35 probes are estimated, not measured, at 10 to 45 minutes.
