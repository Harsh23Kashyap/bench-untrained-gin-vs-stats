"""Primary endpoint and mechanism check from a sealed run directory. Writes endpoint.json once."""
import json
import os
import sys

PKG = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(PKG, "scripts"))
sys.path.insert(0, "../../toolkit")
import analyze  # noqa: E402
from prt import integrity  # noqa: E402

GAIN_POINT = 1.5
EQUIV_MARGIN = 3.0
PRECISION_FLOOR = 2.0
DISCORDANT_FLOOR = 20


def classify(res):
    lo, hi = res["ci95"]
    if hi - res["diff_pts"] > PRECISION_FLOOR:
        return "inconclusive (CI half-width above precision floor)"
    enough = res.get("discordant_per_seed_mean", DISCORDANT_FLOOR) >= DISCORDANT_FLOOR
    if lo > 0 and res["diff_pts"] >= GAIN_POINT:
        return "gain" if enough else "inconclusive (below discordant-pair floor)"
    if lo > -EQUIV_MARGIN and hi < EQUIV_MARGIN:
        return "tie"
    if hi < 0:
        return "loss" if enough else "inconclusive (below discordant-pair floor)"
    return "inconclusive"


def main(run_dir):
    load = lambda ds, arm: analyze.load(os.path.join(run_dir, f"{ds}-{arm}.json"))
    out = {"primary": {}, "accuracy": {}}
    for ds in ("PROTEINS", "IMDB-BINARY"):
        res = analyze.seed_pooled(load(ds, "stats_gin"), load(ds, "stats"))
        res["verdict"] = classify(res)
        out["primary"][ds] = res
        out["accuracy"][ds] = {arm: analyze.accuracy(load(ds, arm)) for arm in ("stats", "stats_gin", "gin")}
    mech = analyze.seed_pooled(load("IMDB-BINARY", "gin_mean"), load("IMDB-BINARY", "gin"))
    mech["supports_size_signal"] = mech["ci95"][1] < 0
    out["mechanism_check"] = mech
    out["accuracy"]["IMDB-BINARY"].update({arm: analyze.accuracy(load("IMDB-BINARY", arm)) for arm in ("gin_mean",)})
    p, i = out["primary"]["PROTEINS"]["verdict"], out["primary"]["IMDB-BINARY"]["verdict"]
    out["hypothesis"] = ("supported" if (p, i) == ("gain", "tie") else
                         "contradicted" if i == "gain" else
                         "not supported" if (p, i) == ("tie", "tie") else "inconclusive")
    with integrity.open_new(os.path.join(run_dir, "endpoint.json")) as f:
        json.dump(out, f, indent=1)
    print(json.dumps({k: out[k] for k in ("hypothesis",)}), out["primary"]["PROTEINS"]["verdict"], out["primary"]["IMDB-BINARY"]["verdict"])


if __name__ == "__main__":
    main(sys.argv[1])
