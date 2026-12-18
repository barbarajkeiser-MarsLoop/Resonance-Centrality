#!/usr/bin/env python3
"""
rc_any_network.py
=================
One script for any network (animal, CERN bins, anything with nodes and ties).

WHAT IT DOES
  1. Loads a network: GraphML, edge-list CSV/TSV (source,target[,weight]), or
     a square adjacency-matrix CSV.
  2. Computes, per node: degree, strength, eigenvector, betweenness,
     closeness, local clustering coefficient (transitivity), k-core, RC (the
     locked formula), plus two closed-form "anchor" candidates (S, D below).
  3. Prints the TOP and BOTTOM node for each measure (ties are listed, not hidden).
  4. Runs the removal test: take each node out, measure what the rest of the
     network loses. These are the operational definitions of the roles:
        anchor outcome  = local erosion  (drop in local efficiency of the
                          remaining nodes, and drop in their local clustering)
        hub outcome     = global loss    (drop in global efficiency)
        spread outcome  = outbreak size  (independent dynamic, optional)
  5. Scores every measure against every outcome (Spearman rho, top-1 credit,
     where the true top node sits in that measure's ranking).
  6. --benchmark: planted-anchor test and a multi-network agreement table.

HONESTY NOTES (read before quoting any number)
  * "triangles lost on removal" equals the node's triangle count by identity.
    It is NOT used as an independent outcome here. Any triangle-based RC
    "recovering" it would be recovering itself.
  * Removal outcomes are structural. For CERN bins, "removing a node" is a
    statement about the graph, not a physical removal.
  * Cooperation cannot be measured from a graph alone; it needs behaviour.
  * Small networks have many ties; this script reports ties instead of
    breaking them silently.

Dependencies: networkx, numpy, scipy, pandas
Usage:
  python rc_any_network.py --input net.graphml
  python rc_any_network.py --input edges.csv --min-weight 0.1 --sir 500
  python rc_any_network.py --benchmark --seeds 100
"""
from __future__ import annotations

import argparse
import sys
import warnings
from pathlib import Path
from typing import Dict, List, Optional, Tuple

import networkx as nx
import numpy as np
import pandas as pd
from scipy.sparse import csr_matrix
from scipy.sparse.csgraph import connected_components, shortest_path
from scipy.stats import spearmanr

# Locked RC formula (22 Oct 2026): RC = 0.6 * degree + 0.5 * high-degree triangles
RC_DEGREE_WEIGHT = 0.6
RC_TRIANGLE_WEIGHT = 0.5
HIGH_DEGREE_THRESHOLD = 4


# --------------------------------------------------------------------------
# Loading
# --------------------------------------------------------------------------
def load_graph(path, min_weight: Optional[float] = None) -> nx.Graph:
    path = Path(path)
    if not path.exists():
        raise FileNotFoundError(path)
    suf = path.suffix.lower()
    if suf in {".graphml", ".xml"}:
        G = nx.Graph(nx.read_graphml(path))
    elif suf in {".csv", ".tsv", ".txt"}:
        sep = "\t" if suf == ".tsv" else ","
        df = pd.read_csv(path, sep=sep)
        low = [str(c).lower() for c in df.columns]
        src_c = {"source", "from", "i", "node1", "id1", "ego"}
        tgt_c = {"target", "to", "j", "node2", "id2", "alter"}
        s = next((df.columns[i] for i, c in enumerate(low) if c in src_c), None)
        t = next((df.columns[i] for i, c in enumerate(low) if c in tgt_c), None)
        if s is not None and t is not None:
            w = next((df.columns[low.index(c)] for c in
                      ("weight", "strength", "sri", "association", "w") if c in low), None)
            G = nx.Graph()
            for _, r in df.iterrows():
                u, v = str(r[s]), str(r[t])
                if u == v:
                    continue
                if w is not None:
                    G.add_edge(u, v, weight=float(r[w]))
                else:
                    G.add_edge(u, v)
        else:
            df = df.set_index(df.columns[0])
            df.index = df.index.astype(str)
            df.columns = df.columns.astype(str)
            G = nx.from_pandas_adjacency(df, create_using=nx.Graph)
    else:
        raise ValueError(f"Unsupported file type: {suf}")
    G.remove_edges_from(nx.selfloop_edges(G))
    G = nx.relabel_nodes(G, {n: str(n) for n in G})
    if min_weight is not None:
        drop = [(u, v) for u, v, d in G.edges(data=True) if d.get("weight", 1.0) < min_weight]
        G.remove_edges_from(drop)
    return G


