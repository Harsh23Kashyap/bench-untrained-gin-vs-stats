# Environment

Fresh machine setup (macOS or Linux, Python 3.14, uv):

```
cd environment
uv sync --frozen
.venv/bin/python -m pytest -q ../tests
```

Data: download MUTAG.zip, PROTEINS.zip and IMDB-BINARY.zip from https://www.chrsmrrs.com/graphkerneldatasets/, unzip them into one folder, check the sha256 values in FEASIBILITY.md, and set TU_ROOT to that folder (the default path is this laptop's shared cache).

The runners call environment/.venv/bin/python directly. No GPU, network access or credentials are needed once the data is present.
