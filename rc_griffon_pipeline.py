#!/usr/bin/env python3
"""
rc_griffon_pipeline.py
======================
Resonance Centrality pipeline tailored for Griffon vulture (Gyps fulvus)
multi-layer, multi-season networks.

Formula (locked 22 Oct 2026):
    RC = 0.6 * raw_degree + 0.5 * high_degree_triangles

where high_degree_triangles = number of triangles incident on the node
that touch at least one neighbor of degree >= 4.

Core capabilities
-----------------
1. Load one season × situation layer into an undirected NetworkX graph
   (GraphML, edge-list CSV, or adjacency matrix).
2. Compute RC, degree, strength (if weighted), eigenvector, betweenness,
   closeness, and triangle counts.
3. Leave-one-out local-damage ranking (triangles lost, clustering drop,
   k-core erosion) — the operational definition of the quality anchor.
4. Rank-correlation and top-1 hit rate of RC (and standard centralities)
   against the leave-one-out damage ranking.
5. Optional cross-layer / cross-season consistency summary.
6. Optional age (or other attribute) correlation with anchor status.

Designed so that when Orr / Nili / Noa share per-season, per-situation
matrices, only the loader needs to be pointed at the files.

Dependencies: networkx, numpy, pandas, scipy (optional for Spearman)

Author: Barbara J. Keiser
Date:   17 Dec 2026
"""

from __future__ import annotations

import argparse
import csv
import warnings
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional, Tuple

import networkx as nx
import numpy as np

try:
    import pandas as pd
    HAS_PANDAS = True
except ImportError:
    HAS_PANDAS = False

try:
    from scipy.stats import spearmanr
    HAS_SCIPY = True
except ImportError:
    HAS_SCIPY = False

# ---------------------------------------------------------------------------
# Formula constants (locked 22 Oct 2026)
# ---------------------------------------------------------------------------
RC_DEGREE_WEIGHT = 0.6
RC_TRIANGLE_WEIGHT = 0.5
HIGH_DEGREE_THRESHOLD = 4  # neighbor degree >= this counts as "high-degree"


# ---------------------------------------------------------------------------
# Graph loading
# ---------------------------------------------------------------------------

def load_graph(
    path: Path | str,
    *,
    weight_attr: Optional[str] = "weight",
    directed: bool = False,
) -> nx.Graph:
    """
    Load a single network layer from GraphML, edge-list CSV, or adjacency CSV.

    Accepted formats
    ----------------
    - *.graphml / *.xml  : NetworkX read_graphml
    - *.csv / *.tsv      : if two+ columns named source/target (or from/to),
                           treated as edge list; otherwise treated as square
                           adjacency matrix (index + columns = node ids).

    Returns an undirected simple graph (self-loops removed).
    Edge weights are preserved under the attribute name `weight` when present.
    """
    path = Path(path)
    if not path.exists():
        raise FileNotFoundError(path)

    suffix = path.suffix.lower()

    if suffix in {".graphml", ".xml"}:
        G = nx.read_graphml(path)
        if G.is_directed() and not directed:
            G = G.to_undirected()
        G = nx.Graph(G)
    elif suffix in {".csv", ".tsv", ".txt"}:
        sep = "\t" if suffix == ".tsv" else ","
        if not HAS_PANDAS:
            raise ImportError("pandas is required to load CSV/TSV networks")
        df = pd.read_csv(path, sep=sep)
        cols = [c.lower() for c in df.columns]

        # Edge list?
        src_candidates = {"source", "from", "i", "node1", "id1", "ego"}
        tgt_candidates = {"target", "to", "j", "node2", "id2", "alter"}
        src_col = next((df.columns[i] for i, c in enumerate(cols) if c in src_candidates), None)
        tgt_col = next((df.columns[i] for i, c in enumerate(cols) if c in tgt_candidates), None)

        if src_col is not None and tgt_col is not None:
            weight_col = None
            for cand in ("weight", "strength", "sri", "association", "w"):
                if cand in cols:
                    weight_col = df.columns[cols.index(cand)]
                    break
            G = nx.Graph()
            for _, row in df.iterrows():
                u, v = str(row[src_col]), str(row[tgt_col])
                if u == v:
                    continue
                if weight_col is not None:
                    G.add_edge(u, v, weight=float(row[weight_col]))
                else:
                    G.add_edge(u, v)
        else:
            # Adjacency matrix (first column = index)
            df = df.set_index(df.columns[0])
            df.index = df.index.astype(str)
            df.columns = df.columns.astype(str)
            G = nx.from_pandas_adjacency(df, create_using=nx.Graph)
    else:
        raise ValueError(f"Unsupported file type: {suffix}")

    G.remove_edges_from(nx.selfloop_edges(G))
    # Normalise node labels to str
    G = nx.relabel_nodes(G, {n: str(n) for n in G.nodes()})
    return G


