"""Independent validator for results/extension/run-1.

Recomputes the primary endpoint, the mechanism check, every per-seed accuracy and discordant count
from the raw out-of-fold predictions, using PROTOCOL.md definitions only. Does not import package code.

Usage: python3 validate/validate_extension.py [run_dir] [out_json]
"""
import copy
import gzip
import hashlib
import io
import itertools
import json
import math
import os
import re
import sys
import zipfile

PKG = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.environ.get("TU_ROOT", "../../cache/datasets/tudataset")
PLAN = {"PROTEINS": ["stats", "stats_gin", "gin"], "IMDB-BINARY": ["stats", "stats_gin", "gin", "gin_mean"]}
N_GRAPHS = {"PROTEINS": 1113, "IMDB-BINARY": 1000}
SEEDS = ["0", "1", "2", "3", "4"]
TOL = 1e-9


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def pinned_hashes():
    text = open(os.path.join(PKG, "FEASIBILITY.md")).read()
    return dict(re.findall(r"\|\s*([A-Z\-]+\.zip)\s*\|\s*([0-9a-f]{64})\s*\|", text))


def dataset_labels(name):
    with zipfile.ZipFile(os.path.join(DATA, f"{name}.zip")) as z:
        member = next(m for m in z.namelist() if m.endswith(f"{name}_graph_labels.txt"))
        raw = [int(x) for x in io.TextIOWrapper(z.open(member)).read().split()]
    order = sorted(set(raw))
    return [order.index(v) for v in raw]


def mean(xs):
    return sum(xs) / len(xs)


def stdev(xs, ddof):
    m = mean(xs)
    return math.sqrt(sum((x - m) ** 2 for x in xs) / (len(xs) - ddof))


def pooled(rec_a, rec_b):
    """stats_gin minus stats style paired difference, graph as the unit, seeds averaged within graph."""
    y = rec_a["y"]
    n = len(y)
    per_seed, per_graph = [], [0.0] * n
    for s in SEEDS:
        ca = [int(p == t) for p, t in zip(rec_a["seeds"][s]["pred"], y)]
        cb = [int(p == t) for p, t in zip(rec_b["seeds"][s]["pred"], y)]
        a_only = sum(1 for i in range(n) if ca[i] and not cb[i])
        b_only = sum(1 for i in range(n) if cb[i] and not ca[i])
        per_seed.append({"a_only": a_only, "b_only": b_only, "diff_pts": 100.0 * (a_only - b_only) / n})
        for i in range(n):
            per_graph[i] += (ca[i] - cb[i]) / len(SEEDS)
    d = 100.0 * mean(per_graph)
    se = 100.0 * stdev(per_graph, 1) / math.sqrt(n)
    return {"diff_pts": d, "se_pts": se, "ci95": [d - 1.96 * se, d + 1.96 * se], "per_seed": per_seed,
            "discordant_per_seed_mean": mean([p["a_only"] + p["b_only"] for p in per_seed])}


def fold_totals(fold_acc, n):
    """Correct-count totals consistent with the fold accuracies, given 10 folds of size n//10 or n//10 + 1."""
    small, n_large = n // 10, n % 10
    totals = set()
    for large in itertools.combinations(range(10), n_large):
        total = 0
        for f, a in enumerate(fold_acc):
            k = a * (small + 1 if f in large else small)
            if abs(k - round(k)) > 1e-6:
                break
            total += round(k)
        else:
            totals.add(total)
    return totals


def same_shape(rec_a, rec_b):
    n = len(rec_a["y"])
    return (rec_a["y"] == rec_b["y"] and all(s in rec_a["seeds"] and s in rec_b["seeds"] for s in SEEDS)
            and all(len(r["seeds"][s]["pred"]) == n for r in (rec_a, rec_b) for s in SEEDS))


def verdict(r):
    lo, hi = r["ci95"]
    if r["discordant_per_seed_mean"] < 20:
        return "inconclusive"
    if (hi - lo) / 2 > 2.0:
        return "inconclusive"
    if lo > -3.0 and hi < 3.0:
        return "tie"
    if r["diff_pts"] >= 1.5 and lo > 0:
        return "gain"
    if r["diff_pts"] <= -1.5 and hi < 0:
        return "loss"
    return "inconclusive"


