RESONANCE CENTRALITY (RC)🐬🐦🦇🐋✨

A composite metric revealing two structurally distinct classes of important individuals in animal social networks
    

Betweenness centrality has been the standard lens for animal network analysis for two decades — but it only sees half the picture. It finds the routing hub. It misses the quality anchor.
Resonance Centrality is an attempt to score both.
Grins → routing hubs that keep everyone connected (high betweenness)
Beescratches → quality anchors that build the richest local neighborhoods (invisible to betweenness)
True Grins → rare super-nodes dominating both roles simultaneously
Under the earlier formula (below), five datasets spanning four species scored at the 100th percentile against 100 null permutations, with effect sizes from 5.76σ to 29.88σ. These numbers have not been re-run under the current formula. A permutation null is a simple one; a location-respecting null is still to do. See What the December 2026 tests show and the new current-formula table below.
Status (Dec 2026): exploratory method, not under peer review. Journals have declined an earlier version. Edits to this page remove claims I could not support and keep earlier-formula results labeled as such.
Preprint: 10.5281/zenodo.19009606

The Species
<table>
<tr>
<td align="center" width="25%">
<img src="https://en.wikipedia.org/wiki/Special:FilePath/Bottlenose_dolphin_with_young.JPG" width="180" alt="Bottlenose dolphin"/><br>
<b>Bottlenose dolphin</b><br>
<i>Tursiops truncatus</i><br>
Doubtful Sound, NZ<br>
Earlier: 17.72σ · Beescratch
</td>
<td align="center" width="25%">
<img src="https://en.wikipedia.org/wiki/Special:FilePath/Philetairus_socius_(Etosha,_2013).jpg" width="180" alt="Sociable weaver"/><br>
<b>Sociable weaver</b><br>
<i>Philetairus socius</i><br>
Kalahari, South Africa<br>
Earlier: 29.88σ · Beescratch / True Grin ⭐
</td>
<td align="center" width="25%">
<img src="https://en.wikipedia.org/wiki/Special:FilePath/Common_vampire_bat,_Desmodus_rotundus.jpg" width="180" alt="Vampire bat"/><br>
<b>Vampire bat</b><br>
<i>Desmodus rotundus</i><br>
Cranbrook colony<br>
Earlier: 5.76σ · Grin + Beescratch
</td>
<td align="center" width="25%">
<img src="https://upload.wikimedia.org/wikipedia/commons/3/37/Killerwhales_jumping.jpg" width="180" alt="Southern Resident killer whale"/><br>
<b>Killer whale</b><br>
<i>Orcinus orca</i><br>
Southern Residents<br>
Earlier: 26.90σ · True Grin 🆕
</td>
</tr>
</table>


<sub>σ values under the species names are from the earlier formula and have not been re-run under the current formula.</sub>

The Formula
Current (locked Oct 22, 2026):
RC = (0.6 × degree) + (0.5 × high-degree triangles)

Component
What it measures
Weight
Degree
Raw number of ties: how socially connected?
0.6
High-degree triangles
Triangles that touch a neighbor of degree ≥ 4: how interwoven is the local circle?
0.5

The weights come from a grid search against a planted-anchor test. They are empirical, not derived. Betweenness is no longer part of RC; the routing hub is defined by betweenness on its own, so the two roles stay independent definitions.
Earlier formula (v1 to v9). This is the one behind every σ value on this page:
RC = (Rhythm × 0.4) + (Coherence × 0.4) + (Bridging × 0.2)

Component
What it measures
Weight
Rhythm
Normalized degree centrality: how socially connected?
0.4
Coherence
Neighborhood density: how rich and interwoven is their circle?
0.4
Bridging
Normalized betweenness: how much does the network route through them?
0.2

Why it changed: in a planted-anchor test the earlier formula recovered the anchor 0.41 of the time, then 0.00 once peripheral triangles appeared, because a low-degree node with clustering 1.0 gets a large boost from the clustering term.
Implementation note: betweenness (the hub measure) must be computed with weight='weight'. NetworkX's default (unweighted) gives structurally incorrect results on weighted networks.

