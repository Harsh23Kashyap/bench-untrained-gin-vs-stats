# scripts

- worker.py: one dataset, one arm, a list of seeds; writes out-of-fold predictions and refuses to overwrite.
- run_baseline.py: MUTAG development slice against Table 2.
- run_extension.py: all 7 arms of the sealed run.
- endpoint.py, analyze.py: paired differences, CIs and verdicts.
- power_check.py: projected CI half-width used before the seal.