def is_weighted(G: nx.Graph) -> bool:
    return any("weight" in d for _, _, d in G.edges(data=True))


# --------------------------------------------------------------------------
# Measures
# --------------------------------------------------------------------------
def _adj(G):
    return {n: set(G[n]) for n in G}


def triangles_per_node(adj) -> Dict[str, int]:
    out = {}
    for v, nb in adj.items():
        nbl = list(nb)
        t = 0
        for i, u in enumerate(nbl):
            au = adj[u]
            for w in nbl[i + 1:]:
                if w in au:
                    t += 1
        out[v] = t
    return out


def rc_locked(adj) -> Dict[str, float]:
    deg = {n: len(nb) for n, nb in adj.items()}
    out = {}
    for v, nb in adj.items():
        nbl = list(nb)
        hd = 0
        for i, u in enumerate(nbl):
            au = adj[u]
            for w in nbl[i + 1:]:
                if w in au and (deg[u] >= HIGH_DEGREE_THRESHOLD or deg[w] >= HIGH_DEGREE_THRESHOLD):
                    hd += 1
        out[v] = RC_DEGREE_WEIGHT * deg[v] + RC_TRIANGLE_WEIGHT * hd
    return out


def support_scores(adj, tri) -> Tuple[Dict[str, float], Dict[str, float]]:
    """
    S(v) = sum over neighbours u of  t_uv / T_u
           t_uv = common neighbours of u and v, T_u = triangles at u.
    How much of each neighbour's local cohesion runs through v, summed.
    D(v) = S(v) / degree(v): the average share, independent of how many ties v has.
    No tuned weights.
    """
    S, D = {}, {}
    for v, nb in adj.items():
        s = 0.0
        for u in nb:
            if tri[u] > 0:
                s += len(adj[u] & nb) / tri[u]
        S[v] = s
        D[v] = s / len(nb) if nb else 0.0
    return S, D


def eigenvector_c(G: nx.Graph, weighted: bool) -> Dict[str, float]:
    nodes = list(G)
    A = nx.to_numpy_array(G, nodelist=nodes, weight="weight" if weighted else None)
    _, vecs = np.linalg.eigh(A)
    v = np.abs(vecs[:, -1])
    return dict(zip(nodes, v))


def compute_measures(G: nx.Graph, distance: str = "inverse") -> Dict[str, Dict[str, float]]:
    weighted = is_weighted(G)
    H = G.copy()
    dist_attr = None
    if weighted and distance == "inverse":
        for u, v, d in H.edges(data=True):
            d["dist"] = 1.0 / d["weight"] if d["weight"] > 0 else np.inf
        dist_attr = "dist"
    adj = _adj(G)
    tri = triangles_per_node(adj)
    S, D = support_scores(adj, tri)
    m = {
        "degree": {n: float(len(adj[n])) for n in G},
        "strength": dict(G.degree(weight="weight")) if weighted else {n: float(len(adj[n])) for n in G},
        "eigenvector": eigenvector_c(G, weighted),
        "betweenness": nx.betweenness_centrality(H, weight=dist_attr),
        "closeness": nx.closeness_centrality(H, distance=dist_attr),
        "local_clustering": nx.clustering(G),
        "kcore": {n: float(c) for n, c in nx.core_number(G).items()},
        "triangles": {n: float(t) for n, t in tri.items()},
        "RC_locked": rc_locked(adj),
        "S_support": S,
        "D_dependence": D,
    }
    return m


# --------------------------------------------------------------------------
# Removal outcomes (exact, brute force, binary structure)
# --------------------------------------------------------------------------
def _local_eff_node(G: nx.Graph, u) -> float:
    nb = list(G[u])
    if len(nb) < 2:
        return 0.0
    return nx.global_efficiency(G.subgraph(nb))


