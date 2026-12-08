"""Discriminating-power check on the development slice (MUTAG): projects the paired CI half-width to the evaluation cohort sizes."""
import json
import math
import os
import sys

PKG = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(PKG, "scripts"))
sys.path.insert(0, "../../toolkit")
import analyze  # noqa: E402
from prt import integrity  # noqa: E402

g = analyze.load(os.path.join(PKG, "results/baseline/MUTAG-gin.json"))
s = analyze.load(os.path.join(PKG, "results/baseline/MUTAG-stats.json"))
r = analyze.seed_pooled(g, s)
n = r["per_seed"][0]["n"]
per_seed_se = sum(p["se_pts"] for p in r["per_seed"]) / len(r["per_seed"])
pool_ratio = r["se_pts"] / per_seed_se
disc_rate = r["discordant_per_seed_mean"] / n
out = {"dev_n": n, "dev_diff_pts": r["diff_pts"], "dev_ci95": r["ci95"], "dev_discordant_rate": disc_rate,
       "seed_pool_ratio": pool_ratio, "projections": []}
for rate in (disc_rate, 0.15):
    for size in (1000, 1113):
        hw = 1.96 * pool_ratio * 100 * math.sqrt(rate / size)
        out["projections"].append({"discordant_rate": rate, "n": size, "ci95_halfwidth_pts": hw,
                                    "mde80_pts": hw / 1.96 * 2.80})
    out.setdefault("n_needed_for_halfwidth_2pts", {})[f"{rate:.3f}"] = math.ceil((1.96 * pool_ratio * math.sqrt(rate) / 0.02) ** 2)
with integrity.open_new(os.path.join(PKG, "results/power_check.json"), "x") as f:
    json.dump(out, f, indent=1)
print(json.dumps(out, indent=1))