Validation (earlier formula)
Dataset
Species
Nodes
Edges
Effect size
Percentile
Top class
Doubtful Sound
Bottlenose dolphin
62
159
17.72σ
100th
Beescratch
Network_639
Sociable weaver
42
152
29.88σ
100th
Beescratch
Network_658
Sociable weaver
24
62
9.73σ
100th
True Grin ⭐
Network_505
Vampire bat
21
124
5.76σ
100th
Grin + Beescratch
Network_1071 (new)
S. Resident killer whale
57
1264
26.90σ
100th
True Grin 🆕

σ here is the distance of the observed network score from 100 label-permutation null runs. It is not a particle-physics significance and should not be compared with a 5σ discovery threshold. In these datasets the Grin and the Beescratch are usually different individuals; a True Grin is the exception. Removal in these analyses is simulated: it shows structural dependence in the observed network, not that an individual is irreplaceable.
Current-formula runs (Dec 20–21 2026, rc_any_network.py)
Dataset
Species
N / E / dens.
RC top
Local-erosion top
Global-loss top
Roles
RC ρ (local erosion)
Network_340
Bottlenose dolphin
62 / 159 / 0.084
15
46
52
Split
+0.63
Network_639
Sociable weaver
42 / 152 / 0.177
REMWHEG
BKMYEBK
BKMVILB
Split
+0.54
Network_658
Sociable weaver
24 / 62 / 0.225
DBMREBK
DBMREBK
DBMORDB
Split
+0.90
Network_505
Vampire bat
21 / 72 / 0.343
countess
countess
mya
Split
+0.95
Network_357–359
Hyena (Holekamp)
~35–36 / ~500–585 / ~0.86–0.93
high-degree cluster
same
same (≈0)
Dual (dense)
+0.99+
Network_1002
Baboon (Franz)
16 / 118 / 0.983
nearly all tied
nearly all
nearly all
Dual (almost complete)
+1.00
Network_1071
S. Resident killer whale
57 / 1264 / 0.792
0.045… / 0.042… / 0.009… (tied)
same three
nearly all (≈0)
Dual (dense)
+0.990

On the sparser networks (dolphin, weavers, bat) roles split. On the dense hyena, baboon, and Southern Resident killer whale networks removal effects collapse and the two roles are no longer distinguishable. Full CSVs from these runs are available on request.
What the December 2026 tests show
A benchmark of the current formula (python rc_any_network.py --benchmark, 100 seeds, 21 synthetic and textbook networks, Dec 19) compared RC with its two ingredients on two removal outcomes: local erosion (drop in local efficiency of the remaining nodes, the anchor outcome) and global loss (drop in global efficiency, the hub outcome).

Outcome
RC vs degree
RC vs triangle count
Local-efficiency erosion
+0.18, RC wins 21/21
−0.12, RC wins 0/21
Global efficiency loss
−0.24, RC wins 0/21
+0.24, RC wins 21/21

RC sits between its two ingredients and is not best at either outcome. In the planted-anchor test no measure put the planted anchor on top; RC's top node was the high-degree decoy 99% of the time. Caveats: synthetic and textbook networks only; the planted network is the script author's reading of the definition; no held-out test; no confidence intervals. On the ten sociable-weaver layers RC tracked triangle count and did not beat degree on local erosion. Not yet done: a node-level null on a real network that respects spatial position.

🆕 Southern Resident Killer Whales
Earlier-formula result (26.90σ) has not been re-run as a null under the current formula. Current-formula structural results are below. Not in a peer-reviewed paper.
Data: Weiss et al. 2020, ASNR Network_1071 (full weighted GraphML, N=57, E=1,264, density 0.792).
Under the current formula (locked Oct 22 2026), run Dec 21 2026 with rc_any_network.py:
RC top nodes (tied): 0.045248869, 0.041860465, 0.00921659 (RC = 637.6)
These same three nodes also top local-efficiency erosion and local-clustering erosion.
Global-efficiency loss is essentially zero for almost every node (dense network; removing any single node barely changes global paths).
Roles: dual (same nodes top both local outcomes; global loss does not differentiate).
RC Spearman ρ vs local-efficiency erosion: +0.990.
This matches the density pattern already seen in the hyena and baboon networks: at density ~0.79 the two roles collapse. The earlier-formula “True Grin” (one node topping both betweenness and the old RC) is a different claim and has not been re-tested under the current formula.
Metric (current formula, full network)
Value
Nodes
57
Edges
1,264
Density
0.792
RC top (tied)
0.045… / 0.042… / 0.009… (637.6)
Local-erosion top
same three
Global-loss
≈0 for nearly all nodes
RC ρ (local erosion)
+0.990
Roles
Dual (dense)

