"""Check an exported case file against the built data and the saved run files. Run from the package folder.

Usage: python3 website/tools/check_export.py <exported.json>
"""
import json
import os
import sys

PKG = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
RUN = os.path.join(PKG, "results", "extension", "run-1")


def check(path):
    problems = []
    exp = json.load(open(path))
    data_path = os.path.join(PKG, "website", "dist", "data.json")
    if not os.path.exists(data_path):
        data_path = os.path.join(PKG, "website", "public", "data.json")
    data = json.load(open(data_path))
    if exp.get("schema") != 1:
        problems.append("schema is not 1")
    if exp.get("data_sha256") != data["data_sha256"]:
        problems.append("data_sha256 does not match the built data")
    if exp.get("package_version") != data["package_version"]:
        problems.append("package_version differs")
    claim_ids = {c["id"] for c in json.load(open(os.path.join(PKG, "claims.json")))["claims"]}
    if not exp.get("claim_ids") or not set(exp["claim_ids"]) <= claim_ids:
        problems.append("claim_ids missing or not in claims.json")
    ds = exp.get("dataset")
    if ds not in data["datasets"]:
        return problems + [f"unknown dataset {ds}"]
    for key in ("case", "compared_with"):
        case = exp.get(key)
        if case is None:
            if key == "case":
                problems.append("no case")
            continue
        i = case["graph"]
        for arm, got in case["correct"].items():
            rec = json.load(open(os.path.join(RUN, f"{ds}-{arm}.json")))
            want = [int(rec["seeds"][s]["pred"][i] == rec["y"][i]) for s in sorted(rec["seeds"], key=int)]
            if got != want:
                problems.append(f"{key}: graph {i} arm {arm} correctness {got} differs from the run file {want}")
            if case["label"] != rec["y"][i]:
                problems.append(f"{key}: graph {i} label differs")
        built = next((c for c in data["datasets"][ds]["cases"] if c["graph"] == i), None)
        if built != case:
            problems.append(f"{key}: graph {i} differs from the built data")
    return problems


if __name__ == "__main__":
    problems = check(sys.argv[1])
    for p in problems:
        print("FAIL", p)
    print("export check", "FAIL" if problems else "PASS")
    sys.exit(1 if problems else 0)
