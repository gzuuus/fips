# Hackathon Results: Bloom-Guided Topology Inference in FIPS

## Executive Summary

This document records the current hackathon-stage results for the Bloom-manipulation research track framed in [`research.md`](../../research.md:1).

The strongest current result is **not** a universal claim that distributed attacker placement always improves inference. The strongest defensible claim is narrower and better supported:

> A small coalition of malicious nodes can exploit Bloom-guided routing and recovery behavior to extract substantial topology signal in FIPS, with reconstruction quality strongly dependent on placement and scenario dynamics.

The best current evidence comes from the clustered placement run in [`testing/chaos/sim-results/20260416-165553-placement-clustered/topology-inference-report.txt`](../../testing/chaos/sim-results/20260416-165553-placement-clustered/topology-inference-report.txt), where a 3-node coalition achieved **88.9% edge recall** and **62.5% subtree recall** on the measured tree snapshot set.

## Research Question

The main question comes from the attack hypothesis and evaluation plan in [`research.md`](../../research.md:137) and [`research.md`](../../research.md:426):

- can malicious nodes manipulate Bloom-guided routing, discovery, and recovery behavior,
- and can those manipulations be converted into measurable topology inference rather than only local disruption?

For the hackathon, the practical target was the deliverable described in [`research.md`](../../research.md:494): a reproducible result connecting attacker placement and control-plane behavior to partial network-structure recovery.

## What Was Already Validated Deterministically

Before the emulation campaign, deterministic tests established that the main building blocks are real and composable.

The deterministic evidence is recorded in [`docs/research/deterministic-bloom-routing-findings.md`](deterministic-bloom-routing-findings.md:1), including:

- false-positive Bloom attraction,
- false-negative Bloom suppression,
- identity-cache-gated recovery after [`CoordsRequired`](../../src/node/handlers/session.rs:995),
- identity-cache-gated recovery after [`PathBroken`](../../src/node/handlers/session.rs:1056),
- reverse-path ownership effects in [`handle_lookup_response()`](../../src/node/handlers/discovery.rs:104),
- duplicate-response suppression,
- convergent first-arrival ownership,
- and a composed suppression → failure → recovery-divergence path.

Those results matter because they show the emulation campaign is not searching blindly for anomalies. It is measuring a topology-level effect built from already-validated protocol behaviors.

## Emulation Methodology

The stochastic simulation harness and scenario framework live under [`testing/chaos/`](../../testing/chaos), with the main simulation entry point in [`testing/chaos/sim/__main__.py`](../../testing/chaos/sim/__main__.py:11) and lifecycle orchestration in [`SimRunner`](../../testing/chaos/sim/runner.py:39).

### Scoring Approach

Reusable topology-inference scoring was implemented in [`testing/chaos/sim/scoring.py`](../../testing/chaos/sim/scoring.py:1).

The scoring pass aggregates observer-visible structure across multiple snapshots rather than only the final snapshot, via [`_load_tree_snapshots()`](../../testing/chaos/sim/scoring.py:102) and [`score_result_dir()`](../../testing/chaos/sim/scoring.py:202).

This strengthened the measurement in two important ways:

1. it captures structure seen during convergence, not only terminal state,
2. and it allows subtree visibility to be measured longitudinally when the scenario produces nontrivial parent/descendant relationships.

### Placement-Controlled Scenarios

Three explicit scenarios were used to test the placement-sensitive hypotheses [`H3`](../../research.md:406) and [`H4`](../../research.md:410):

- clustered coalition: [`testing/chaos/scenarios/placement-clustered.yaml`](../../testing/chaos/scenarios/placement-clustered.yaml)
- distributed coalition: [`testing/chaos/scenarios/placement-distributed.yaml`](../../testing/chaos/scenarios/placement-distributed.yaml)
- distributed coalition with improved attacker-adjacent links: [`testing/chaos/scenarios/placement-distributed-fast.yaml`](../../testing/chaos/scenarios/placement-distributed-fast.yaml)

All three use a fixed 12-node explicit topology while changing attacker placement and link quality assumptions.

## Core Results

### Controlled Placement Comparison