def _sum_inv_dist(A: csr_matrix, keep: np.ndarray) -> float:
    n = A.shape[0]
    D = shortest_path(A, directed=False, unweighted=True)
    with np.errstate(divide="ignore"):
        inv = np.where(np.isfinite(D) & (D > 0), 1.0 / D, 0.0)
    sub = inv[np.ix_(keep, keep)]
    return float(sub.sum())


def removal_outcomes(G: nx.Graph) -> Dict[str, Dict[str, float]]:
    nodes = list(G)
    n = len(nodes)
    idx = {v: i for i, v in enumerate(nodes)}
    A = csr_matrix(nx.to_scipy_sparse_array(G, nodelist=nodes, weight=None, format="csr"))
    c0 = nx.clustering(G)
    le0 = {u: _local_eff_node(G, u) for u in nodes}
    D0 = shortest_path(A, directed=False, unweighted=True)
    with np.errstate(divide="ignore"):
        inv0 = np.where(np.isfinite(D0) & (D0 > 0), 1.0 / D0, 0.0)
    d_local, d_clust, d_glob = {}, {}, {}
    for v in nodes:
        nb = list(G[v])
        H = G.copy()
        H.remove_node(v)
        # local erosion: only neighbours of v can change
        d_local[v] = sum(le0[u] - _local_eff_node(H, u) for u in nb) / max(n - 1, 1)
        d_clust[v] = sum(c0[u] - nx.clustering(H, u) for u in nb)
        # global efficiency lost over the remaining nodes
        keep = np.array([i for i in range(n) if i != idx[v]])
        before = float(inv0[np.ix_(keep, keep)].sum())
        A1 = A[keep][:, keep]
        after = _sum_inv_dist(A1, np.arange(n - 1))
        d_glob[v] = (before - after) / max((n - 1) * (n - 2), 1)
    return {"erosion_local_eff": d_local, "erosion_clustering": d_clust, "loss_global_eff": d_glob}


def spread_outcome(G: nx.Graph, reps: int = 500, beta: Optional[float] = None,
                   seed: int = 1) -> Tuple[Dict[str, float], float]:
    """
    Single-spreader outcome. SIR with one-step infectious period is bond
    percolation: each tie transmits with probability beta, and the outbreak
    from seed v is the size of v's component. One component labelling per
    replicate scores every seed at once.
    beta default = 1.5 x the epidemic threshold <k>/(<k^2> - <k>).
    """
    rng = np.random.default_rng(seed)
    nodes = list(G)
    idx = {v: i for i, v in enumerate(nodes)}
    edges = np.array([(idx[u], idx[v]) for u, v in G.edges()])
    deg = np.array([G.degree(v) for v in nodes], float)
    if beta is None:
        k1, k2 = deg.mean(), (deg ** 2).mean()
        bc = k1 / (k2 - k1) if k2 > k1 else 1.0
        beta = min(1.0, 1.5 * bc)
    tot = np.zeros(len(nodes))
    n = len(nodes)
    for _ in range(reps):
        keep = rng.random(len(edges)) < beta
        e = edges[keep]
        M = csr_matrix((np.ones(len(e)), (e[:, 0], e[:, 1])), shape=(n, n))
        _, lab = connected_components(M, directed=False)
        sizes = np.bincount(lab)
        tot += sizes[lab]
    return {v: tot[idx[v]] / reps for v in nodes}, beta


# --------------------------------------------------------------------------
# Scoring
# --------------------------------------------------------------------------
def _top_set(scores: Dict[str, float], eps=1e-12) -> List[str]:
    mx = max(scores.values())
    return [n for n, v in scores.items() if v >= mx - eps]


def _bottom_set(scores: Dict[str, float], eps=1e-12) -> List[str]:
    mn = min(scores.values())
    return [n for n, v in scores.items() if v <= mn + eps]


