"""Pre-seal baseline on the development slice (MUTAG only): untrained GIN and handcrafted statistics, seeds 0 to 4."""
import json
import os
import sys
import time

PKG = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, "../../toolkit")
from prt import integrity  # noqa: E402

PY = os.path.join(PKG, "environment", ".venv", "bin", "python")
OUT = os.path.join(PKG, "results", "baseline")
SEEDS = ["0", "1", "2", "3", "4"]


def main():
    if os.path.exists(OUT):
        sys.exit(f"refusing to overwrite {OUT}")
    os.makedirs(os.path.join(OUT, "receipts"))
    for arm in ("gin", "stats"):
        out = os.path.join(OUT, f"MUTAG-{arm}.json")
        cmd = [PY, os.path.join(PKG, "scripts", "worker.py"), "MUTAG", arm, "--seeds", *SEEDS, "--out", out]
        rec = integrity.run_with_receipt(cmd, os.path.join(OUT, "receipts", f"MUTAG-{arm}.json.gz"), cwd=PKG, timeout=900)
        integrity.append_progress(os.path.join(OUT, "progress.jsonl"),
                                  {"time": time.strftime("%Y-%m-%dT%H:%M:%S"), "dataset": "MUTAG", "arm": arm,
                                   "returncode": rec["returncode"], "seconds": rec["seconds"]})
        if rec["returncode"] != 0:
            sys.exit(rec["stderr"][-2000:])


if __name__ == "__main__":
    main()