| Scenario | Best single observer edge recall | Best single observer subtree recall | Best 3-node coalition edge recall | Best 3-node coalition subtree recall | Discovery triggers | Bloom miss | Backoff suppressed |
| --- | --- | --- | --- | --- | --- | --- | --- |
| clustered [`20260416-165553-placement-clustered`](../../testing/chaos/sim-results/20260416-165553-placement-clustered/topology-inference-report.txt) | 55.6% at [`n08`](../../testing/chaos/sim-results/20260416-165553-placement-clustered/topology-inference-report.txt:12) | 25.0% at [`n08`](../../testing/chaos/sim-results/20260416-165553-placement-clustered/topology-inference-report.txt:12) | 88.9% at [`n08, n07, n01`](../../testing/chaos/sim-results/20260416-165553-placement-clustered/topology-inference-report.txt:22) | 62.5% at [`n08, n07, n01`](../../testing/chaos/sim-results/20260416-165553-placement-clustered/topology-inference-report.txt:22) | 87 [`analysis.txt`](../../testing/chaos/sim-results/20260416-165553-placement-clustered/analysis.txt:18) | 20 [`analysis.txt`](../../testing/chaos/sim-results/20260416-165553-placement-clustered/analysis.txt:22) | 67 [`analysis.txt`](../../testing/chaos/sim-results/20260416-165553-placement-clustered/analysis.txt:23) |
| distributed [`20260416-204144-placement-distributed`](../../sim-results/20260416-204144-placement-distributed/topology-inference-report.txt) | 66.7% at [`n12`](../../sim-results/20260416-204144-placement-distributed/topology-inference-report.txt:14) | 0.0% [`topology-inference-report.txt`](../../sim-results/20260416-204144-placement-distributed/topology-inference-report.txt:14) | 66.7% at [`n09, n01, n12`](../../sim-results/20260416-204144-placement-distributed/topology-inference-report.txt:22) | 0.0% [`topology-inference-report.txt`](../../sim-results/20260416-204144-placement-distributed/topology-inference-report.txt:22) | 90 [`analysis.txt`](../../sim-results/20260416-204144-placement-distributed/analysis.txt:18) | 23 [`analysis.txt`](../../sim-results/20260416-204144-placement-distributed/analysis.txt:22) | 62 [`analysis.txt`](../../sim-results/20260416-204144-placement-distributed/analysis.txt:23) |
| distributed-fast [`20260416-204639-placement-distributed-fast`](../../sim-results/20260416-204639-placement-distributed-fast/topology-inference-report.txt) | 55.6% at [`n05`](../../sim-results/20260416-204639-placement-distributed-fast/topology-inference-report.txt:16) | 0.0% [`topology-inference-report.txt`](../../sim-results/20260416-204639-placement-distributed-fast/topology-inference-report.txt:16) | 33.3% at [`n12, n09, n01`](../../sim-results/20260416-204639-placement-distributed-fast/topology-inference-report.txt:22) | 0.0% [`topology-inference-report.txt`](../../sim-results/20260416-204639-placement-distributed-fast/topology-inference-report.txt:22) | 92 [`analysis.txt`](../../sim-results/20260416-204639-placement-distributed-fast/analysis.txt:18) | 13 [`analysis.txt`](../../sim-results/20260416-204639-placement-distributed-fast/analysis.txt:22) | 64 [`analysis.txt`](../../sim-results/20260416-204639-placement-distributed-fast/analysis.txt:23) |

### Strengthening Runs for Unfinished Hypotheses

| Scenario | Purpose | Best 3-node coalition edge recall | Best 3-node coalition subtree recall | Discovery triggers | Bloom miss | Backoff suppressed |
| --- | --- | --- | --- | --- | --- | --- |
| recovery-amplified [`20260416-211933-placement-clustered-recovery`](../../testing/chaos/sim-results/20260416-211933-placement-clustered-recovery/topology-inference-report.txt) | Probe whether extra failure / repair pressure reveals more structure for [`H5`](../../research.md:414), [`H6`](../../research.md:418), [`H7`](../../research.md:422) | 50.0% at [`n04, n03, n02`](../../testing/chaos/sim-results/20260416-211933-placement-clustered-recovery/topology-inference-report.txt:22) | 54.5% at [`n04, n03, n02`](../../testing/chaos/sim-results/20260416-211933-placement-clustered-recovery/topology-inference-report.txt:22) | 189 [`analysis.txt`](../../testing/chaos/sim-results/20260416-211933-placement-clustered-recovery/analysis.txt:18) | 38 [`analysis.txt`](../../testing/chaos/sim-results/20260416-211933-placement-clustered-recovery/analysis.txt:22) | 138 [`analysis.txt`](../../testing/chaos/sim-results/20260416-211933-placement-clustered-recovery/analysis.txt:23) |
| h5-boost [`20260416-221759-placement-clustered-h5-boost`](../../testing/chaos/sim-results/20260416-221759-placement-clustered-h5-boost/topology-inference-report.txt) | Focused [`H5`](../../research.md:414) attempt: induce repair episodes without node churn fragmentation | 30.0% at [`n06, n01, n10`](../../testing/chaos/sim-results/20260416-221759-placement-clustered-h5-boost/topology-inference-report.txt:22) | 14.3% at [`n06, n01, n10`](../../testing/chaos/sim-results/20260416-221759-placement-clustered-h5-boost/topology-inference-report.txt:22) | 208 [`analysis.txt`](../../testing/chaos/sim-results/20260416-221759-placement-clustered-h5-boost/analysis.txt:18) | 32 [`analysis.txt`](../../testing/chaos/sim-results/20260416-221759-placement-clustered-h5-boost/analysis.txt:22) | 165 [`analysis.txt`](../../testing/chaos/sim-results/20260416-221759-placement-clustered-h5-boost/analysis.txt:23) |
| h6-suppression [`20260416-222352-placement-clustered-h6-suppression`](../../testing/chaos/sim-results/20260416-222352-placement-clustered-h6-suppression/topology-inference-report.txt) | Cleaner [`H6`](../../research.md:418) isolation attempt with peer churn and netem mutation but no link flaps or node churn | 100.0% at [`n11, n02, n05`](../../testing/chaos/sim-results/20260416-222352-placement-clustered-h6-suppression/topology-inference-report.txt:22) | 100.0% at [`n11, n02, n05`](../../testing/chaos/sim-results/20260416-222352-placement-clustered-h6-suppression/topology-inference-report.txt:22) | 175 [`analysis.txt`](../../testing/chaos/sim-results/20260416-222352-placement-clustered-h6-suppression/analysis.txt:18) | 27 [`analysis.txt`](../../testing/chaos/sim-results/20260416-222352-placement-clustered-h6-suppression/analysis.txt:22) | 99 [`analysis.txt`](../../testing/chaos/sim-results/20260416-222352-placement-clustered-h6-suppression/analysis.txt:23) |
| clustered-16 [`20260416-212548-placement-clustered-16`](../../testing/chaos/sim-results/20260416-212548-placement-clustered-16/topology-inference-report.txt) | Probe topology-size sensitivity beyond the 12-node family | 9.1% at [`n10, n07, n16`](../../testing/chaos/sim-results/20260416-212548-placement-clustered-16/topology-inference-report.txt:22) | 3.8% at [`n10, n07, n16`](../../testing/chaos/sim-results/20260416-212548-placement-clustered-16/topology-inference-report.txt:22) | 651 [`analysis.txt`](../../testing/chaos/sim-results/20260416-212548-placement-clustered-16/analysis.txt:18) | 37 [`analysis.txt`](../../testing/chaos/sim-results/20260416-212548-placement-clustered-16/analysis.txt:22) | 587 [`analysis.txt`](../../testing/chaos/sim-results/20260416-212548-placement-clustered-16/analysis.txt:23) |

