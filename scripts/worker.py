"""One dataset, one arm, a list of seeds: writes a JSON of out-of-fold predictions. Refuses to overwrite."""
import argparse
import json
import os
import sys
import time

PKG = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(PKG, "src"))
sys.path.insert(0, "../../toolkit")
import tugraph  # noqa: E402
from prt import integrity  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("dataset")
    ap.add_argument("arm", choices=tugraph.ARMS)
    ap.add_argument("--seeds", type=int, nargs="+", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    g = tugraph.load(a.dataset)
    record = {"dataset": a.dataset, "arm": a.arm, "n_graphs": int(g["n_graphs"]), "y": g["y"].tolist(), "seeds": {}}
    for seed in a.seeds:
        t0 = time.time()
        feats = tugraph.arm_features(g, a.arm, seed)
        pred, fold_acc, n_warn = tugraph.probe(feats, g["y"], seed)
        record["seeds"][str(seed)] = {"pred": pred.tolist(), "fold_acc": fold_acc, "convergence_warnings": n_warn,
                                      "seconds": round(time.time() - t0, 2), "dim": int(feats.shape[1])}
        print(json.dumps({"seed": seed, "acc": sum(fold_acc) / len(fold_acc), "seconds": record["seeds"][str(seed)]["seconds"]}), flush=True)
    with integrity.open_new(a.out) as f:
        json.dump(record, f)


if __name__ == "__main__":
    main()