def load_node_attributes(
    path: Path | str,
    id_col: str = "id",
) -> Dict[str, Dict[str, Any]]:
    """
    Load per-node metadata (age, sex, birth_year, …) from a CSV.
    Returns {node_id: {attr: value, ...}}.
    """
    if not HAS_PANDAS:
        raise ImportError("pandas required for attribute tables")
    df = pd.read_csv(path)
    id_col_actual = next(
        (c for c in df.columns if c.lower() in {id_col.lower(), "node", "individual", "bird", "vulture"}),
        df.columns[0],
    )
    attrs: Dict[str, Dict[str, Any]] = {}
    for _, row in df.iterrows():
        nid = str(row[id_col_actual])
        attrs[nid] = {c: row[c] for c in df.columns if c != id_col_actual}
    return attrs


# ---------------------------------------------------------------------------
# Core RC and supporting counts
# ---------------------------------------------------------------------------

def high_degree_triangles(G: nx.Graph, node: str, deg: Dict[str, int]) -> int:
    """
    Count triangles incident on `node` that touch at least one neighbor
    whose degree is >= HIGH_DEGREE_THRESHOLD.
    """
    neighbors = list(G.neighbors(node))
    if len(neighbors) < 2:
        return 0
    count = 0
    for i, u in enumerate(neighbors):
        for v in neighbors[i + 1 :]:
            if G.has_edge(u, v):
                if deg[u] >= HIGH_DEGREE_THRESHOLD or deg[v] >= HIGH_DEGREE_THRESHOLD:
                    count += 1
    return count


def compute_rc(G: nx.Graph) -> Dict[str, float]:
    """
    Resonance Centrality (locked formula):
        RC = 0.6 * raw_degree + 0.5 * high_degree_triangles
    """
    deg = dict(G.degree())
    rc = {}
    for n in G.nodes():
        hd_tri = high_degree_triangles(G, n, deg)
        rc[n] = RC_DEGREE_WEIGHT * deg[n] + RC_TRIANGLE_WEIGHT * hd_tri
    return rc


def compute_standard_centralities(G: nx.Graph) -> Dict[str, Dict[str, float]]:
    """Degree, strength (if weighted), eigenvector, betweenness, closeness, triangles."""
    deg = dict(G.degree())
    deg_c = nx.degree_centrality(G)

    # Strength (weighted degree) if edges carry weight
    has_weight = any("weight" in d for _, _, d in G.edges(data=True))
    if has_weight:
        strength = dict(G.degree(weight="weight"))
    else:
        strength = deg.copy()

    try:
        evec = nx.eigenvector_centrality(G, max_iter=500, tol=1e-6)
    except Exception:
        evec = {n: 0.0 for n in G.nodes()}

    btw = nx.betweenness_centrality(G, normalized=True)
    close = nx.closeness_centrality(G)

    # Raw triangle count per node
    tri = nx.triangles(G)

    return {
        "degree": {n: float(deg[n]) for n in G.nodes()},
        "degree_centrality": deg_c,
        "strength": {n: float(strength[n]) for n in G.nodes()},
        "eigenvector": evec,
        "betweenness": btw,
        "closeness": close,
        "triangles": {n: float(tri[n]) for n in G.nodes()},
    }


# ---------------------------------------------------------------------------
# Leave-one-out local-damage ranking (operational definition of the anchor)
# ---------------------------------------------------------------------------

def _graph_triangles_total(G: nx.Graph) -> int:
    return sum(nx.triangles(G).values()) // 3


def _mean_clustering(G: nx.Graph) -> float:
    if G.number_of_nodes() == 0:
        return 0.0
    return float(np.mean(list(nx.clustering(G).values())))


def _max_core_number(G: nx.Graph) -> int:
    if G.number_of_nodes() == 0:
        return 0
    return max(nx.core_number(G).values())