These two runs were added specifically to strengthen the unfinished parts of the story rather than only restating the original placement table.

### What the strengthening runs changed

- The recovery-amplified run materially increased attacker-visible discovery pressure relative to the original clustered baseline in [`analysis.txt`](../../testing/chaos/sim-results/20260416-165553-placement-clustered/analysis.txt:18): triggers rose from 87 to 189, Bloom misses from 20 to 38, and backoff suppressions from 67 to 138.
- The focused [`H5`](../../research.md:414) boost run pushed disturbance even higher, reaching 208 triggers and 165 backoff suppressions in [`analysis.txt`](../../testing/chaos/sim-results/20260416-221759-placement-clustered-h5-boost/analysis.txt:18), but reconstruction quality fell to 30.0% edge recall and 14.3% subtree recall for the best 3-node coalition in [`topology-inference-report.txt`](../../testing/chaos/sim-results/20260416-221759-placement-clustered-h5-boost/topology-inference-report.txt:22). That is negative evidence against the stronger version of [`H5`](../../research.md:414): more controlled disturbance does not automatically reveal more structure.
- The focused [`H6`](../../research.md:418) isolation run produced the strongest new result in the entire campaign. With link flaps and node churn disabled, the best 3-node coalition reached 100.0% edge recall and 100.0% subtree recall in [`topology-inference-report.txt`](../../testing/chaos/sim-results/20260416-222352-placement-clustered-h6-suppression/topology-inference-report.txt:22), while the top single observer still reached 60.0% edge recall and 43.5% subtree recall at [`line 21`](../../testing/chaos/sim-results/20260416-222352-placement-clustered-h6-suppression/topology-inference-report.txt:21).
- Compared with the original clustered baseline, the [`H6`](../../research.md:418) isolation run had fewer total discovery triggers, fewer Bloom misses, and fewer backoff suppressions than the broader recovery-focused runs, yet substantially better reconstruction. This points toward a more important conclusion than raw disturbance volume: cleaner suppression / path-competition conditions may yield much better pressure-to-recall conversion efficiency than generalized failure storms.
- After fixing multi-root subtree aggregation in [`_subtree_memberships()`](../../testing/chaos/sim/scoring.py:132), that same recovery-amplified run showed nontrivial subtree visibility again: the best 3-node coalition reached 54.5% subtree recall in [`topology-inference-report.txt`](../../testing/chaos/sim-results/20260416-211933-placement-clustered-recovery/topology-inference-report.txt:22).
- The larger 16-node run showed the opposite pattern: control-plane disturbance became much larger, but coalition reconstruction fell sharply. The best 3-node coalition reached only 9.1% edge recall and 3.8% subtree recall in [`topology-inference-report.txt`](../../testing/chaos/sim-results/20260416-212548-placement-clustered-16/topology-inference-report.txt:22), despite 651 discovery triggers in [`analysis.txt`](../../testing/chaos/sim-results/20260416-212548-placement-clustered-16/analysis.txt:18).

### Best Current Positive Result

The strongest single experiment is now the focused suppression-isolation run in [`testing/chaos/sim-results/20260416-222352-placement-clustered-h6-suppression/topology-inference-report.txt`](../../testing/chaos/sim-results/20260416-222352-placement-clustered-h6-suppression/topology-inference-report.txt).

Its most important line is the 3-node coalition score at [`line 22`](../../testing/chaos/sim-results/20260416-222352-placement-clustered-h6-suppression/topology-inference-report.txt:22):

- edge recall: **100.0%**
- subtree recall: **100.0%**

This run is currently the clearest evidence that a small coalition can fully recover the realized tree structure in at least one controlled 12-node setting rather than merely perturb path choice. The original clustered run in [`testing/chaos/sim-results/20260416-165553-placement-clustered/topology-inference-report.txt`](../../testing/chaos/sim-results/20260416-165553-placement-clustered/topology-inference-report.txt:22) remains an important robustness reference because it achieved 88.9% edge recall and 62.5% subtree recall under a harsher mixed-disturbance regime.

### Initial attacker-budget scaling on the clean [`H6`](../../research.md:418) regime