def score_against(pred: Dict[str, float], outcome: Dict[str, float]) -> Dict[str, float]:
    nodes = sorted(pred)
    x = np.array([pred[n] for n in nodes])
    y = np.array([outcome[n] for n in nodes])
    if np.ptp(x) == 0 or np.ptp(y) == 0:
        rho = float("nan")
    else:
        rho = float(spearmanr(x, y)[0])
    P, O = set(_top_set(pred)), set(_top_set(outcome))
    credit = len(P & O) / len(P)                       # tie-aware top-1
    # percentile position of the outcome's top node(s) in the predictor ranking
    ranks = pd.Series(pred).rank(method="average", ascending=True)   # high score = high rank
    pct = float(np.mean([(ranks[o] - 1) / max(len(nodes) - 1, 1) for o in O]))
    return {"rho": rho, "top1_credit": credit, "true_top_percentile": pct}


def beyond_degree(outcome: Dict[str, float], degree: Dict[str, float]) -> Dict[str, float]:
    nodes = list(outcome)
    x = np.array([degree[n] for n in nodes])
    y = np.array([outcome[n] for n in nodes])
    if np.ptp(x) == 0:
        res = y - y.mean()
    else:
        b, a = np.polyfit(x, y, 1)
        res = y - (b * x + a)
    return dict(zip(nodes, res))


def fmt_set(nodes: List[str], scores: Dict[str, float], cap=3) -> str:
    v = scores[nodes[0]]
    shown = ", ".join(nodes[:cap])
    more = f" +{len(nodes) - cap} tied" if len(nodes) > cap else ""
    return f"{shown}{more} ({v:.4g})"


# --------------------------------------------------------------------------
# Single-network analysis
# --------------------------------------------------------------------------
def analyse(G: nx.Graph, *, distance="inverse", do_removal=True, sir_reps=0,
            max_removal_n=1500, verbose=True):
    G = nx.Graph(G)
    n, m = G.number_of_nodes(), G.number_of_edges()
    comps = nx.number_connected_components(G)
    if verbose:
        print(f"\nNetwork: N={n} nodes, E={m} edges, density={nx.density(G):.3f}, "
              f"components={comps}, weighted={is_weighted(G)}")
        if comps > 1:
            print("  NOTE: disconnected. Closeness uses the Wasserman-Faust correction; "
                  "eigenvector concentrates on the strongest component.")
    meas = compute_measures(G, distance)

    if verbose:
        print("\nTOP and BOTTOM node per measure")
        print(f"{'measure':<18}{'top':<46}{'bottom'}")
        for name, sc in meas.items():
            print(f"{name:<18}{fmt_set(_top_set(sc), sc):<46}{fmt_set(_bottom_set(sc), sc)}")

    result = {"measures": meas, "outcomes": {}, "evaluation": None}
    if not do_removal:
        return result
    if n > max_removal_n:
        warnings.warn(f"N={n} > {max_removal_n}: removal test skipped (use --max-removal-n).")
        return result

    out = removal_outcomes(G)
    if sir_reps > 0:
        out["spread_size"], beta = spread_outcome(G, reps=sir_reps)
        if verbose:
            print(f"\nSpread outcome: bond-percolation SIR, beta={beta:.3f}, {sir_reps} replicates")
    out["erosion_beyond_degree"] = beyond_degree(out["erosion_local_eff"], meas["degree"])
    result["outcomes"] = out

    rows = []
    for pn, ps in meas.items():
        if pn == "triangles":
            continue                                    # identity with triangles-lost; kept as a baseline below
        for on, os_ in out.items():
            r = score_against(ps, os_)
            rows.append({"measure": pn, "outcome": on, **r})
    # triangles baseline vs the non-identity outcomes
    for on, os_ in out.items():
        r = score_against(meas["triangles"], os_)
        rows.append({"measure": "triangles", "outcome": on, **r})
    ev = pd.DataFrame(rows)
    result["evaluation"] = ev

    if verbose:
        print("\nROLE READ-OUT (from actual removal, not from a formula)")
        for on in out:
            top = _top_set(out[on])
            print(f"  top by {on:<24}: {fmt_set(top, out[on])}")
        hub = set(_top_set(out["loss_global_eff"]))
        anc = set(_top_set(out["erosion_local_eff"]))
        print(f"  routing hub (global loss) vs anchor (local erosion): "
              f"{'SAME node = dual role' if hub & anc else 'DIFFERENT nodes = split roles'}")
        print("\nHOW WELL EACH MEASURE RECOVERS EACH OUTCOME (Spearman rho | tie-aware top-1 | percentile of true top)")
        for on in out:
            print(f"\n  outcome: {on}")
            sub = ev[ev.outcome == on].sort_values("rho", ascending=False)
            for _, r in sub.iterrows():
                print(f"    {r.measure:<18} rho={r.rho:+.3f}  top1={r.top1_credit:.2f}  pct={r.true_top_percentile:.2f}")
    return result


