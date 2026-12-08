"""Sealed evaluation run, seeds 0 to 4: PROTEINS arms stats, stats_gin and gin; IMDB-BINARY adds gin_mean for the mechanism check.

Checks the seal first and refuses to write into an existing run directory.
"""
import argparse
import json
import os
import sys
import time

PKG_DEFAULT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, "../../toolkit")
from prt import integrity  # noqa: E402

PLAN = {"PROTEINS": ("stats", "stats_gin", "gin"), "IMDB-BINARY": ("stats", "stats_gin", "gin", "gin_mean")}
SEEDS = ["0", "1", "2", "3", "4"]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--package", default=PKG_DEFAULT)
    ap.add_argument("--run", default="run-1")
    a = ap.parse_args()
    seal_path = os.path.join(a.package, "results", "freeze.json")
    if not os.path.exists(seal_path):
        sys.exit("no seal at results/freeze.json: refusing to run")
    problems = integrity.check_seal(a.package)
    if problems:
        sys.exit("seal check failed: " + "; ".join(problems))
    out = os.path.join(a.package, "results", "extension", a.run)
    if os.path.exists(out):
        sys.exit(f"refusing to overwrite {out}")
    os.makedirs(os.path.join(out, "receipts"))
    py = os.path.join(a.package, "environment", ".venv", "bin", "python")
    for ds, arms in PLAN.items():
        for arm in arms:
            target = os.path.join(out, f"{ds}-{arm}.json")
            cmd = [py, os.path.join(a.package, "scripts", "worker.py"), ds, arm, "--seeds", *SEEDS, "--out", target]
            rec = integrity.run_with_receipt(cmd, os.path.join(out, "receipts", f"{ds}-{arm}.json.gz"), cwd=a.package, timeout=1800)
            integrity.append_progress(os.path.join(out, "progress.jsonl"),
                                      {"time": time.strftime("%Y-%m-%dT%H:%M:%S"), "dataset": ds, "arm": arm,
                                       "returncode": rec["returncode"], "seconds": rec["seconds"]})
            if rec["returncode"] != 0:
                sys.exit(f"{ds} {arm} failed: " + rec["stderr"][-2000:])


if __name__ == "__main__":
    main()