def hypothesis(v):
    if v["PROTEINS"] == "gain" and v["IMDB-BINARY"] == "tie":
        return "supported"
    if v["IMDB-BINARY"] == "gain":
        return "contradicted"
    if v["PROTEINS"] == "tie" and v["IMDB-BINARY"] == "tie":
        return "not supported"
    return "inconclusive"


def close(a, b, tol=TOL):
    return abs(a - b) <= tol


def run_checks(arms, endpoint, labels, receipts, progress):
    checks = []

    def check(name, ok, detail=""):
        checks.append({"name": name, "ok": bool(ok), "detail": detail})

    for ds, names in PLAN.items():
        for arm in names:
            r = arms.get((ds, arm))
            key = f"{ds}-{arm}"
            if r is None:
                check(f"{key} present", False, "file missing")
                continue
            check(f"{key} identity", r.get("dataset") == ds and r.get("arm") == arm, f"{r.get('dataset')}/{r.get('arm')}")
            check(f"{key} n_graphs", r.get("n_graphs") == N_GRAPHS[ds] == len(r["y"]), f"{r.get('n_graphs')} / {len(r['y'])}")
            check(f"{key} labels equal dataset file in order", r["y"] == labels[ds], "")
            check(f"{key} seeds", sorted(r["seeds"], key=int) == SEEDS, ",".join(sorted(r["seeds"])))
            for s in SEEDS:
                sd = r["seeds"].get(s)
                if sd is None:
                    continue
                ok = len(sd["pred"]) == N_GRAPHS[ds] and set(sd["pred"]) <= {0, 1} and len(sd["fold_acc"]) == 10
                correct = sum(int(p == t) for p, t in zip(sd["pred"], r["y"]))
                totals = fold_totals(sd["fold_acc"], N_GRAPHS[ds])
                ok = ok and correct in totals
                check(f"{key} seed {s} shape and fold consistency", ok,
                      f"{correct} correct out of fold predictions; fold accuracies allow {sorted(totals)}")
            acc = endpoint["accuracy"].get(ds, {}).get(arm)
            if acc is None:
                check(f"{key} accuracy reported", False, "missing in endpoint.json")
                continue
            per = [100 * mean(r["seeds"][s]["fold_acc"]) for s in SEEDS if s in r["seeds"]]
            ok = len(per) == len(acc["per_seed"]) and all(close(a, b, 1e-6) for a, b in zip(per, acc["per_seed"]))
            ok = ok and close(mean(per), acc["mean"], 1e-6)
            sd_ok = any(close(stdev(per, k), acc["std"], 1e-6) for k in (0, 1)) if len(per) > 1 else False
            check(f"{key} accuracy recomputed", ok and sd_ok, f"mean {mean(per):.4f} vs {acc['mean']:.4f}")
        ys = [arms[(ds, a)]["y"] for a in names if (ds, a) in arms]
        check(f"{ds} same labels across arms", all(y == ys[0] for y in ys), "")

    verdicts = {}
    for ds in PLAN:
        if (ds, "stats_gin") not in arms or (ds, "stats") not in arms:
            check(f"{ds} primary endpoint", False, "arm missing")
            continue
        if not same_shape(arms[(ds, "stats_gin")], arms[(ds, "stats")]):
            check(f"{ds} primary endpoint", False, "arms differ in graphs or seeds")
            continue
        mine = pooled(arms[(ds, "stats_gin")], arms[(ds, "stats")])
        rep = endpoint["primary"][ds]
        ok = close(mine["diff_pts"], rep["diff_pts"], 1e-6) and close(mine["se_pts"], rep["se_pts"], 1e-6)
        ok = ok and all(close(a, b, 1e-6) for a, b in zip(mine["ci95"], rep["ci95"]))
        ok = ok and close(mine["discordant_per_seed_mean"], rep["discordant_per_seed_mean"])
        for m, p in zip(mine["per_seed"], rep["per_seed"]):
            ok = ok and m["a_only"] == p["a_only"] and m["b_only"] == p["b_only"] and close(m["diff_pts"], p["diff_pts"], 1e-6)
            ok = ok and p["n"] == N_GRAPHS[ds]
        check(f"{ds} primary endpoint recomputed", ok,
              f"diff {mine['diff_pts']:.4f} CI [{mine['ci95'][0]:.4f}, {mine['ci95'][1]:.4f}] vs {rep['diff_pts']:.4f}")
        verdicts[ds] = verdict(mine)
        check(f"{ds} verdict", rep["verdict"].split()[0] == verdicts[ds], f"{verdicts[ds]} vs {rep['verdict']}")
        verdicts[ds + "_detail"] = mine

    pair = (arms.get(("IMDB-BINARY", "gin_mean")), arms.get(("IMDB-BINARY", "gin")))
    if None in pair or not same_shape(*pair):
        check("mechanism check recomputed", False, "arm missing or arms differ in graphs or seeds")
    else:
        mech = pooled(arms[("IMDB-BINARY", "gin_mean")], arms[("IMDB-BINARY", "gin")])
        rep = endpoint["mechanism_check"]
        ok = close(mech["diff_pts"], rep["diff_pts"], 1e-6) and all(close(a, b, 1e-6) for a, b in zip(mech["ci95"], rep["ci95"]))
        check("mechanism check recomputed", ok, f"diff {mech['diff_pts']:.4f} CI [{mech['ci95'][0]:.4f}, {mech['ci95'][1]:.4f}]")
        verdicts["mechanism_detail"] = mech
    if "PROTEINS" in verdicts and "IMDB-BINARY" in verdicts:
        h = hypothesis(verdicts)
        check("hypothesis verdict", endpoint.get("hypothesis") == h, f"{h} vs {endpoint.get('hypothesis')}")

    check("7 receipts, all exit 0, output paths match", len(receipts) == 7 and all(
        rc["returncode"] == 0 and rc["cmd"][-1].endswith(f"{k}.json") for k, rc in receipts.items()), f"{len(receipts)} receipts")
    check("progress.jsonl has 7 arms, all exit 0", len(progress) == 7 and all(p["returncode"] == 0 for p in progress), f"{len(progress)} lines")
    return checks, verdicts


