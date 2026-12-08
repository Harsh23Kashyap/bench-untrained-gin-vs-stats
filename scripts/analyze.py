"""Accuracy summaries and paired graph-level comparisons from worker outputs."""
import json
import math
import os
import sys

import numpy as np


def accuracy(rec):
    per_seed = [100.0 * float(np.mean(s["fold_acc"])) for s in rec["seeds"].values()]
    return {"mean": float(np.mean(per_seed)), "std": float(np.std(per_seed)), "per_seed": per_seed}


def paired(y, pred_a, pred_b):
    """Accuracy difference a minus b in points, discordant counts, and a normal-approximation SE from discordant pairs."""
    y, pred_a, pred_b = map(np.asarray, (y, pred_a, pred_b))
    ca, cb = pred_a == y, pred_b == y
    n = len(y)
    a_only = int(np.sum(ca & ~cb))
    b_only = int(np.sum(~ca & cb))
    diff = (a_only - b_only) / n
    se = math.sqrt(max(a_only + b_only - (a_only - b_only) ** 2 / n, 0.0)) / n
    return {"n": n, "a_only": a_only, "b_only": b_only, "diff_pts": 100 * diff, "se_pts": 100 * se}


def seed_pooled(rec_a, rec_b):
    """Per-seed paired differences; the seed-mean difference with a CI from per-graph mean correctness differences."""
    y = np.asarray(rec_a["y"])
    seeds = sorted(set(rec_a["seeds"]) & set(rec_b["seeds"]), key=int)
    per = [paired(y, rec_a["seeds"][s]["pred"], rec_b["seeds"][s]["pred"]) for s in seeds]
    d = np.mean([(np.asarray(rec_a["seeds"][s]["pred"]) == y).astype(float)
                 - (np.asarray(rec_b["seeds"][s]["pred"]) == y).astype(float) for s in seeds], axis=0)
    mean = 100 * float(d.mean())
    se = 100 * float(d.std(ddof=1) / math.sqrt(len(d)))
    return {"seeds": seeds, "per_seed": per, "diff_pts": mean, "se_pts": se,
            "ci95": [mean - 1.96 * se, mean + 1.96 * se],
            "discordant_per_seed_mean": float(np.mean([p["a_only"] + p["b_only"] for p in per]))}


def load(path):
    with open(path) as f:
        return json.load(f)


if __name__ == "__main__":
    for p in sys.argv[1:]:
        r = load(p)
        print(os.path.basename(p), json.dumps(accuracy(r)))