def node_table(result) -> pd.DataFrame:
    d = {**result["measures"], **{f"OUT_{k}": v for k, v in result["outcomes"].items()}}
    return pd.DataFrame(d).rename_axis("node").reset_index()


# --------------------------------------------------------------------------
# Benchmark: planted anchor + multi-network agreement
# --------------------------------------------------------------------------
def make_planted(seed: int):
    """
    Planted roles (my reading of the definition; not data):
      anchor : sits in one community whose three sub-groups are dense inside and
               joined to each other ONLY through the anchor. Moderate degree.
      broker : one tie into each of the other communities. Global routing role,
               almost no triangles.
      social : many ties to random nodes everywhere. Highest degree, low clustering.
    """
    rng = np.random.default_rng(seed)
    G = nx.Graph()
    nid = 0
    comms = []
    # community 0 : three dense sub-groups of 5 + anchor
    subs = []
    for _ in range(3):
        grp = list(range(nid, nid + 5)); nid += 5
        for i in range(5):
            for j in range(i + 1, 5):
                if rng.random() < 0.85:
                    G.add_edge(grp[i], grp[j])
        subs.append(grp)
    anchor = nid; nid += 1
    for grp in subs:
        for u in rng.choice(grp, 3, replace=False):
            G.add_edge(anchor, int(u))
    comms.append([x for g in subs for x in g] + [anchor])
    # four other communities, ER p=0.35, size 15
    for _ in range(4):
        grp = list(range(nid, nid + 15)); nid += 15
        for i in range(15):
            for j in range(i + 1, 15):
                if rng.random() < 0.35:
                    G.add_edge(grp[i], grp[j])
        comms.append(grp)
    # keep everything in one component with a few weak links
    for a, b in zip(comms[:-1], comms[1:]):
        G.add_edge(int(rng.choice(a)), int(rng.choice(b)))
    broker = nid; nid += 1
    for c in comms:
        G.add_edge(broker, int(rng.choice(c)))
    social = nid; nid += 1
    for u in rng.choice([x for x in G if x != social], 22, replace=False):
        G.add_edge(social, int(u))
    G = nx.relabel_nodes(G, {n: str(n) for n in G})
    return G, {"anchor": str(anchor), "broker": str(broker), "social": str(social)}


