"""Untrained GIN and handcrafted-statistics baselines under the 10-fold linear SVM embedding probe.

Separately implemented from the protocol text of arXiv 2509.01541v1 (no author code was released).
"""
import os
import warnings

import numpy as np
import scipy.sparse as sp
from sklearn.exceptions import ConvergenceWarning
from sklearn.model_selection import GridSearchCV, StratifiedKFold
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.svm import LinearSVC

DATA_ROOT = os.environ.get(
    "TU_ROOT", "../../cache/datasets/tudataset")
C_GRID = [10.0 ** k for k in range(-3, 4)]
HIDDEN = 32
LAYERS = 3
BN_EVAL_SCALE = 1.0 / np.sqrt(1.0 + 1e-5)


def load(name, root=DATA_ROOT):
    base = os.path.join(root, name, name)
    edges = np.loadtxt(base + "_A.txt", delimiter=",", dtype=np.int64) - 1
    graph_of_node = np.loadtxt(base + "_graph_indicator.txt", dtype=np.int64) - 1
    y_raw = np.loadtxt(base + "_graph_labels.txt", dtype=np.int64)
    n = graph_of_node.shape[0]
    adj = sp.coo_matrix((np.ones(len(edges)), (edges[:, 0], edges[:, 1])), shape=(n, n)).tocsr()
    adj = ((adj + adj.T) > 0).astype(np.float64)
    adj.setdiag(0)
    adj.eliminate_zeros()
    if os.path.exists(base + "_node_labels.txt"):
        lab = np.loadtxt(base + "_node_labels.txt", dtype=np.int64)
        lab = lab - lab.min()
        x = np.eye(lab.max() + 1)[lab]
    else:
        # IMDB-BINARY has no node features; the paper does not say what it fed the GIN, a constant is our choice.
        x = np.ones((n, 1))
    _, y = np.unique(y_raw, return_inverse=True)
    return {"adj": adj.tocsr(), "x": x, "graph_of_node": graph_of_node, "y": y, "n_graphs": len(y)}


def _pool_matrix(g):
    n = len(g["graph_of_node"])
    return sp.csr_matrix((np.ones(n), (g["graph_of_node"], np.arange(n))), shape=(g["n_graphs"], n))


def _linear(rng, fan_in, fan_out):
    bound = 1.0 / np.sqrt(fan_in)
    return rng.uniform(-bound, bound, (fan_in, fan_out)), rng.uniform(-bound, bound, fan_out)


def gin_embed(g, seed, pooling="sum"):
    """Frozen randomly initialized 3-layer GIN (eps 0, 2-layer MLP, ReLU, eval-mode BatchNorm), per-layer pooled outputs concatenated."""
    rng = np.random.default_rng(seed)
    agg = g["adj"] + sp.identity(g["adj"].shape[0], format="csr")
    pool = _pool_matrix(g)
    if pooling == "mean":
        counts = np.asarray(pool.sum(axis=1)).ravel()
        pool = sp.diags(1.0 / counts) @ pool
    h = g["x"]
    outs = []
    for _ in range(LAYERS):
        w1, b1 = _linear(rng, h.shape[1], HIDDEN)
        w2, b2 = _linear(rng, HIDDEN, HIDDEN)
        z = agg @ h
        z = np.maximum(z @ w1 + b1, 0.0) @ w2 + b2
        h = np.maximum(z, 0.0) * BN_EVAL_SCALE
        outs.append(pool @ h)
    return np.hstack(outs)


def degree_edges(g, bins=5):
    deg = np.asarray(g["adj"].sum(axis=1)).ravel()
    return np.linspace(0.0, deg.max() + 1e-9, bins + 1)


def handcrafted_stats(g, edges=None):
    """Node count, mean degree, 5-bin degree histogram (fractions). Bin edges are equal-width over the dataset's degree range (unstated in the paper)."""
    edges = degree_edges(g) if edges is None else edges
    deg = np.asarray(g["adj"].sum(axis=1)).ravel()
    out = np.zeros((g["n_graphs"], 2 + len(edges) - 1))
    for i in range(g["n_graphs"]):
        d = deg[g["graph_of_node"] == i]
        hist, _ = np.histogram(d, bins=edges)
        out[i, 0] = len(d)
        out[i, 1] = d.mean()
        out[i, 2:] = hist / len(d)
    return out


def probe(features, y, seed):
    """10-fold stratified CV; C chosen by inner 5-fold CV on the training folds; scaler fit on training folds only.

    Returns out-of-fold predictions (one per graph), per-fold accuracies and the number of convergence warnings.
    """
    outer = StratifiedKFold(n_splits=10, shuffle=True, random_state=seed)
    pred = np.full(len(y), -1)
    fold_acc = []
    n_warn = 0
    for tr, te in outer.split(features, y):
        model = GridSearchCV(
            make_pipeline(StandardScaler(), LinearSVC(max_iter=20000, random_state=seed)),
            {"linearsvc__C": C_GRID}, cv=StratifiedKFold(5, shuffle=True, random_state=seed), n_jobs=1)
        with warnings.catch_warnings(record=True) as caught:
            warnings.simplefilter("always", ConvergenceWarning)
            model.fit(features[tr], y[tr])
        n_warn += sum(issubclass(w.category, ConvergenceWarning) for w in caught)
        pred[te] = model.predict(features[te])
        fold_acc.append(float(np.mean(pred[te] == y[te])))
    return pred, fold_acc, n_warn


ARMS = ("gin", "stats", "gin_mean", "stats_gin")


def arm_features(g, arm, seed):
    if arm == "gin":
        return gin_embed(g, seed, "sum")
    if arm == "gin_mean":
        return gin_embed(g, seed, "mean")
    if arm == "stats":
        return handcrafted_stats(g)
    if arm == "stats_gin":
        return np.hstack([handcrafted_stats(g), gin_embed(g, seed, "sum")])
    raise ValueError(arm)