def leave_one_out_damage(G: nx.Graph) -> Dict[str, Dict[str, float]]:
    """
    For each node, remove it and record local structural loss:
      - triangles_lost
      - clustering_drop   (mean clustering before − after)
      - kcore_drop        (max core number before − after)

    Returns {node: {metric: value}} with higher values = more damage.
    Path-length change is intentionally omitted; it is the wrong yardstick
    for the quality-anchor concept.
    """
    base_tri = _graph_triangles_total(G)
    base_clust = _mean_clustering(G)
    base_core = _max_core_number(G)

    damage: Dict[str, Dict[str, float]] = {}
    nodes = list(G.nodes())

    for n in nodes:
        H = G.copy()
        H.remove_node(n)
        if H.number_of_nodes() == 0:
            damage[n] = {
                "triangles_lost": float(base_tri),
                "clustering_drop": float(base_clust),
                "kcore_drop": float(base_core),
            }
            continue
        damage[n] = {
            "triangles_lost": float(base_tri - _graph_triangles_total(H)),
            "clustering_drop": float(base_clust - _mean_clustering(H)),
            "kcore_drop": float(base_core - _max_core_number(H)),
        }
    return damage


def composite_damage_score(damage: Dict[str, Dict[str, float]]) -> Dict[str, float]:
    """
    Simple composite local-damage score for ranking.
    Normalises each metric to [0,1] across nodes then averages.
    """
    metrics = ["triangles_lost", "clustering_drop", "kcore_drop"]
    norms: Dict[str, Dict[str, float]] = {m: {} for m in metrics}

    for m in metrics:
        vals = [damage[n][m] for n in damage]
        mx = max(vals) if vals else 1.0
        if mx == 0:
            mx = 1.0
        for n in damage:
            norms[m][n] = damage[n][m] / mx

    composite = {}
    for n in damage:
        composite[n] = float(np.mean([norms[m][n] for m in metrics]))
    return composite


# ---------------------------------------------------------------------------
# Ranking utilities and evaluation
# ---------------------------------------------------------------------------

def rank_dict(scores: Dict[str, float], higher_is_better: bool = True) -> Dict[str, int]:
    """1 = best. Ties receive the minimum rank."""
    items = sorted(scores.items(), key=lambda x: -x[1] if higher_is_better else x[1])
    ranks = {}
    rank = 1
    for i, (n, v) in enumerate(items):
        if i > 0 and abs(v - items[i - 1][1]) > 1e-12:
            rank = i + 1
        ranks[n] = rank
    return ranks


def top_k(scores: Dict[str, float], k: int = 1) -> List[str]:
    items = sorted(scores.items(), key=lambda x: -x[1])
    return [n for n, _ in items[:k]]


def spearman_against_damage(
    scores: Dict[str, float],
    damage_composite: Dict[str, float],
) -> Tuple[float, float]:
    """Return (rho, p-value). Requires scipy; otherwise (nan, nan)."""
    if not HAS_SCIPY:
        return float("nan"), float("nan")
    nodes = sorted(set(scores) & set(damage_composite))
    if len(nodes) < 3:
        return float("nan"), float("nan")
    x = [scores[n] for n in nodes]
    y = [damage_composite[n] for n in nodes]
    rho, p = spearmanr(x, y)
    return float(rho), float(p)


def top1_hit(scores: Dict[str, float], damage_composite: Dict[str, float]) -> bool:
    """Does the top-scoring node under `scores` also top the damage ranking?"""
    if not scores or not damage_composite:
        return False
    return top_k(scores, 1)[0] == top_k(damage_composite, 1)[0]


# ---------------------------------------------------------------------------
# Single-layer analysis
# ---------------------------------------------------------------------------