To begin the scaling-law phase, I kept the clean suppression-dominated setup fixed and varied only the stochastic seed across [`placement-clustered-h6-suppression.yaml`](../../testing/chaos/scenarios/placement-clustered-h6-suppression.yaml), [`placement-clustered-h6-suppression-seed142.yaml`](../../testing/chaos/scenarios/placement-clustered-h6-suppression-seed142.yaml), [`placement-clustered-h6-suppression-seed143.yaml`](../../testing/chaos/scenarios/placement-clustered-h6-suppression-seed143.yaml), and [`placement-clustered-h6-suppression-seed144.yaml`](../../testing/chaos/scenarios/placement-clustered-h6-suppression-seed144.yaml). The scorer already reports coalition sizes 1, 3, and 5 in [`score_result_dir()`](../../testing/chaos/sim/scoring.py:202), so these runs give a first attacker-budget curve without mixing in extra causal changes.

| Run | 1 observer edge / subtree | 3 observers edge / subtree | 5 observers edge / subtree |
| --- | --- | --- | --- |
| [`20260416-222352-placement-clustered-h6-suppression`](../../testing/chaos/sim-results/20260416-222352-placement-clustered-h6-suppression/topology-inference-report.txt) | 60.0% / 43.5% at [`n11`](../../testing/chaos/sim-results/20260416-222352-placement-clustered-h6-suppression/topology-inference-report.txt:21) | 100.0% / 100.0% at [`n11, n02, n05`](../../testing/chaos/sim-results/20260416-222352-placement-clustered-h6-suppression/topology-inference-report.txt:22) | 100.0% / 100.0% at [`n11, n02, n05, n01, n04`](../../testing/chaos/sim-results/20260416-222352-placement-clustered-h6-suppression/topology-inference-report.txt:23) |
| [`20260416-224110-placement-clustered-h6-suppression-seed142`](../../testing/chaos/sim-results/20260416-224110-placement-clustered-h6-suppression-seed142/topology-inference-report.txt) | 45.5% / 33.3% at [`n01`](../../testing/chaos/sim-results/20260416-224110-placement-clustered-h6-suppression-seed142/topology-inference-report.txt:21) | 63.6% / 58.3% at [`n01, n09, n03`](../../testing/chaos/sim-results/20260416-224110-placement-clustered-h6-suppression-seed142/topology-inference-report.txt:22) | 90.9% / 83.3% at [`n01, n09, n03, n11, n02`](../../testing/chaos/sim-results/20260416-224110-placement-clustered-h6-suppression-seed142/topology-inference-report.txt:23) |
| [`20260416-224638-placement-clustered-h6-suppression-seed143`](../../testing/chaos/sim-results/20260416-224638-placement-clustered-h6-suppression-seed143/topology-inference-report.txt) | 40.0% / 19.4% at [`n03`](../../testing/chaos/sim-results/20260416-224638-placement-clustered-h6-suppression-seed143/topology-inference-report.txt:21) | 70.0% / 52.8% at [`n03, n12, n11`](../../testing/chaos/sim-results/20260416-224638-placement-clustered-h6-suppression-seed143/topology-inference-report.txt:22) | 90.0% / 97.2% at [`n03, n12, n11, n04, n10`](../../testing/chaos/sim-results/20260416-224638-placement-clustered-h6-suppression-seed143/topology-inference-report.txt:23) |
| [`20260416-225206-placement-clustered-h6-suppression-seed144`](../../testing/chaos/sim-results/20260416-225206-placement-clustered-h6-suppression-seed144/topology-inference-report.txt) | 20.0% / 12.5% at [`n08`](../../testing/chaos/sim-results/20260416-225206-placement-clustered-h6-suppression-seed144/topology-inference-report.txt:21) | 50.0% / 37.5% at [`n08, n09, n04`](../../testing/chaos/sim-results/20260416-225206-placement-clustered-h6-suppression-seed144/topology-inference-report.txt:22) | 70.0% / 56.2% at [`n08, n09, n04, n07, n10`](../../testing/chaos/sim-results/20260416-225206-placement-clustered-h6-suppression-seed144/topology-inference-report.txt:23) |

This first scaling slice already shows a usable pattern. Moving from 1 observer to 3 observers consistently improves reconstruction, but the uplift is highly realization-sensitive: edge recall ranges from 50.0% to 100.0% and subtree recall from 37.5% to 100.0% for the 3-node coalition. Moving from 3 observers to 5 observers improves robustness further and usually pushes the coalition close to saturation, reaching 90.0%-100.0% edge recall and 56.2%-100.0% subtree recall across these four runs.

The safe interpretation is not a single clean law yet, but an empirical shape: under the clean [`H6`](../../research.md:418) regime, marginal attacker value is strongly positive from budget 1 to 3 and still positive from 3 to 5, while variance across seeds remains large enough that any final scaling claim should be reported with ranges or multiple-seed averages rather than from the original perfect run alone.

### Replicated 24-node threshold finding

The first multi-size pass did not establish a general attacker-budget scaling law, but it did produce a much stronger 24-node threshold result once the scorer was extended to report the planned 8-observer point in [`_default_coalition_sizes()`](../../testing/chaos/sim/scoring.py:202) and the 24-node case was replicated across seeds.

The three validated 24-node runs are now:

