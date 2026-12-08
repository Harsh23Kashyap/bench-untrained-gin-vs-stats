"""Compare every field in dist/data.json back to claims.json, results/ and the dataset. Exit 1 on any difference.

Graph statistics are recomputed with the study's own loader (src/tugraph.py, numpy) in the locked environment, a different
code path from the pure-Python projection.
"""
import hashlib
import json
import os
import subprocess
import sys

PKG = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
DIST = os.path.join(os.path.dirname(__file__), "..", "dist", "data.json")
RUN = os.path.join(PKG, "results", "extension", "run-1")
VENV_PY = os.path.join(PKG, "environment", ".venv", "bin", "python")

STATS_SNIPPET = """
import json, sys
sys.path.insert(0, 'src')
import tugraph
req = json.loads(sys.stdin.read())
out = {}
for name, ids in req.items():
    s = tugraph.handcrafted_stats(tugraph.load(name))
    out[name] = {str(i): [float(v) for v in s[i]] for i in ids}
print(json.dumps(out))
"""


def main():
    data = json.load(open(DIST))
    problems = []
    claims = {c["id"]: c for c in json.load(open(os.path.join(PKG, "claims.json")))["claims"]}
    for c in data["claims"]:
        src = claims.get(c["id"])
        if not src:
            problems.append(f"claim {c['id']} not in claims.json")
        elif src["text"] != c["text"] or src["display_values"] != c["display_values"]:
            problems.append(f"claim {c['id']} differs from claims.json")
    body = json.dumps({k: v for k, v in data.items() if k != "data_sha256"}, sort_keys=True)
    if hashlib.sha256(body.encode()).hexdigest() != data["data_sha256"]:
        problems.append("data_sha256 does not match the body")
    endpoint = json.load(open(os.path.join(RUN, "endpoint.json")))
    for d, p in data["primary"].items():
        e = endpoint["primary"][d]
        if p["diff_pts"] != e["diff_pts"] or p["ci95"] != e["ci95"] or p["per_seed_diff"] != [s["diff_pts"] for s in e["per_seed"]]:
            problems.append(f"primary {d} differs from endpoint.json")
    req = {}
    for d, block in data["datasets"].items():
        arms = {a: json.load(open(os.path.join(RUN, f"{d}-{a}.json"))) for a in block["arms"]}
        for case in block["cases"]:
            i = case["graph"]
            for a, rec in arms.items():
                want = [int(rec["seeds"][s]["pred"][i] == rec["y"][i]) for s in sorted(rec["seeds"], key=int)]
                if case["correct"][a] != want:
                    problems.append(f"{d} graph {i} arm {a} correctness differs")
            if case["label"] != rec["y"][i]:
                problems.append(f"{d} graph {i} label differs")
        req[d] = [c["graph"] for c in block["cases"]]
    if os.path.exists(VENV_PY):
        proc = subprocess.run([VENV_PY, "-B", "-c", STATS_SNIPPET], input=json.dumps(req), capture_output=True, text=True, cwd=PKG)
        if proc.returncode != 0:
            problems.append("statistics recompute failed: " + proc.stderr[-300:])
        else:
            ref = json.loads(proc.stdout)
            for d, block in data["datasets"].items():
                for case in block["cases"]:
                    r = ref[d][str(case["graph"])]
                    mine = [case["nodes"], case["mean_degree"], *case["hist"]]
                    if any(abs(a - b) > 1e-3 for a, b in zip(mine, r)):
                        problems.append(f"{d} graph {case['graph']} statistics differ: {mine} vs {r}")
    else:
        print("NOTE locked environment missing: graph statistics not recomputed")
    for p in problems:
        print("FAIL", p)
    print("projection check", "FAIL" if problems else "PASS")
    sys.exit(1 if problems else 0)


if __name__ == "__main__":
    main()