def corruption_tests(arms, endpoint, labels, receipts, progress):
    def rejected(a, e):
        checks, _ = run_checks(a, e, labels, receipts, progress)
        return not all(c["ok"] for c in checks)

    tests = []
    a = copy.deepcopy(arms)
    r = a[("PROTEINS", "stats_gin")]
    r["y"] = r["y"][::-1]
    for s in SEEDS:
        r["seeds"][s]["pred"] = r["seeds"][s]["pred"][::-1]
    tests.append({"name": "reorder graphs (reverse y and predictions in PROTEINS stats_gin)", "rejected": rejected(a, endpoint)})

    a = copy.deepcopy(arms)
    r = a[("IMDB-BINARY", "stats")]
    y = r["y"]
    i = next(k for k in range(len(y)) if r["seeds"]["0"]["pred"][k] == y[k] and a[("IMDB-BINARY", "stats_gin")]["seeds"]["0"]["pred"][k] == y[k])
    j = next(k for k in range(len(y)) if r["seeds"]["0"]["pred"][k] != y[k] and a[("IMDB-BINARY", "stats_gin")]["seeds"]["0"]["pred"][k] == y[k])
    p = r["seeds"]["0"]["pred"]
    p[i], p[j] = p[j], p[i]
    tests.append({"name": "swap two graphs' predictions in IMDB-BINARY stats seed 0", "rejected": rejected(a, endpoint)})

    e = copy.deepcopy(endpoint)
    e["primary"]["PROTEINS"]["diff_pts"] += 0.05
    tests.append({"name": "score change: PROTEINS endpoint diff +0.05 points", "rejected": rejected(arms, e)})

    e = copy.deepcopy(endpoint)
    e["accuracy"]["IMDB-BINARY"]["gin"]["per_seed"][2] += 0.1
    tests.append({"name": "score change: IMDB-BINARY gin seed 2 accuracy +0.1", "rejected": rejected(arms, e)})

    a = copy.deepcopy(arms)
    r = a[("PROTEINS", "stats")]
    r["y"] = r["y"][:-1]
    r["n_graphs"] -= 1
    for s in SEEDS:
        r["seeds"][s]["pred"] = r["seeds"][s]["pred"][:-1]
    tests.append({"name": "membership change: drop last graph from PROTEINS stats", "rejected": rejected(a, endpoint)})

    a = copy.deepcopy(arms)
    del a[("IMDB-BINARY", "gin_mean")]["seeds"]["4"]
    tests.append({"name": "membership change: drop seed 4 from IMDB-BINARY gin_mean", "rejected": rejected(a, endpoint)})

    a = copy.deepcopy(arms)
    a[("IMDB-BINARY", "stats_gin")]["y"][10] ^= 1
    tests.append({"name": "label flip: graph 10 in IMDB-BINARY stats_gin", "rejected": rejected(a, endpoint)})

    a = copy.deepcopy(arms)
    a[("PROTEINS", "gin")]["seeds"]["1"]["pred"][5] ^= 1
    tests.append({"name": "prediction flip: graph 5 seed 1 in PROTEINS gin", "rejected": rejected(a, endpoint)})

    e = copy.deepcopy(endpoint)
    e["primary"]["IMDB-BINARY"]["verdict"] = "tie"
    tests.append({"name": "verdict change: IMDB-BINARY to tie", "rejected": rejected(arms, e)})
    return tests