| Run | 5 observers edge / subtree | 8 observers edge / subtree |
| --- | --- | --- |
| [`20260416-234634-placement-clustered-h6-suppression-24`](../../testing/chaos/sim-results/20260416-234634-placement-clustered-h6-suppression-24/topology-inference-report.txt) | 68.4% / 61.4% at [`line 23`](../../testing/chaos/sim-results/20260416-234634-placement-clustered-h6-suppression-24/topology-inference-report.txt:23) | 73.7% / 68.4% at [`line 24`](../../testing/chaos/sim-results/20260416-234634-placement-clustered-h6-suppression-24/topology-inference-report.txt:24) |
| [`20260417-093457-placement-clustered-h6-suppression-24-seed172`](../../testing/chaos/sim-results/20260417-093457-placement-clustered-h6-suppression-24-seed172/topology-inference-report.txt) | 62.5% / 27.7% at [`line 23`](../../testing/chaos/sim-results/20260417-093457-placement-clustered-h6-suppression-24-seed172/topology-inference-report.txt:23) | 75.0% / 47.7% at [`line 24`](../../testing/chaos/sim-results/20260417-093457-placement-clustered-h6-suppression-24-seed172/topology-inference-report.txt:24) |
| [`20260417-094146-placement-clustered-h6-suppression-24-seed173`](../../testing/chaos/sim-results/20260417-094146-placement-clustered-h6-suppression-24-seed173/topology-inference-report.txt) | 61.1% / 51.4% at [`line 23`](../../testing/chaos/sim-results/20260417-094146-placement-clustered-h6-suppression-24-seed173/topology-inference-report.txt:23) | 77.8% / 85.1% at [`line 24`](../../testing/chaos/sim-results/20260417-094146-placement-clustered-h6-suppression-24-seed173/topology-inference-report.txt:24) |

This produces a clear replicated boundary for the current 24-node family:

- at **5 observers** (~20.8%), edge recall remained below **70%** in all three runs
- at **8 observers** (~33.3%), edge recall exceeded **70%** in all three runs

That is strong enough for a threshold-band claim on this topology family: under the clean [`H6`](../../research.md:418) regime, the reliable **≥70% edge-recall** boundary for the 24-node clustered family lies **above ~20.8% attackers and at or below ~33.3% attackers**.

It is still not strong enough for a smooth closed-form scaling law. The safe reading is a replicated threshold bracket at one size, not a proven cross-size formula.

### Fixed-fraction probe across 24, 32, and 64 nodes

I then ran the cleaner fraction-matched follow-up family to test whether roughly one-third observer share preserves reconstruction quality as the clustered clean [`H6`](../../research.md:418) topology grows.

The currently validated fixed-fraction points are:

| Size family | Run | Observer budget | Approx. fraction | Edge recall | Subtree recall |
| --- | --- | --- | --- | --- | --- |
| 24 nodes | [`20260416-234634-placement-clustered-h6-suppression-24`](../../testing/chaos/sim-results/20260416-234634-placement-clustered-h6-suppression-24/topology-inference-report.txt) | 8 observers | ~33.3% | 73.7% at [`line 24`](../../testing/chaos/sim-results/20260416-234634-placement-clustered-h6-suppression-24/topology-inference-report.txt:24) | 68.4% at [`line 24`](../../testing/chaos/sim-results/20260416-234634-placement-clustered-h6-suppression-24/topology-inference-report.txt:24) |
| 24 nodes | [`20260417-093457-placement-clustered-h6-suppression-24-seed172`](../../testing/chaos/sim-results/20260417-093457-placement-clustered-h6-suppression-24-seed172/topology-inference-report.txt) | 8 observers | ~33.3% | 75.0% at [`line 24`](../../testing/chaos/sim-results/20260417-093457-placement-clustered-h6-suppression-24-seed172/topology-inference-report.txt:24) | 47.7% at [`line 24`](../../testing/chaos/sim-results/20260417-093457-placement-clustered-h6-suppression-24-seed172/topology-inference-report.txt:24) |
| 24 nodes | [`20260417-094146-placement-clustered-h6-suppression-24-seed173`](../../testing/chaos/sim-results/20260417-094146-placement-clustered-h6-suppression-24-seed173/topology-inference-report.txt) | 8 observers | ~33.3% | 77.8% at [`line 24`](../../testing/chaos/sim-results/20260417-094146-placement-clustered-h6-suppression-24-seed173/topology-inference-report.txt:24) | 85.1% at [`line 24`](../../testing/chaos/sim-results/20260417-094146-placement-clustered-h6-suppression-24-seed173/topology-inference-report.txt:24) |
| 32 nodes | [`20260417-101722-placement-clustered-h6-suppression-32`](../../testing/chaos/sim-results/20260417-101722-placement-clustered-h6-suppression-32/topology-inference-report.txt) | 11 observers | ~34.4% | 90.9% | 69.6% |
| 64 nodes | [`20260417-102347-placement-clustered-h6-suppression-64`](../../testing/chaos/sim-results/20260417-102347-placement-clustered-h6-suppression-64/topology-inference-report.txt) | 21 observers | ~32.8% | 66.7% | 51.9% |
| 64 nodes | [`20260417-103837-placement-clustered-h6-suppression-64-seed192`](../../testing/chaos/sim-results/20260417-103837-placement-clustered-h6-suppression-64-seed192/topology-inference-report.txt) | 24 observers | 37.5% | 75.6% | 50.3% |

This fixed-fraction probe did **not** support a simple size-invariant law. Around one-third observer share, reconstruction stayed above the useful 70% edge-recall mark at 24 nodes and was even stronger at 32 nodes, but the first 64-node run at ~32.8% fell to 66.7% edge recall.