Earlier-formula numbers (for reference only): 26.90σ above 100 nulls; one individual held highest betweenness (0.0409) and highest old resonance (0.4222) and was connected to every other animal. Those figures have not been recomputed under the locked formula.

Node Classes
Grin — The routing hub. High betweenness, lower neighborhood coherence. This is the individual betweenness centrality was built to find. Remove a Grin and paths get longer.
Beescratch — The quality anchor. High resonance score, low betweenness. Invisible to standard analysis. These individuals maintain the richest, most densely interconnected local neighborhoods in the network. They are not bridges — they are hubs of local cohesion.
True Grin — The rarest class. An individual that simultaneously maximizes both routing and local coherence. First confirmed: DBMREBK in sociable weaver Network_658 (simulated removal: +0.742 average path length, the largest single-node disruption across these datasets). Now confirmed in the Southern Resident killer whale network (earlier formula).
What the analyses support: Grins and Beescratches are different individuals in most of the sparser networks tested, and a True Grin is the rare case where one individual holds both. Whether they are two roles or one continuum is still open: under the current formula RC tracks triangle count closely. In dense networks the distinction collapses.
Field-standard terms: Grin = routing hub, Beescratch = quality anchor.

Quick Start
git clone https://github.com/barbarajkeiser-MarsLoop/Resonance-Centrality.git
cd Resonance-Centrality
pip install networkx numpy scipy pandas matplotlib
Any network (GraphML, edge list, or adjacency CSV):
python rc_any_network.py --input your_network.graphml --out-dir out
This prints the top and bottom node for degree, strength, eigenvector, betweenness, closeness, clustering and RC, then runs the removal test and scores each measure against it.
Benchmark:
python rc_any_network.py --benchmark --seeds 100
Read the honesty notes at the top of rc_any_network.py before quoting any number. In particular, "triangles lost on removal" equals a node's triangle count by identity, so it is not an independent outcome.

Data Sources
All validation datasets from the Animal Social Network Repository (ASNR), Bansal Lab.
Bottlenose dolphins: Doubtful Sound, New Zealand (n=62) — Network_340
Sociable weavers: Networks 639 and 658 (n=42, n=24)
Vampire bats: Cranbrook colony, Network_505 (n=21) — data courtesy Dr. Gerald Carter
Southern Resident killer whales: Network_1071, Weiss et al. 2020 (n=57)
Hyenas (Holekamp): Networks 357–359
Baboons (Franz): Network_1002 (and related)

Files in this repository
File
What it is
rc_any_network.py
One script for any network; centralities, RC, removal test, --benchmark
rc_griffon_pipeline.py
Multi-layer, multi-season pipeline (residual RC under a location-sequence null; leave-one-out ranking). Work in progress, older copy
Dolphin_Resonance.py
Doubtful Sound dolphin analysis (earlier formula)
code_asnr_grin_finder.py
Grin / Beescratch finder (earlier formula)
code_null_case_validation.py
Label-permutation null (earlier formula)
universal_resonance_tool.py
Earlier general tool
Network_505.graphml, Network_639.graphml.docx, Network_658.graphml.docx
ASNR networks used in the earlier validation
Network_340.graphml
Doubtful Sound dolphins (added)
Resonance_Centrality_Visual.pdf, fragmentation_chart.html
Figures

Scripts named in earlier versions of this page (resonance_centrality.py, bird_resonance_flycatcher.py) are not in this repository.

Citing This Work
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


Acknowledgments
Methodological feedback: Dr. Damien Farine (Australian National University).
Abstract quote (with permission): Dr. Hal Whitehead (Dalhousie University).
Vampire bat data: Dr. Gerald Carter (Princeton University).
Data infrastructure: ASNR / Bansallab GitHub.
AI disclosure: portions of analysis and writing were developed in collaboration with Claude (Anthropic) and Grok (xAI), used as reasoning and coding partners. All scientific decisions, interpretations, and validation were made by the human author.

License
MIT — see LICENSE. Data from ASNR is used under its original terms.

Barbara J. Keiser — Independent Researcher
Gravois Mills, Missouri
barbara.j.keiser@gmail.com