def analyse_layer(
    G: nx.Graph,
    *,
    layer_name: str = "layer",
    node_attrs: Optional[Dict[str, Dict[str, Any]]] = None,
) -> Dict[str, Any]:
    """
    Full analysis of one network layer.

    Returns a dict with:
      - node_table (list of per-node records)
      - summary (top nodes, correlations, hit rates)
    """
    if G.number_of_nodes() < 2:
        return {"layer": layer_name, "error": "too few nodes", "node_table": [], "summary": {}}

    rc = compute_rc(G)
    cents = compute_standard_centralities(G)
    damage = leave_one_out_damage(G)
    damage_comp = composite_damage_score(damage)

    # Build per-node table
    node_table = []
    for n in G.nodes():
        row = {
            "node": n,
            "layer": layer_name,
            "RC": rc[n],
            "degree": cents["degree"][n],
            "strength": cents["strength"][n],
            "triangles": cents["triangles"][n],
            "eigenvector": cents["eigenvector"][n],
            "betweenness": cents["betweenness"][n],
            "closeness": cents["closeness"][n],
            "triangles_lost": damage[n]["triangles_lost"],
            "clustering_drop": damage[n]["clustering_drop"],
            "kcore_drop": damage[n]["kcore_drop"],
            "damage_composite": damage_comp[n],
        }
        if node_attrs and n in node_attrs:
            row.update(node_attrs[n])
        node_table.append(row)

    # Rankings & evaluation
    measures = {
        "RC": rc,
        "degree": cents["degree"],
        "strength": cents["strength"],
        "eigenvector": cents["eigenvector"],
        "betweenness": cents["betweenness"],
        "closeness": cents["closeness"],
        "triangles": cents["triangles"],
    }

    summary: Dict[str, Any] = {
        "layer": layer_name,
        "N": G.number_of_nodes(),
        "E": G.number_of_edges(),
        "density": nx.density(G),
        "quality_anchor_RC": top_k(rc, 1)[0],
        "routing_hub_betweenness": top_k(cents["betweenness"], 1)[0],
        "damage_top_node": top_k(damage_comp, 1)[0],
        "dual_role": top_k(rc, 1)[0] == top_k(cents["betweenness"], 1)[0],
    }

    eval_rows = []
    for name, scores in measures.items():
        rho, p = spearman_against_damage(scores, damage_comp)
        hit = top1_hit(scores, damage_comp)
        eval_rows.append({
            "measure": name,
            "spearman_rho": rho,
            "spearman_p": p,
            "top1_hit": hit,
            "top_node": top_k(scores, 1)[0],
        })
    summary["evaluation"] = eval_rows

    # Age correlation (if present)
    if node_attrs:
        ages = {}
        for n, a in node_attrs.items():
            for key in ("age", "Age", "AGE", "birth_year", "BirthYear"):
                if key in a and n in rc:
                    try:
                        ages[n] = float(a[key])
                        break
                    except (TypeError, ValueError):
                        pass
        if len(ages) >= 5 and HAS_SCIPY:
            nodes = sorted(ages)
            rho_age, p_age = spearmanr([rc[n] for n in nodes], [ages[n] for n in nodes])
            summary["RC_age_spearman"] = float(rho_age)
            summary["RC_age_p"] = float(p_age)

    return {
        "layer": layer_name,
        "node_table": node_table,
        "summary": summary,
        "rc": rc,
        "damage_composite": damage_comp,
        "centralities": cents,
    }


# ---------------------------------------------------------------------------
# Multi-layer / multi-season driver
# ---------------------------------------------------------------------------