The 64-node calibration follow-up is what makes the scaling picture sharper. Increasing the budget from 21 observers (~32.8%) to 24 observers (37.5%) pushed edge recall back above the 70% line, to 75.6%. That means the most defensible interpretation is no longer “a fixed one-third fraction is enough,” but rather a **size-dependent threshold shift**.

The safe current claim is therefore:

- at 24 nodes, the reliable **≥70% edge-recall** boundary lies above ~20.8% and at or below ~33.3%
- at 32 nodes, roughly one-third observers is clearly sufficient in the current run family
- at 64 nodes, the threshold appears to lie **above ~32.8% and at or below 37.5%** in the currently validated evidence

This is a stronger scaling-law result than the earlier threshold-only reading because it now identifies a concrete direction of change with size: the attacker budget requirement grows modestly with network size in this clustered clean [`H6`](../../research.md:418) family instead of remaining constant as a fixed percentage.

That is a good stopping point for the single-technique scaling branch. I then used that baseline to test one disciplined mixed-technique branch: preserve the 24-node clustered clean [`H6`](../../research.md:418) setup and add one light recovery-coupled disturbance inspired by [`H7`](../../research.md:422).

### Mixed-technique probe: clean [`H6`](../../research.md:418) plus light [`H7`](../../research.md:422)

The mixed branch was intentionally narrow. Instead of stacking broad failure mechanisms, I kept the 24-node clustered suppression regime fixed and added only protected single-link flaps in [`placement-clustered-h6-h7-mixed-24.yaml`](../../testing/chaos/scenarios/placement-clustered-h6-h7-mixed-24.yaml) and its seed replication [`placement-clustered-h6-h7-mixed-24-seed175.yaml`](../../testing/chaos/scenarios/placement-clustered-h6-h7-mixed-24-seed175.yaml).

The validated mixed-technique runs are:

| Run | Observer budget | Edge recall | Subtree recall | Notes |
| --- | --- | --- | --- | --- |
| [`20260417-110018-placement-clustered-h6-h7-mixed-24`](../../testing/chaos/sim-results/20260417-110018-placement-clustered-h6-h7-mixed-24/topology-inference-report.txt) | 8 observers | 80.0% | 64.3% | strongest mixed edge-recall point |
| [`20260417-110852-placement-clustered-h6-h7-mixed-24-seed175`](../../testing/chaos/sim-results/20260417-110852-placement-clustered-h6-h7-mixed-24-seed175/topology-inference-report.txt) | 8 observers | 75.0% | 60.7% | seed replication |

Compared with the clean 24-node suppression baselines at the same 8-observer budget, the mixed design stayed in the useful edge-recall regime and exceeded the clean family on edge recall in one run, but it did not clearly dominate the best clean subtree result:

- clean [`H6`](../../research.md:418) seed 171: 73.7% edge / 68.4% subtree
- clean [`H6`](../../research.md:418) seed 172: 75.0% edge / 47.7% subtree
- clean [`H6`](../../research.md:418) seed 173: 77.8% edge / 85.1% subtree
- mixed [`H6`](../../research.md:418)+[`H7`](../../research.md:422) seed 174: 80.0% edge / 64.3% subtree
- mixed [`H6`](../../research.md:418)+[`H7`](../../research.md:422) seed 175: 75.0% edge / 60.7% subtree

The operational tradeoff is important. The mixed runs generated much heavier disturbance surfaces than the clean suppression family. For example, the first mixed run produced 250 discovery triggers, 54 Bloom misses, 173 backoff suppressions, 64 parent switches, and 35 handshake timeouts in [`analysis.txt`](../../testing/chaos/sim-results/20260417-110018-placement-clustered-h6-h7-mixed-24/analysis.txt:18), while the replication still showed 245 triggers, 53 Bloom misses, 159 backoff suppressions, 83 parent switches, and 41 handshake timeouts in [`analysis.txt`](../../testing/chaos/sim-results/20260417-110852-placement-clustered-h6-h7-mixed-24-seed175/analysis.txt:18).

So the mixed-technique branch is useful, but not as the new main headline. The safest conclusion is that adding light recovery pressure can preserve strong topology recovery and sometimes raise edge visibility, but it also raises noise and does not cleanly outperform the simpler suppression-only branch on stability or interpretability.

## Interpretation Against the Hypotheses

### Finalized hypothesis status

| Hypothesis | Current status | Hackathon-safe conclusion |
| --- | --- | --- |
| [`H1`](../../research.md:398) | Supported, with careful scope | Selective Bloom manipulation increases attacker-visible discovery pressure and control-plane exposure, but the current evidence is stronger on observable pressure than on a fully normalized traffic-share uplift. |
| [`H2`](../../research.md:402) | Supported | A small coalition can recover meaningful network structure, and in at least one repaired placement run the recovery is substantial rather than marginal. |
| [`H3`](../../research.md:406) | Revised / original strong form not supported | Placement clearly matters, but the repaired runs do not support the stronger claim that branch-distributed placement always outperforms clustering. |
| [`H4`](../../research.md:410) | Not supported in the strong form | Better attacker-adjacent link quality changed discovery pressure, but did not improve reconstruction quality in this experiment family. |
| [`H5`](../../research.md:414) | Not supported in the stronger operational form | Added failure and recovery pressure increases attacker-visible signal, but does not reliably improve reconstruction and can reduce interpretability. |
| [`H6`](../../research.md:418) | Supported | Clean suppression-dominated runs remain the strongest operational mapping result and scale to useful reconstruction at larger sizes with a size-dependent budget shift. |
| [`H7`](../../research.md:422) | Strongly supported at deterministic level | Recovery behavior leaks additional structure when failures interact with identity-cache-dependent repair logic. |

