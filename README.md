# Resonance Centrality 🐬🐦🦇🐋✨

**A composite metric revealing two structurally distinct classes of important individuals in animal social networks**

[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.19009606.svg)](https://doi.org/10.5281/zenodo.19009606)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue?style=flat-square)](LICENSE)
[![Python](https://img.shields.io/badge/Python-3.8+-brightgreen?style=flat-square)](https://python.org)
[![NetworkX](https://img.shields.io/badge/NetworkX-3.6+-orange?style=flat-square)](https://networkx.org)
[![Status](https://img.shields.io/badge/status-exploratory%20%C2%B7%20not%20under%20review-orange?style=flat-square)](https://doi.org/10.5281/zenodo.19009606)

---

Betweenness centrality has been the standard lens for animal network analysis for two decades — but it only sees **half the picture**. It finds the routing hub. It misses the quality anchor.

**Resonance Centrality** is an attempt to score both.

- **Grins** → routing hubs that keep everyone connected (high betweenness)
- **Beescratches** → quality anchors that build the richest local neighborhoods (invisible to betweenness)
- **True Grins** → rare super-nodes dominating both roles simultaneously

Under the **earlier formula** (below), five datasets spanning four species scored at the **100th percentile** against 100 null permutations, with effect sizes from **5.76σ to 29.88σ**. These numbers have **not been re-run under the current formula**, and a permutation null is a simple one. A location-respecting null is still to do. See *What the December 2026 tests show*.

> **Status (Dec 2026):** exploratory method, not under peer review. Journals have declined an earlier version. Edits to this page remove claims I could not support and keep the results as they were first run, labeled as such.

**Preprint:** [10.5281/zenodo.19009606](https://doi.org/10.5281/zenodo.19009606)

---

## The Species

<table>
<tr>
<td align="center" width="25%">
<img src="https://en.wikipedia.org/wiki/Special:FilePath/Bottlenose_dolphin_with_young.JPG" width="180" alt="Bottlenose dolphin"/><br>
<b>Bottlenose dolphin</b><br>
<i>Tursiops truncatus</i><br>
Doubtful Sound, NZ<br>
17.72σ · Beescratch
</td>
<td align="center" width="25%">
<img src="https://en.wikipedia.org/wiki/Special:FilePath/Philetairus_socius_(Etosha,_2013).jpg" width="180" alt="Sociable weaver"/><br>
<b>Sociable weaver</b><br>
<i>Philetairus socius</i><br>
Kalahari, South Africa<br>
29.88σ · Beescratch / True Grin ⭐
</td>
<td align="center" width="25%">
<img src="https://en.wikipedia.org/wiki/Special:FilePath/Common_vampire_bat,_Desmodus_rotundus.jpg" width="180" alt="Vampire bat"/><br>
<b>Vampire bat</b><br>
<i>Desmodus rotundus</i><br>
Cranbrook colony<br>
5.76σ · Grin + Beescratch
</td>
<td align="center" width="25%">
<img src="https://upload.wikimedia.org/wikipedia/commons/3/37/Killerwhales_jumping.jpg" width="180" alt="Southern Resident killer whale"/><br>
<b>Killer whale</b><br>
<i>Orcinus orca</i><br>
Southern Residents<br>
26.90σ · True Grin 🆕
</td>
</tr>
</table>

---

<sub>σ values under the species names are from the earlier formula and have not been re-run.</sub>

---

## The Formula

**Current (locked Oct 22, 2026):**

```
RC = (0.6 × degree) + (0.5 × high-degree triangles)
```

| Component | What it measures | Weight |
|-----------|-----------------|--------|
| **Degree** | Raw number of ties: how socially connected? | 0.6 |
| **High-degree triangles** | Triangles that touch a neighbor of degree ≥ 4: how interwoven is the local circle? | 0.5 |

The weights come from a grid search against a planted-anchor test. They are empirical, not derived. **Betweenness is no longer part of RC**; the routing hub is defined by betweenness on its own, so the two roles stay independent definitions.

**Earlier formula (v1 to v9). This is the one behind every σ value on this page:**

```
RC = (Rhythm × 0.4) + (Coherence × 0.4) + (Bridging × 0.2)
```

| Component | What it measures | Weight |
|-----------|-----------------|--------|
| **Rhythm** | Normalized degree centrality: how socially connected? | 0.4 |
| **Coherence** | Neighborhood density: how rich and interwoven is their circle? | 0.4 |
| **Bridging** | Normalized betweenness: how much does the network route through them? | 0.2 |

Why it changed: in a planted-anchor test the earlier formula recovered the anchor 0.41 of the time, then 0.00 once peripheral triangles appeared, because a low-degree node with clustering 1.0 gets a large boost from the clustering term.

> **Implementation note:** betweenness (the hub measure) must be computed with `weight='weight'`. NetworkX's default (unweighted) gives structurally incorrect results on weighted networks.

---

## Validation (earlier formula)

| Dataset | Species | Nodes | Edges | Effect size | Percentile | Top class |
|---------|---------|-------|-------|-------------|------------|-----------|
| Doubtful Sound | Bottlenose dolphin | 62 | 159 | **17.72σ** | 100th | Beescratch |
| Network_639 | Sociable weaver | 42 | 152 | **29.88σ** | 100th | Beescratch |
| Network_658 | Sociable weaver | 24 | 62 | **9.73σ** | 100th | True Grin ⭐ |
| Network_505 | Vampire bat | 21 | 124 | **5.76σ** | 100th | Grin + Beescratch |
| Network_1071 *(new)* | S. Resident killer whale | 57 | 1264 | **26.90σ** | 100th | True Grin 🆕 |

σ here is the distance of the observed network score from 100 label-permutation null runs. It is not a particle-physics significance and should not be compared with a 5σ discovery threshold. In these datasets the Grin and the Beescratch are usually different individuals; a True Grin is the exception. Removal in these analyses is simulated: it shows structural dependence in the observed network, not that an individual is irreplaceable.

### What the December 2026 tests show

A benchmark of the current formula (`python rc_any_network.py --benchmark`, 100 seeds, 21 synthetic and textbook networks, Dec 19) compared RC with its two ingredients on two removal outcomes: *local erosion* (drop in local efficiency of the remaining nodes, the anchor outcome) and *global loss* (drop in global efficiency, the hub outcome).

![RC against degree and triangle count](rc_benchmark_paired_differences.png)

| Outcome | RC vs degree | RC vs triangle count |
|---------|--------------|----------------------|
| Local-efficiency erosion | **+0.18**, RC wins 21/21 | **−0.12**, RC wins 0/21 |
| Global efficiency loss | **−0.24**, RC wins 0/21 | **+0.24**, RC wins 21/21 |

RC sits between its two ingredients and is not best at either outcome. In the planted-anchor test no measure put the planted anchor on top; RC's top node was the high-degree decoy 99% of the time. **Caveats:** synthetic and textbook networks only; the planted network is the script author's reading of the definition; no held-out test; no confidence intervals. On the ten sociable-weaver layers RC tracked triangle count and did not beat degree on local erosion. Not yet done: a node-level null on a real network that respects spatial position.

---

## 🆕 Southern Resident Killer Whales

> *Earlier-formula result, not re-run under the current formula. Not in a peer-reviewed paper.*
>
> *Data: Weiss et al. 2020, ASNR Network_1071.*

The Southern Resident killer whale network (57 individuals, 1,264 weighted associations, network density 0.7920) scores **26.90σ** above 100 null permutations — the second highest effect size in the entire validated dataset, behind only the sociable weavers at 29.88σ.

More significantly: the network contains a **True Grin** — a single individual simultaneously holding the highest betweenness centrality (0.0409) and the highest resonance score (0.4222) across all 57 nodes. This individual is connected to every other animal in the network.

The Southern Residents are at historic lows. In this network one individual is tied to every other animal. At a density of 0.79 almost everyone is tied to almost everyone, so a node that tops both measures is what the structure would be expected to produce; whether it plays the role of holding the pods together is not tested here.

This fits the density pattern seen in the validated datasets: True Grins appeared in the denser networks. That is five networks and has not been tested as a rule. At density 0.7920 this is the densest network so far.

| Metric | Value |
|--------|-------|
| Nodes | 57 |
| Edges | 1,264 |
| Density | 0.7920 |
| Network Resonance Score | 0.3377 |
| Effect size | **26.90σ** |
| Percentile | 100th |
| True Grin betweenness | 0.0409 |
| True Grin resonance | 0.4222 |
| True Grin connections | 56 of 56 (all) |

---

## Node Classes

**Grin** — The routing hub. High betweenness, lower neighborhood coherence. This is the individual betweenness centrality was built to find. Remove a Grin and paths get longer.

**Beescratch** — The quality anchor. High resonance score, low betweenness. Invisible to standard analysis. These individuals maintain the richest, most densely interconnected local neighborhoods in the network. They are not bridges — they are hubs of local cohesion.

**True Grin** — The rarest class. An individual that simultaneously maximizes both routing and local coherence. First confirmed: DBMREBK in sociable weaver Network_658 (simulated removal: +0.742 average path length, the largest single-node disruption across these datasets). Now confirmed in the Southern Resident killer whale network.

**What the analyses support:** Grins and Beescratches are different individuals in most of the networks tested, and a True Grin is the rare case where one individual holds both. Whether they are two roles or one continuum is still open: under the current formula RC tracks triangle count closely.

Field-standard terms: Grin = routing hub, Beescratch = quality anchor.

---

## Quick Start

```bash
git clone https://github.com/barbarajkeiser-MarsLoop/Resonance-Centrality.git
cd Resonance-Centrality
pip install networkx numpy scipy pandas matplotlib
```

**Any network (GraphML, edge list, or adjacency CSV):**

```bash
python rc_any_network.py --input your_network.graphml --out-dir out
```

This prints the top and bottom node for degree, strength, eigenvector, betweenness, closeness, clustering and RC, then runs the removal test and scores each measure against it.

**Benchmark:**

```bash
python rc_any_network.py --benchmark --seeds 100
```

Read the honesty notes at the top of `rc_any_network.py` before quoting any number. In particular, "triangles lost on removal" equals a node's triangle count by identity, so it is not an independent outcome.

---

## Data Sources

All validation datasets from the [Animal Social Network Repository (ASNR)](https://github.com/bansallab/asnr/tree/master/Networks), Bansal Lab.

- **Bottlenose dolphins:** Doubtful Sound, New Zealand (n=62)
- **Sociable weavers:** Networks 639 and 658 (n=42, n=24)
- **Vampire bats:** Cranbrook colony, Network_505 (n=21) — data courtesy Dr. Gerald Carter
- **Southern Resident killer whales:** Network_1071, Weiss et al. 2020 (n=57)

---

## Files in this repository

| File | What it is |
|------|-----------|
| `rc_any_network.py` | One script for any network; centralities, RC, removal test, `--benchmark` |
| `rc_griffon_pipeline.py` | Multi-layer, multi-season pipeline (residual RC under a location-sequence null; leave-one-out ranking). Work in progress, older copy |
| `Dolphin_Resonance.py` | Doubtful Sound dolphin analysis (earlier formula) |
| `code_asnr_grin_finder.py` | Grin / Beescratch finder (earlier formula) |
| `code_null_case_validation.py` | Label-permutation null (earlier formula) |
| `universal_resonance_tool.py` | Earlier general tool |
| `Network_505.graphml`, `Network_639.graphml.docx`, `Network_658.graphml.docx` | ASNR networks used in the earlier validation |
| `Resonance_Centrality_Visual.pdf`, `fragmentation_chart.html` | Figures |

Scripts named in earlier versions of this page (`resonance_centrality.py`, `bird_resonance_flycatcher.py`) are not in this repository.

---

## Citing This Work

```bibtex
@misc{keiser2026resonance,
  title  = {Resonance Centrality: A Composite Metric for Two Distinct Classes
            of Structural Importance in Animal Social Networks},
  author = {Keiser, Barbara J},
  year   = {2026},
  doi    = {10.5281/zenodo.19009606},
  url    = {https://doi.org/10.5281/zenodo.19009606},
  note   = {Preprint. Not under peer review. Formula and validation have changed since the first version; see this README.}
}
```

DOI badge for your own docs:
```markdown
[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.19009606.svg)](https://doi.org/10.5281/zenodo.19009606)
```

---

## Acknowledgments

Methodological feedback: **Dr. Damien Farine** (Australian National University).  
Abstract quote (with permission): **Dr. Hal Whitehead** (Dalhousie University).  
Vampire bat data: **Dr. Gerald Carter** (Princeton University).  
Data infrastructure: **ASNR / Bansallab GitHub**.

AI disclosure: portions of analysis and writing were developed in collaboration with Claude (Anthropic) and Grok (xAI), used as reasoning and coding partners. All scientific decisions, interpretations, and validation were made by the human author.

---

## License

MIT — see [LICENSE](LICENSE). Data from ASNR is used under its original terms.

---

*Barbara J. Keiser — Independent Researcher*  
*Gravois Mills, Missouri*  
*barbara.j.keiser@gmail.com*
