"""Write public/data.json from validated results only. Fails if a validation did not pass or its input hash changed."""
import hashlib
import json
import os

PKG = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
OUT = os.path.join(os.path.dirname(__file__), "..", "public", "data.json")
RUN = os.path.join(PKG, "results", "extension", "run-1")
TU_ROOT = os.environ.get("TU_ROOT", os.path.join(PKG, "..", "..", "cache", "datasets", "tudataset"))
ARMS = {"PROTEINS": ["stats", "stats_gin", "gin"], "IMDB-BINARY": ["stats", "stats_gin", "gin", "gin_mean"]}
SEEDS = ["0", "1", "2", "3", "4"]
PER_SIDE = 8


def sha256(path):
    return hashlib.sha256(open(path, "rb").read()).hexdigest()


def resolve(rel):
    return rel if os.path.isabs(rel) else os.path.join(PKG, rel)


def graph_stats(name):
    """Node count, mean degree and 5-bin equal-width degree histogram, read from the TU text files (undirected, no self loops)."""
    base = os.path.join(TU_ROOT, name, name)
    gid = [int(line) - 1 for line in open(base + "_graph_indicator.txt")]
    nbrs = [set() for _ in gid]
    for line in open(base + "_A.txt"):
        a, b = (int(t) - 1 for t in line.split(","))
        if a != b:
            nbrs[a].add(b)
            nbrs[b].add(a)
    deg = [len(s) for s in nbrs]
    top = max(deg) + 1e-9
    n_graphs = max(gid) + 1
    per = [[] for _ in range(n_graphs)]
    for node, g in enumerate(gid):
        per[g].append(deg[node])
    out = []
    for d in per:
        hist = [0] * 5
        for v in d:
            hist[min(int(v / (top / 5)), 4)] += 1
        out.append({"nodes": len(d), "mean_degree": round(sum(d) / len(d), 4), "hist": [round(h / len(d), 4) for h in hist]})
    return out


def masks(name):
    arms = {}
    y = None
    for arm in ARMS[name]:
        rec = json.load(open(os.path.join(RUN, f"{name}-{arm}.json")))
        y = rec["y"]
        arms[arm] = [[int(rec["seeds"][s]["pred"][i] == y[i]) for s in SEEDS] for i in range(len(y))]
    return y, arms


def select_cases(name):
    y, arms = masks(name)
    stats = graph_stats(name)
    helped = [i for i in range(len(y)) if sum(arms["stats_gin"][i]) >= 4 and sum(arms["stats"][i]) <= 1]
    hurt = [i for i in range(len(y)) if sum(arms["stats"][i]) >= 4 and sum(arms["stats_gin"][i]) <= 1]
    cases = []
    for group, ids in (("gin helped", helped[:PER_SIDE]), ("gin hurt", hurt[:PER_SIDE])):
        for i in ids:
            cases.append({"graph": i, "label": int(y[i]), "group": group, **stats[i], "correct": {a: arms[a][i] for a in ARMS[name]}})
    return {"n_graphs": len(y), "arms": ARMS[name], "helped_total": len(helped), "hurt_total": len(hurt), "cases": cases}


def main():
    validations = [f for f in os.listdir(os.path.join(PKG, "results")) if f.endswith("-validation.json")]
    assert validations, "no validation results"
    for name in validations:
        rec = json.load(open(os.path.join(PKG, "results", name)))
        assert rec["passed"] is True, f"{name} did not pass"
        for rel, digest in rec["inputs"].items():
            if not os.path.isabs(rel):
                assert sha256(resolve(rel)) == digest, f"{rel} changed after {name}"
            elif os.path.exists(rel):
                assert sha256(rel) == digest, f"{os.path.basename(rel)} changed after {name}"
    claims = json.load(open(os.path.join(PKG, "claims.json")))["claims"]
    endpoint = json.load(open(os.path.join(RUN, "endpoint.json")))
    data = {"schema": 1, "package_version": "1.0.0", "claims": [{k: c[k] for k in ("id", "text", "display_values")} for c in claims]}
    data["primary"] = {d: {"diff_pts": endpoint["primary"][d]["diff_pts"], "ci95": endpoint["primary"][d]["ci95"],
                           "per_seed_diff": [s["diff_pts"] for s in endpoint["primary"][d]["per_seed"]]} for d in ARMS}
    data["datasets"] = {d: select_cases(d) for d in ARMS}
    body = json.dumps(data, sort_keys=True)
    data["data_sha256"] = hashlib.sha256(body.encode()).hexdigest()
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w") as f:
        json.dump(data, f, indent=1)
    print("wrote", os.path.relpath(OUT, PKG))


if __name__ == "__main__":
    main()
