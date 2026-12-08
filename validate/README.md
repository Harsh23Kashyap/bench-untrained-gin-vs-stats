# validate

Separately written checks with no imports from scripts/.

- validate_extension.py: recomputes endpoints, verdicts and per-seed counts from raw predictions and rejects planted corruptions. It reads the data folder from TU_ROOT.
- compare_rerun.py: compares a rerun folder with run-1 field by field.