def main(run_dir, out_path):
    inputs = {}
    arms = {}
    for ds, names in PLAN.items():
        for arm in names:
            p = os.path.join(run_dir, f"{ds}-{arm}.json")
            inputs[os.path.relpath(p, PKG)] = sha256(p)
            arms[(ds, arm)] = json.load(open(p))
    ep = os.path.join(run_dir, "endpoint.json")
    inputs[os.path.relpath(ep, PKG)] = sha256(ep)
    endpoint = json.load(open(ep))
    receipts = {}
    for f in sorted(os.listdir(os.path.join(run_dir, "receipts"))):
        with gzip.open(os.path.join(run_dir, "receipts", f)) as g:
            receipts[f[:-len(".json.gz")]] = json.load(g)
    progress = [json.loads(line) for line in open(os.path.join(run_dir, "progress.jsonl")) if line.strip()]

    pins = pinned_hashes()
    data_checks = []
    for ds in PLAN:
        z = os.path.join(DATA, f"{ds}.zip")
        got = sha256(z)
        inputs[z] = got
        data_checks.append({"name": f"{ds}.zip sha256 matches FEASIBILITY.md pin", "ok": pins.get(f"{ds}.zip") == got, "detail": got})
    labels = {ds: dataset_labels(ds) for ds in PLAN}

    checks, v = run_checks(arms, endpoint, labels, receipts, progress)
    checks = data_checks + checks
    tests = corruption_tests(arms, endpoint, labels, receipts, progress)
    passed = all(c["ok"] for c in checks) and all(t["rejected"] for t in tests)
    rec = {
        "validator": "validate/validate_extension.py",
        "label": "separately implemented local validation",
        "inputs": inputs,
        "passed": passed,
        "checks": checks,
        "corruption_tests": tests,
        "recomputed": {
            "primary_endpoint": {ds: {"diff_pts": v[ds + "_detail"]["diff_pts"], "ci95": v[ds + "_detail"]["ci95"],
                                      "discordant_per_seed_mean": v[ds + "_detail"]["discordant_per_seed_mean"], "verdict": v[ds]}
                                 for ds in PLAN},
            "mechanism_check": {"diff_pts": v["mechanism_detail"]["diff_pts"], "ci95": v["mechanism_detail"]["ci95"]},
            "hypothesis": hypothesis(v),
        },
        "notes": [
            "Verdict order (discordant floor, precision floor, tie, gain, loss) is read from PROTOCOL.md; PROTOCOL.md does not state the order between tie and gain, which does not matter here because both datasets fail the precision floor.",
            "Fold membership is not stored in the raw outputs, so each seed's exact correct count is checked against every assignment of the 10 fold sizes (n//10 or n//10 + 1) that makes each fold accuracy an integer count.",
        ],
    }
    if os.path.exists(out_path):
        sys.exit(f"refusing to overwrite {out_path}")
    with open(out_path, "x") as f:
        json.dump(rec, f, indent=1)
    print(json.dumps({"passed": passed, "failed_checks": [c["name"] for c in checks if not c["ok"]],
                      "corruptions_rejected": sum(t["rejected"] for t in tests), "of": len(tests)}))


if __name__ == "__main__":
    run = sys.argv[1] if len(sys.argv) > 1 else os.path.join(PKG, "results", "extension", "run-1")
    out = sys.argv[2] if len(sys.argv) > 2 else os.path.join(PKG, "results", "extension-validation.json")
    main(run, out)
