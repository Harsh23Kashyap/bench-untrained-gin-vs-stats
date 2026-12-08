"""Compare a clean rerun directory with results/extension/run-1 by the PROTOCOL.md rerun rule.

Rule: every out-of-fold prediction must match exactly. Timings are excluded. Arms absent from the
rerun directory are listed as not rerun, never as matched.

Usage: python3 validate/compare_rerun.py <rerun_dir> <out_json>
"""
import json
import os
import sys

PKG = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ORIG = os.path.join(PKG, "results", "extension", "run-1")
ARMS = [("PROTEINS", "stats"), ("PROTEINS", "stats_gin"), ("PROTEINS", "gin"), ("IMDB-BINARY", "stats"),
        ("IMDB-BINARY", "stats_gin"), ("IMDB-BINARY", "gin"), ("IMDB-BINARY", "gin_mean")]
FIELDS = ["dataset", "arm", "n_graphs", "y"]
SEED_FIELDS = ["pred", "fold_acc", "convergence_warnings", "dim"]


def main(rerun_dir, out_path):
    compared, differences, not_rerun = [], [], []
    for ds, arm in ARMS:
        name = f"{ds}-{arm}.json"
        new_path = os.path.join(rerun_dir, name)
        if not os.path.exists(new_path):
            not_rerun.append(name)
            continue
        old, new = json.load(open(os.path.join(ORIG, name))), json.load(open(new_path))
        for f in FIELDS:
            compared.append(f"{name}:{f}")
            if old[f] != new[f]:
                differences.append(f"{name}:{f}")
        if sorted(old["seeds"]) != sorted(new["seeds"]):
            differences.append(f"{name}:seeds")
        for s in sorted(old["seeds"], key=int):
            for f in SEED_FIELDS:
                compared.append(f"{name}:seeds.{s}.{f}")
                if old["seeds"][s][f] != new["seeds"].get(s, {}).get(f):
                    differences.append(f"{name}:seeds.{s}.{f}")
    rec = {
        "label": "clean rerun",
        "environment": "same locked environment (environment/.venv from environment/uv.lock, no rebuild); python -B, "
                       "PYTHONDONTWRITEBYTECODE=1, PYTHONNOUSERSITE=1, UV_NO_CACHE=1, fresh empty XDG_CACHE_HOME",
        "commands": ["cd ../../toolkit && python3 -m prt heavy -- "
                     "./results/rerun-1/rerun.sh",
                     "python3 validate/compare_rerun.py results/rerun-1 results/rerun.json"],
        "rerun_dir": os.path.relpath(rerun_dir, PKG),
        "compared": compared,
        "excluded_fields": ["seeds.*.seconds", "receipts", "progress timings"],
        "tolerances": {"out-of-fold predictions and all other compared fields": "exact (PROTOCOL.md Rerun tolerance)"},
        "matched": not differences,
        "differences": differences,
        "scope": {"arms_rerun": len(ARMS) - len(not_rerun), "arms_total": len(ARMS), "not_rerun": not_rerun},
    }
    with open(out_path, "x") as f:
        json.dump(rec, f, indent=1)
    print(json.dumps({"matched": rec["matched"], "differences": len(differences), "fields": len(compared), "not_rerun": not_rerun}))


if __name__ == "__main__":
    main(os.path.abspath(sys.argv[1]), sys.argv[2])
