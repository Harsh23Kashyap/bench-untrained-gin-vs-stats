import json
import os
import subprocess
import sys

import numpy as np
import pytest
import scipy.sparse as sp

PKG = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(PKG, "src"))
sys.path.insert(0, os.path.join(PKG, "scripts"))
import tugraph  # noqa: E402
import analyze  # noqa: E402


def toy():
    # graph 0: triangle, graph 1: path of 3 nodes
    edges = [(0, 1), (1, 2), (2, 0), (3, 4), (4, 5)]
    r, c = zip(*edges)
    adj = sp.coo_matrix((np.ones(5), (r, c)), shape=(6, 6)).tocsr()
    adj = ((adj + adj.T) > 0).astype(float).tocsr()
    return {"adj": adj, "x": np.ones((6, 1)), "graph_of_node": np.array([0, 0, 0, 1, 1, 1]),
            "y": np.array([0, 1]), "n_graphs": 2}


def test_stats_values():
    s = tugraph.handcrafted_stats(toy())
    assert s.shape == (2, 7)
    assert s[0, 0] == 3 and s[1, 0] == 3
    assert s[0, 1] == pytest.approx(2.0)
    assert s[1, 1] == pytest.approx(4 / 3)
    assert s[:, 2:].sum(axis=1) == pytest.approx([1.0, 1.0])


def test_gin_shape_determinism_and_permutation_invariance():
    g = toy()
    a = tugraph.gin_embed(g, 3)
    assert a.shape == (2, 96)
    assert np.array_equal(a, tugraph.gin_embed(g, 3))
    assert not np.array_equal(a, tugraph.gin_embed(g, 4))
    perm = np.array([2, 0, 1, 5, 3, 4])
    gp = dict(g, adj=g["adj"][perm][:, perm], graph_of_node=g["graph_of_node"][perm], x=g["x"][perm])
    assert np.allclose(tugraph.gin_embed(gp, 3), a)


def test_mean_pool_removes_size():
    # two disjoint triangles in one graph versus one triangle: mean pooling equal, sum pooling doubles
    edges = [(0, 1), (1, 2), (2, 0), (3, 4), (4, 5), (5, 3), (6, 7), (7, 8), (8, 6)]
    r, c = zip(*edges)
    adj = sp.coo_matrix((np.ones(9), (r, c)), shape=(9, 9)).tocsr()
    adj = ((adj + adj.T) > 0).astype(float).tocsr()
    g = {"adj": adj, "x": np.ones((9, 1)), "graph_of_node": np.array([0] * 6 + [1] * 3), "y": np.array([0, 1]), "n_graphs": 2}
    m = tugraph.gin_embed(g, 0, "mean")
    s = tugraph.gin_embed(g, 0, "sum")
    assert np.allclose(m[0], m[1])
    assert np.allclose(s[0], 2 * s[1])


def test_probe_separable():
    rng = np.random.default_rng(0)
    y = np.repeat([0, 1], 50)
    x = rng.normal(size=(100, 3)) + 3 * y[:, None]
    pred, acc, _ = tugraph.probe(x, y, 0)
    assert (pred >= 0).all() and len(acc) == 10 and np.mean(acc) > 0.95


def test_paired_analysis():
    y = np.array([0, 1] * 50)
    a = y.copy()
    b = y.copy()
    b[:10] = 1 - b[:10]
    r = analyze.paired(y, a, b)
    assert r["diff_pts"] == pytest.approx(10.0)
    assert r["a_only"] == 10 and r["b_only"] == 0


def test_runner_refuses_without_seal(tmp_path):
    out = subprocess.run([sys.executable, os.path.join(PKG, "scripts", "run_extension.py"), "--package", str(tmp_path)],
                         capture_output=True, text=True)
    assert out.returncode != 0
    assert "seal" in (out.stdout + out.stderr).lower()


def test_runner_refuses_overwrite(tmp_path):
    sys.path.insert(0, "../../toolkit")
    from prt import integrity
    p = tmp_path / "x.json"
    with integrity.open_new(str(p)) as f:
        f.write("{}")
    with pytest.raises(FileExistsError):
        integrity.open_new(str(p))


def test_endpoint_classify():
    import endpoint
    assert endpoint.classify({"diff_pts": 2.5, "ci95": [0.8, 4.2]}) == "gain"
    assert endpoint.classify({"diff_pts": 0.2, "ci95": [-1.5, 1.9]}) == "tie"
    assert endpoint.classify({"diff_pts": 0.2, "ci95": [-2.9, 3.3]}).startswith("inconclusive")
    assert endpoint.classify({"diff_pts": 1.0, "ci95": [0.1, 1.9]}) == "tie"
    assert endpoint.classify({"diff_pts": 2.5, "ci95": [0.8, 4.2], "discordant_per_seed_mean": 5}).startswith("inconclusive")