def run_pipeline(
    layers: Dict[str, Path | str],
    *,
    attrs_path: Optional[Path | str] = None,
    out_dir: Path | str = ".",
    save_nodes: bool = True,
) -> List[Dict[str, Any]]:
    """
    layers : mapping of layer label → file path
             e.g. {"2022_breeding_roost": "roost_2022B.csv",
                   "2022_breeding_flight": "flight_2022B.csv", ...}

    Writes:
      - rc_griffon_nodes.csv   (all nodes, all layers)
      - rc_griffon_summary.csv (one row per layer + evaluation metrics)
    """
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    node_attrs = load_node_attributes(attrs_path) if attrs_path else None

    all_results = []
    all_nodes = []
    summary_rows = []

    print(f"Running Griffon RC pipeline on {len(layers)} layer(s) ...")
    print(f"  Formula: RC = {RC_DEGREE_WEIGHT} * degree + {RC_TRIANGLE_WEIGHT} * high_degree_triangles")
    print(f"  High-degree threshold: neighbor degree >= {HIGH_DEGREE_THRESHOLD}\n")

    for label, path in layers.items():
        print(f"  [{label}] loading {path}")
        G = load_graph(path)
        result = analyse_layer(G, layer_name=label, node_attrs=node_attrs)
        all_results.append(result)

        if result.get("node_table"):
            all_nodes.extend(result["node_table"])

        s = result["summary"]
        if "error" in result:
            print(f"    ERROR: {result['error']}")
            continue

        print(f"    N={s['N']}  E={s['E']}  density={s['density']:.3f}")
        print(f"    RC anchor : {s['quality_anchor_RC']}")
        print(f"    Routing hub: {s['routing_hub_betweenness']}")
        print(f"    Damage top: {s['damage_top_node']}")
        print(f"    Dual role : {s['dual_role']}")

        for ev in s.get("evaluation", []):
            flag = " *" if ev["top1_hit"] else ""
            print(f"      {ev['measure']:<14}  rho={ev['spearman_rho']:+.3f}  top1_hit={ev['top1_hit']}{flag}")

        # Flatten evaluation into summary row
        row = {
            "layer": label,
            "N": s["N"],
            "E": s["E"],
            "density": s["density"],
            "RC_anchor": s["quality_anchor_RC"],
            "routing_hub": s["routing_hub_betweenness"],
            "damage_top": s["damage_top_node"],
            "dual_role": s["dual_role"],
        }
        for ev in s.get("evaluation", []):
            row[f"rho_{ev['measure']}"] = ev["spearman_rho"]
            row[f"hit_{ev['measure']}"] = ev["top1_hit"]
        if "RC_age_spearman" in s:
            row["RC_age_spearman"] = s["RC_age_spearman"]
            row["RC_age_p"] = s["RC_age_p"]
        summary_rows.append(row)
        print()

    # Write outputs
    if save_nodes and all_nodes and HAS_PANDAS:
        nodes_path = out_dir / "rc_griffon_nodes.csv"
        pd.DataFrame(all_nodes).to_csv(nodes_path, index=False)
        print(f"Wrote {nodes_path}")
    elif save_nodes and all_nodes:
        nodes_path = out_dir / "rc_griffon_nodes.csv"
        keys = list(all_nodes[0].keys())
        with open(nodes_path, "w", newline="") as f:
            w = csv.DictWriter(f, fieldnames=keys)
            w.writeheader()
            w.writerows(all_nodes)
        print(f"Wrote {nodes_path}")

    if summary_rows:
        sum_path = out_dir / "rc_griffon_summary.csv"
        if HAS_PANDAS:
            pd.DataFrame(summary_rows).to_csv(sum_path, index=False)
        else:
            keys = list(summary_rows[0].keys())
            with open(sum_path, "w", newline="") as f:
                w = csv.DictWriter(f, fieldnames=keys)
                w.writeheader()
                w.writerows(summary_rows)
        print(f"Wrote {sum_path}")

    # Cross-layer consistency (who is anchor in how many layers?)
    if len(all_results) > 1:
        from collections import Counter
        anchors = [r["summary"].get("quality_anchor_RC") for r in all_results if "quality_anchor_RC" in r["summary"]]
        print("\nCross-layer RC anchor frequency:")
        for node, cnt in Counter(anchors).most_common():
            print(f"  {node}: {cnt} / {len(anchors)} layers")

    return all_results


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------

def main():
    ap = argparse.ArgumentParser(
        description="Resonance Centrality pipeline for Griffon vulture multi-layer networks"
    )
    ap.add_argument(
        "--layers",
        type=str,
        required=True,
        help="Comma-separated layer specs: label=path,label=path,... "
             "Example: 2022B_roost=roost.csv,2022B_flight=flight.csv",
    )
    ap.add_argument("--attrs", type=str, default="", help="Optional node-attribute CSV (age, sex, …)")
    ap.add_argument("--out-dir", type=str, default="griffon_rc_out")
    ap.add_argument("--no-nodes", action="store_true", help="Skip writing per-node CSV")
    args = ap.parse_args()

    layers: Dict[str, str] = {}
    for spec in args.layers.split(","):
        spec = spec.strip()
        if not spec:
            continue
        if "=" not in spec:
            raise SystemExit(f"Layer spec must be label=path, got: {spec}")
        label, path = spec.split("=", 1)
        layers[label.strip()] = path.strip()

    if not layers:
        raise SystemExit("No layers provided")

    run_pipeline(
        layers,
        attrs_path=args.attrs or None,
        out_dir=args.out_dir,
        save_nodes=not args.no_nodes,
    )


if __name__ == "__main__":
    main()