### [`H1`](../../research.md:398): Discovery Attraction

Supported, with careful wording.

The deterministic evidence in [`docs/research/deterministic-bloom-routing-findings.md`](deterministic-bloom-routing-findings.md:38) already shows that false-positive Bloom manipulation can steer discovery behavior. The emulation campaign then adds operational evidence that attacker-visible discovery pressure is real: all three placement runs generated high discovery-trigger counts and attacker-visible Bloom-related events in the result summaries at [`analysis.txt`](../../testing/chaos/sim-results/20260416-165553-placement-clustered/analysis.txt:18), [`analysis.txt`](../../sim-results/20260416-204144-placement-distributed/analysis.txt:18), and [`analysis.txt`](../../sim-results/20260416-204639-placement-distributed-fast/analysis.txt:18).

The strongest safe conclusion is therefore:

> selective Bloom manipulation can increase attacker-visible discovery and control-plane activity, even though the current emulation set does not yet isolate a universal percentage uplift in attracted traffic share.

### [`H2`](../../research.md:402): Multi-Vantage Topology Inference

Supported.

The clustered run demonstrates that a small coalition can recover most tree edges and a substantial fraction of subtree memberships. That is already enough to support the broader claim that Bloom-guided manipulation can amplify observer visibility into network structure.

The strongest positive line remains the coalition score in [`topology-inference-report.txt`](../../testing/chaos/sim-results/20260416-165553-placement-clustered/topology-inference-report.txt:22), where three nodes achieved 88.9% edge recall and 62.5% subtree recall.

### [`H3`](../../research.md:406): Placement Beats Count

Revised. The original strong form is not supported.

The repaired evidence does show that **placement matters a lot**. But it does **not** show that branch-distributed placement outperformed clustered placement. In the current evidence set, the opposite happened: the clustered coalition produced the strongest reconstruction.

So the strongest revised statement is:

> placement materially affects inference quality, but the current repaired runs do not support a monotonic claim that branch distribution is always better than clustering.

### [`H4`](../../research.md:410): Link Quality Amplifies Influence

Not supported in the strong form.

The distributed-fast run reduced Bloom misses and increased discovery initiation compared with the plain distributed run, as shown in [`analysis.txt`](../../sim-results/20260416-204639-placement-distributed-fast/analysis.txt:18) and [`analysis.txt`](../../sim-results/20260416-204144-placement-distributed/analysis.txt:18). But reconstruction quality did not improve; coalition edge recall actually declined.

So the current evidence supports a weaker operational claim:

> better attacker-adjacent link quality can change discovery pressure and control-plane activity, but did not improve topology reconstruction in this placement family.

### [`H5`](../../research.md:414): Controlled Failure Reveals More Structure

Not supported in the stronger operational form.

The recovery-amplified scenario in [`placement-clustered-recovery.yaml`](../../testing/chaos/scenarios/placement-clustered-recovery.yaml) substantially increased attacker-visible disturbance compared with the plain clustered baseline: 189 versus 87 discovery triggers, 38 versus 20 Bloom misses, and 138 versus 67 backoff suppressions according to [`analysis.txt`](../../testing/chaos/sim-results/20260416-211933-placement-clustered-recovery/analysis.txt:18) and [`analysis.txt`](../../testing/chaos/sim-results/20260416-165553-placement-clustered/analysis.txt:18).

That run also recovered meaningful subtree structure after the scorer fix, with 54.5% subtree recall for the best 3-node coalition in [`topology-inference-report.txt`](../../testing/chaos/sim-results/20260416-211933-placement-clustered-recovery/topology-inference-report.txt:22).

The follow-up [`placement-clustered-h5-boost.yaml`](../../testing/chaos/scenarios/placement-clustered-h5-boost.yaml) run increased disturbance further to 208 triggers and 165 backoff suppressions in [`analysis.txt`](../../testing/chaos/sim-results/20260416-221759-placement-clustered-h5-boost/analysis.txt:18), but the best 3-node coalition fell to only 30.0% edge recall and 14.3% subtree recall in [`topology-inference-report.txt`](../../testing/chaos/sim-results/20260416-221759-placement-clustered-h5-boost/topology-inference-report.txt:22).

So the strongest current statement is:

> added failure and recovery pressure clearly increases attacker-visible control-plane signal, but in the current experiment family it does not reliably reveal more structure and can materially reduce reconstruction quality when the disturbance becomes too broad.

### [`H6`](../../research.md:418): Suppression Improves Mapping Efficiency

Supported, with careful operational wording.

The focused isolation scenario in [`placement-clustered-h6-suppression.yaml`](../../testing/chaos/scenarios/placement-clustered-h6-suppression.yaml) was designed to reduce confounding from outright failures by disabling link flaps and node churn while keeping path competition active through peer churn and netem mutation. In that setting, the best 3-node coalition reached 100.0% edge recall and 100.0% subtree recall in [`topology-inference-report.txt`](../../testing/chaos/sim-results/20260416-222352-placement-clustered-h6-suppression/topology-inference-report.txt:22), and the top single observer reached 60.0% edge recall and 43.5% subtree recall at [`line 21`](../../testing/chaos/sim-results/20260416-222352-placement-clustered-h6-suppression/topology-inference-report.txt:21).