def benchmark(seeds: int = 100, sir_reps: int = 200):
    print(f"\n=== PLANTED-ANCHOR TEST ({seeds} random networks, ~83 nodes each) ===")
    names = None
    agg: Dict[str, Dict[str, List[float]]] = {}
    for s in range(seeds):
        G, roles = make_planted(s)
        meas = compute_measures(G)
        if names is None:
            names = [k for k in meas if k != "triangles"] + ["triangles"]
            agg = {k: {"anchor_top1": [], "anchor_pct": [], "top_is_broker": [], "top_is_social": []} for k in names}
        for k in names:
            sc = meas[k]
            top = set(_top_set(sc))
            ranks = pd.Series(sc).rank(method="average")
            agg[k]["anchor_top1"].append(len(top & {roles["anchor"]}) / len(top))
            agg[k]["anchor_pct"].append((ranks[roles["anchor"]] - 1) / (len(sc) - 1))
            agg[k]["top_is_broker"].append(len(top & {roles["broker"]}) / len(top))
            agg[k]["top_is_social"].append(len(top & {roles["social"]}) / len(top))
    print(f"{'measure':<18}{'anchor=top':>11}{'anchor pct':>12}{'top=broker':>12}{'top=social':>12}")
    for k in names:
        a = agg[k]
        print(f"{k:<18}{np.mean(a['anchor_top1']):>11.2f}{np.mean(a['anchor_pct']):>12.2f}"
              f"{np.mean(a['top_is_broker']):>12.2f}{np.mean(a['top_is_social']):>12.2f}")

    print("\n=== AGREEMENT WITH REMOVAL OUTCOMES ACROSS A NETWORK PANEL ===")
    panel = {"karate": nx.karate_club_graph(),
             "les_miserables": nx.Graph(nx.les_miserables_graph()),
             "florentine": nx.florentine_families_graph()}
    for i in range(6):
        panel[f"SBM_{i}"] = nx.stochastic_block_model([20, 20, 20, 20], 
            [[.3 if a == b else .02 for b in range(4)] for a in range(4)], seed=100 + i)
    for i in range(3):
        panel[f"BA_{i}"] = nx.barabasi_albert_graph(80, 3, seed=200 + i)
    for i in range(3):
        panel[f"WS_{i}"] = nx.connected_watts_strogatz_graph(80, 6, 0.1, seed=300 + i)
    for i in range(6):
        panel[f"planted_{i}"] = make_planted(500 + i)[0]
    rows = []
    for name, G in panel.items():
        G = nx.Graph(G)
        G = nx.relabel_nodes(G, {n: str(n) for n in G})
        G = G.subgraph(max(nx.connected_components(G), key=len)).copy()
        meas = compute_measures(G)
        out = removal_outcomes(G)
        out["spread_size"], _ = spread_outcome(G, reps=sir_reps)
        for pn, ps in meas.items():
            for on, os_ in out.items():
                r = score_against(ps, os_)
                rows.append({"net": name, "measure": pn, "outcome": on, **r})
    df = pd.DataFrame(rows)
    piv = df.pivot_table(index="measure", columns="outcome", values="rho", aggfunc="mean")
    print(f"mean Spearman rho over {len(panel)} networks (rows = measure, columns = removal outcome)")
    print(piv.round(2).to_string())
    print("\nNote: the 'triangles' row against erosion outcomes is the baseline any RC must beat.")
    return df


# --------------------------------------------------------------------------
def main():
    ap = argparse.ArgumentParser(description="Centralities + RC + removal-based anchor test on any network")
    ap.add_argument("--input", type=str, help="GraphML, edge-list CSV/TSV, or adjacency CSV")
    ap.add_argument("--out-dir", type=str, default="rc_any_out")
    ap.add_argument("--min-weight", type=float, default=None, help="drop ties below this weight")
    ap.add_argument("--distance", choices=["inverse", "hop"], default="inverse",
                    help="weighted networks: distance = 1/weight (default) or hop count")
    ap.add_argument("--no-removal", action="store_true")
    ap.add_argument("--max-removal-n", type=int, default=1500)
    ap.add_argument("--sir", type=int, default=0, help="replicates for the spread outcome (0 = skip)")
    ap.add_argument("--benchmark", action="store_true")
    ap.add_argument("--seeds", type=int, default=100)
    a = ap.parse_args()

    if a.benchmark:
        benchmark(a.seeds)
        return
    if not a.input:
        ap.error("--input is required unless --benchmark is used")
    G = load_graph(a.input, a.min_weight)
    res = analyse(G, distance=a.distance, do_removal=not a.no_removal,
                  sir_reps=a.sir, max_removal_n=a.max_removal_n)
    out = Path(a.out_dir)
    out.mkdir(parents=True, exist_ok=True)
    node_table(res).to_csv(out / "nodes.csv", index=False)
    if res["evaluation"] is not None:
        res["evaluation"].to_csv(out / "evaluation.csv", index=False)
    rows = []
    for k, sc in res["measures"].items():
        rows.append({"measure": k, "top": "|".join(_top_set(sc)), "top_value": max(sc.values()),
                     "bottom": "|".join(_bottom_set(sc)), "bottom_value": min(sc.values())})
    pd.DataFrame(rows).to_csv(out / "top_bottom.csv", index=False)
    print(f"\nWrote {out}/nodes.csv, top_bottom.csv" + (", evaluation.csv" if res["evaluation"] is not None else ""))


if __name__ == "__main__":
    main()