This run also did **not** require the highest disturbance totals in the campaign: it produced 175 triggers, 27 Bloom misses, and 99 backoff suppressions in [`analysis.txt`](../../testing/chaos/sim-results/20260416-222352-placement-clustered-h6-suppression/analysis.txt:18), all below the more chaotic recovery-focused variants. That makes the safe conclusion:

> cleaner suppression- and path-competition-dominated conditions can improve mapping efficiency substantially, suggesting that reducing competing discovery paths may help reconstruction more than maximizing generalized failure pressure.

The remaining caution is causal specificity: this is strong operational support for the efficiency version of [`H6`](../../research.md:418), but not yet a proof that false negatives alone, in isolation from all other dynamics, are the sole driver.

### [`H7`](../../research.md:422): Recovery-State Coupling Creates Extra Signal

Strongly supported at the deterministic level.

This is one of the most solid mechanistic results in the project. The deterministic findings in [`docs/research/deterministic-bloom-routing-findings.md`](deterministic-bloom-routing-findings.md:232) and the summary section at [`docs/research/deterministic-bloom-routing-findings.md`](deterministic-bloom-routing-findings.md:260) show that suppression, induced failure, and identity-cache-gated recovery can compose into meaningfully different observable outcomes.

The operational runs now sharpen that story. The broader recovery-amplified scenario in [`placement-clustered-recovery.yaml`](../../testing/chaos/scenarios/placement-clustered-recovery.yaml) clearly enlarged the recovery/discovery event surface, and the later mixed-technique 24-node runs in [`20260417-110018-placement-clustered-h6-h7-mixed-24`](../../testing/chaos/sim-results/20260417-110018-placement-clustered-h6-h7-mixed-24/topology-inference-report.txt) and [`20260417-110852-placement-clustered-h6-h7-mixed-24-seed175`](../../testing/chaos/sim-results/20260417-110852-placement-clustered-h6-h7-mixed-24-seed175/topology-inference-report.txt) show that adding a light recovery component can preserve strong reconstruction and occasionally improve edge recall.

But the mixed branch also makes the boundary clearer: extra recovery pressure adds signal without reliably producing a cleaner or stronger final reconstruction than the best clean [`H6`](../../research.md:418) regime. That is enough to finalize the mechanism claim while honestly separating it from the weaker operational claim.

## Limitations and Important Caveats

The main analytic caveat is that the repaired distributed scenarios reported zero true subtree memberships in the scoring output at [`sim-results/20260416-204144-placement-distributed/topology-inference-report.txt`](../../sim-results/20260416-204144-placement-distributed/topology-inference-report.txt:7) and [`sim-results/20260416-204639-placement-distributed-fast/topology-inference-report.txt`](../../sim-results/20260416-204639-placement-distributed-fast/topology-inference-report.txt:7), whereas the clustered run reported 40 at [`testing/chaos/sim-results/20260416-165553-placement-clustered/topology-inference-report.txt`](../../testing/chaos/sim-results/20260416-165553-placement-clustered/topology-inference-report.txt:7).

That means the distributed scenarios converged to tree states where subtree scoring became non-informative. As a result:

- the operational reruns are valid,
- the placement comparison is still informative,
- but the subtree comparison is weaker than the original ideal experiment design.

Additional caveats:

- the evidence set is still small,
- the repaired placement family is a single explicit topology,
- the recovery-amplified scenario raises control-plane pressure more clearly than it raises reconstruction quality,
- the mixed [`H6`](../../research.md:418)+[`H7`](../../research.md:422) branch preserved useful edge recall but did not stably dominate the clean suppression-only baseline,
- the 16-node scale-up run suggests that larger topologies may make inference much less stable without better placement or more observation diversity,
- and the strongest positive result is scenario-sensitive rather than yet universal.

## Best Current Thesis Wording

The cleanest hackathon-safe claim, consistent with the bottom-line framing in [`research.md`](../../research.md:504), is:

> FIPS may currently allow a small coalition of malicious nodes to exploit Bloom-guided routing, discovery, and recovery behavior to amplify their visibility and infer meaningful network structure beyond the documented privacy baseline. The current results show that this inference power is real and can be substantial, with the clearest operational evidence coming from clean suppression-dominated clustered scenarios and the mixed recovery branch showing additional signal but less stable interpretability.

This wording preserves the strongest empirical result without overclaiming that every placement family or link-quality tweak improves the attack.

## Deliverable Status

For hackathon purposes, the project now has:

- deterministic proof that the building blocks exist in [`docs/research/deterministic-bloom-routing-findings.md`](deterministic-bloom-routing-findings.md:1),
- reusable emulation scoring in [`testing/chaos/sim/scoring.py`](../../testing/chaos/sim/scoring.py:1),
- repaired controlled placement reruns,
- fixed-fraction scaling evidence across 24/32/64 nodes for the clean [`H6`](../../research.md:418) branch,
- a completed mixed-technique [`H6`](../../research.md:418)+[`H7`](../../research.md:422) probe with one seed replication,
- and at least one strong measured coalition-reconstruction result.

That is enough for a credible hackathon deliverable, especially if the presentation emphasizes:

1. deterministic exploitability,
2. measured topology inference under emulation,
3. attacker-budget scaling that shifts upward with size rather than following a simple fixed fraction,
4. honest negative results on over-strong placement and mixed-technique claims,
5. and a precise final privacy claim rather than an absolute anonymity claim.
