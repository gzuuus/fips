# FIPS Bloom-Guided Topology Inference and Attack Primitives

## Core Thesis

FIPS currently exposes a practical attack surface in which a small coalition of malicious nodes can manipulate Bloom-guided routing, discovery, and recovery behavior to extract meaningful network-structure information.

This is **not** a claim of universal anonymity collapse.

It **is** a claim that attacker-controlled protocol semantics can be turned into reconnaissance and topology inference, and that the resulting knowledge has direct value for later observation, disturbance, and node placement.

## Why This Research Matters

The core question is not only whether malicious peers can disturb routing behavior, but whether they can convert that disturbance into **useful structural knowledge**.

If they can, the attack is valuable even without full deanonymization, because partial topology knowledge already helps an adversary:

- identify central or high-leverage regions,
- refine later node placement,
- prioritize who to peer with,
- infer which branches are likely to carry control-plane activity,
- identify unstable or recovery-sensitive regions,
- improve later surveillance or disruption.

This turns Bloom manipulation from a routing-integrity concern into a practical privacy and reconnaissance concern.

### In simple terms

If malicious nodes can influence how the network searches, repairs, and routes, they can gradually learn how the network is organized and use that knowledge to attack it more effectively.

## Methodology

This work followed two stages: first, deterministic validation of the protocol attack primitives in the Rust test harness; then emulation to test whether those primitives compose into measurable topology inference.

The emulation campaign was therefore not a blind search for anomalies, but a structured attempt to measure a topology-level effect built from already-validated protocol behaviors.

### In simple terms

We first proved that the small attack pieces are real. Then we tested whether those pieces add up to a meaningful large-scale attack.

## Deterministic Attack Primitives

The deterministic results in [`docs/research/deterministic-bloom-routing-findings.md`](docs/research/deterministic-bloom-routing-findings.md:1) matter both as methodology and as standalone findings.

They show that the protocol exposes real attack primitives even before large-scale emulation. Even if topology inference had turned out weaker, these primitives would still matter because they can redirect decisions, suppress visibility, shape recovery behavior, and create confusion or instability.

### Why these primitives are possible

These attacks are possible because several FIPS control-plane decisions depend on **semantic signals that are useful for routing but not fully auditable as truth claims**.

In practice, the protocol gives nodes meaningful influence through:

- **Bloom-filter reachability claims**, which affect who appears to advertise a destination,
- **local cached state**, which affects whether a node can repair or rediscover after failure,
- **reverse-path request ownership**, which determines which branch is allowed to forward or accept a response,
- and **arrival order / timing**, which can decide which branch wins state and which later events are suppressed.

An attacker therefore does not need to break signatures or cryptography. It can manipulate the control-plane semantics that other nodes rely on when making routing and recovery decisions.

### What each primitive means

- **False-positive Bloom attraction**: an attacker lies and claims “I know a path to that destination,” causing traffic or discovery decisions to move toward the attacker.
- **False-negative Bloom suppression**: an attacker hides a valid path from Bloom visibility, making better routes disappear from the decision process.
- **Identity-cache-gated recovery divergence**: two nodes can receive the same failure signal but behave differently depending on hidden local state, which leaks information and creates uneven repair behavior.
- **Reverse-path ownership**: when multiple branches compete during discovery, the first branch to claim state can control how later responses are handled.
- **Winner-takes-response behavior**: once one branch wins response forwarding, later equivalent responses may be ignored, which makes timing and placement matter.
- **Composed suppression → failure → recovery divergence**: if an attacker first hides route information and then triggers recovery, nodes can diverge into different post-failure states that reveal extra structure.

### In simple terms

These primitives show what the attacker can actually do: attract decisions, hide alternatives, shape repairs, and use timing to influence what the network reveals.

### False-positive Bloom attraction

In [`test_routing_false_positive_bloom_attraction()`](src/node/tests/routing.rs:485), a malicious peer forges Bloom membership for a destination and causes next-hop selection to move away from the honest advertising peer.

This is direct evidence that unaudited Bloom semantics can steer routing choice without breaking cryptographic integrity.

It works because nodes treat Bloom membership as a meaningful reachability hint during next-hop selection. A malicious peer can therefore enter the candidate set and become preferred without proving semantic reachability.

### False-negative Bloom suppression

In [`test_routing_false_negative_bloom_suppression()`](src/node/tests/routing.rs:552), removing Bloom advertisement does not force total reachability failure in the tested shape, but it does erase shortcut visibility and alter the forwarding justification.

That matters because the attacker does not need full denial to gain value. Biasing path visibility and reducing shortcut observability can already improve observation.

It works because removing Bloom visibility changes which peers are considered plausible advertisers for a destination. Even when fallback routing still exists, the attacker can erase shortcut information from the decision surface and make the network behave as if fewer good options exist.

### Identity-cache-gated recovery divergence

In [`test_coords_required_recovery_depends_on_identity_cache()`](src/node/tests/session.rs:980) and [`test_path_broken_recovery_depends_on_identity_cache()`](src/node/tests/session.rs:1052), the same external recovery signal leads to different rediscovery behavior depending on hidden local identity-cache state.

This establishes that recovery behavior leaks information not only about connectivity, but also about internal node state and repair eligibility.

It works because recovery logic is not driven only by the external error signal. It also depends on hidden local state such as whether the destination identity is still cached.

### Reverse-path ownership and winner-takes-response behavior

In [`test_response_reverse_path_ownership_overrides_originator_acceptance()`](src/node/tests/discovery.rs:167), [`test_duplicate_lookup_response_is_dropped_after_first_reverse_path_forward()`](src/node/tests/discovery.rs:219), and [`test_convergent_request_race_sets_reverse_path_owner_and_suppresses_losing_response()`](src/node/tests/discovery.rs:626), discovery behavior is shown to be controlled by reverse-path state ownership and arrival order.

That means placement and timing can create measurable winner/loser effects in discovery handling.

It works because discovery is stateful. Once one branch claims reverse-path ownership for a request, later equivalent arrivals are treated differently.

### Composed suppression → failure → recovery divergence

The strongest deterministic composition proof is [`test_bloom_suppression_then_path_broken_drives_identity_gated_discovery_outcomes()`](src/node/tests/session.rs:1157).

This test shows that Bloom suppression, induced failure, and hidden local recovery state compose into distinct observable post-failure outcomes.

That result is the most direct deterministic bridge from protocol manipulation to exploitable structural leakage.

It works because the protocol composes these mechanisms rather than isolating them. The leak comes from their interaction, not only from any single one in isolation.

### In simple terms

- attackers can pretend they know routes they do not really know,
- hide routes they want others to miss,
- trigger different repair behavior depending on hidden state,
- and exploit timing and reverse-path ownership to shape what becomes visible.

### Why these primitives matter even without topology inference

These deterministic primitives are not only stepping stones toward a privacy attack. They also imply direct disturbance and harm:

- false-positive attraction can pull traffic or control-plane decisions toward malicious peers,
- false-negative suppression can hide better paths or shortcuts and force less efficient behavior,
- recovery-gated divergence can make failures harder to diagnose and less predictable,
- reverse-path ownership effects can let timing and placement influence which branch wins response handling,
- and composed suppression-plus-failure behavior can create different post-failure outcomes across nodes that appear externally similar.

Taken together, this means a malicious coalition may be able not only to observe more, but also to shape the network's control-plane behavior in ways that degrade efficiency and create attacker-favorable conditions.

## Research Families

The project was organized as hypothesis families in [`research.md`](research.md:381), but the clearest reading is as three attack families.

### In simple terms

We asked three big questions:

1. can attackers attract and observe more activity,
2. can they suppress alternatives to make mapping easier,
3. and can recovery behavior leak extra structure?

### What each hypothesis means

- [`H1`](research.md:396) — **Discovery Attraction**: can malicious nodes pull discovery activity toward themselves?
- [`H2`](research.md:400) — **Multi-Vantage Topology Inference**: if multiple malicious nodes observe together, can they reconstruct useful parts of the network?
- [`H3`](research.md:404) — **Placement Beats Count**: is where the attacker is placed more important than simply how many attacker nodes there are?
- [`H4`](research.md:408) — **Link Quality Amplifies Influence**: if attacker-adjacent links are better or faster, does the attack become stronger?
- [`H5`](research.md:412) — **Controlled Failure Reveals More Structure**: if the attacker induces failures or repair events, does that reveal extra network structure?
- [`H6`](research.md:416) — **Suppression Improves Mapping Efficiency**: does hiding competing paths make the topology easier for the attacker to infer?
- [`H7`](research.md:420) — **Recovery-State Coupling Creates Extra Signal**: does recovery behavior leak more information because it depends on hidden internal state?

### In simple terms

The hypothesis list is a roadmap:

- first attract activity,
- then observe and reconstruct structure,
- then test what makes that easier or harder,
- and finally see whether recovery leaks more information.

### 1. Attraction and visibility

This family includes [`H1`](research.md:396), [`H2`](research.md:400), [`H3`](research.md:404), and [`H4`](research.md:408).

These questions ask whether malicious nodes can attract control-plane activity, whether multiple vantage points recover useful topology, whether placement matters more than count, and whether link quality amplifies influence.

### 2. Suppression and mapping efficiency

This family includes [`H5`](research.md:412) and [`H6`](research.md:416).

These questions ask whether selective failure and suppression improve attacker-visible structure, and whether reducing competing discovery paths produces cleaner mapping conditions.

### 3. Recovery and hidden-state leakage

This family is centered on [`H7`](research.md:420).

The key question is whether induced recovery behavior leaks structure beyond ordinary routing visibility, especially when repair logic depends on hidden local state such as cached identity information.

## Main Operational Findings

The strongest complete operational record is documented in [`docs/research/hackathon-topology-inference-results.md`](docs/research/hackathon-topology-inference-results.md:3).

The main outcome is that topology inference is **real, measurable, and operationally meaningful**, but also **strongly dependent on placement and scenario dynamics**.

### What the metrics mean

Throughout these results, **edge recall** measures how much realized tree connectivity the attacker recovered, while **subtree recall** measures how much branch and hierarchy structure it recovered.

- **Edge recall** asks: out of all real parent-child links in the realized spanning tree, how many did the attacker reconstruct?
- **Subtree recall** asks: out of all real ancestor-descendant memberships in the realized tree, how many did the attacker reconstruct?

In scoring terms, edge recovery tracks the tree's direct wiring, while subtree recovery tracks the larger branch organization captured by ancestor/descendant relationships in [`_subtree_memberships()`](testing/chaos/sim/scoring.py:132) and aggregated by [`score_result_dir()`](testing/chaos/sim/scoring.py:213).

These metrics are meaningful because they are computed from attacker-visible coordinate paths and then compared against the realized tree, rather than inferred from hidden privileged state. They should be read as **operational reconstruction metrics**: transparent and defensible measures of how much true structure the attacker recovered, even if they do not capture every aspect of attacker uncertainty.

The implication is:

- high **edge recall** means the attacker has a strong map of who is connected to whom,
- high **subtree recall** means the attacker has a stronger model of which nodes sit under which branches,
- and when both are high, the attacker has not just a link map but a meaningful structural model of the network.

Edge recall is the cleaner headline metric, but subtree recall matters because it shows whether the attacker is learning only links or also higher-level organization.

### In simple terms

The attack works, but not equally well in every setting. Some conditions are much better for the attacker than others, and subtree recovery usually lags edge recovery.

### Strongest single positive result

The clearest positive result came from the clean suppression-dominated clustered run at [`20260416-222352-placement-clustered-h6-suppression`](testing/chaos/sim-results/20260416-222352-placement-clustered-h6-suppression/topology-inference-report.txt).

At [`line 22`](testing/chaos/sim-results/20260416-222352-placement-clustered-h6-suppression/topology-inference-report.txt:22), the best 3-node coalition achieved:

- **100.0% edge recall**
- **100.0% subtree recall**

This is the strongest measured evidence that a small coalition can fully recover both realized connectivity and higher-level tree structure under favorable conditions.

![Headline reconstruction results](plots/headline-reconstruction-results.svg)

### Strongest replicated 24-node result family

The 24-node clean suppression family established a threshold-style result stronger than the earlier smaller experiments.

As documented in [`docs/research/hackathon-topology-inference-results.md`](docs/research/hackathon-topology-inference-results.md:120), three separate 24-node runs showed:

- at **5 observers** (~20.8%), edge recall stayed below **70%** in all three runs and subtree recall remained materially lower
- at **8 observers** (~33.3%), edge recall exceeded **70%** in all three runs while subtree recall reached roughly the **57-64%** range

That means the reliable **≥70% edge-recall** boundary for this 24-node clustered family lies **above ~20.8% attackers and at or below ~33.3% attackers**.

The subtree result matters because it shows the attacker is not just recovering isolated links. It is also recovering a meaningful fraction of branch structure, though less completely than the edge set.

This is enough to make a meaningful attacker-budget claim at one network size.

### Scaling result: attacker budget rises with size

The fixed-fraction follow-up across 24, 32, and 64 nodes produced one of the most important high-level findings in the project.

The data in [`docs/research/hackathon-topology-inference-results.md`](docs/research/hackathon-topology-inference-results.md:141) does **not** support a simple fixed-fraction law in which “about one third of observers” is always enough.

Instead, the best validated reading is a **size-dependent threshold shift**:

- at 24 nodes, the threshold lies above ~20.8% and at or below ~33.3%, with subtree recall in the best replicated regime reaching about **57-64%**
- at 32 nodes, ~34.4% observers was clearly sufficient in the validated run, yielding **90.9% edge recall** and **69.6% subtree recall**
- at 64 nodes, ~32.8% was insufficient at **66.7% edge / 51.9% subtree recall**, but 37.5% restored useful edge recall to **75.6%** while subtree recall remained around **50.3%**

So the current evidence says attacker budget grows with network size in this clustered clean-suppression family, and that subtree reconstruction remains harder than edge reconstruction as size grows.

![Attacker-budget threshold shift](plots/attacker-budget-threshold-shift.svg)

This turns the result from a one-off “we found a good run” story into a more defensible scaling statement.

### Mixed-technique conclusion

I also tested whether adding light recovery pressure on top of clean suppression would strengthen the attack.

The mixed-technique runs in [`20260417-110018-placement-clustered-h6-h7-mixed-24`](testing/chaos/sim-results/20260417-110018-placement-clustered-h6-h7-mixed-24/topology-inference-report.txt) and [`20260417-110852-placement-clustered-h6-h7-mixed-24-seed175`](testing/chaos/sim-results/20260417-110852-placement-clustered-h6-h7-mixed-24-seed175/topology-inference-report.txt) showed that adding a light [`H7`](research.md:420) component can preserve strong reconstruction, with **80.0% edge / 64.3% subtree recall** and **75.0% edge / 60.7% subtree recall** across the two seeds.

But the mixed branch did **not** cleanly outperform the simpler suppression-only branch.

It added noise and reduced interpretability.

So the clean [`H6`](research.md:416) branch remains the strongest operational result.

### In simple terms

The clean suppression-based attack was the best attacker strategy we found. Adding recovery pressure sometimes helped, but it also made the picture noisier and less reliable.

## What Was Supported and What Was Not

One strength of this research is that not every original hypothesis was declared supported.

The final position, summarized in [`docs/research/hackathon-topology-inference-results.md`](docs/research/hackathon-topology-inference-results.md:172), is more disciplined than the original framing.

### Supported or strongly supported

- [`H1`](research.md:396): selective Bloom manipulation increases attacker-visible discovery pressure
- [`H2`](research.md:400): a small coalition can recover meaningful network structure
- [`H6`](research.md:416): clean suppression-dominated conditions improve mapping efficiency
- [`H7`](research.md:420): recovery-state coupling creates additional signal at the deterministic level

### Revised or not supported in the stronger form

- [`H3`](research.md:404): placement matters, but distributed placement did not clearly beat clustering in the repaired evidence
- [`H4`](research.md:408): better attacker-adjacent link quality changed pressure but did not improve reconstruction
- [`H5`](research.md:412): broader failure pressure increased signal but did not reliably improve structure recovery

This matters because the final thesis is not based on cherry-picking only positive results. It separates what was real, what was useful, and what remained unstable.

### In simple terms

Some ideas worked strongly, some only partially, and some did not hold up. That makes the final claim more credible, not less.

## What These Findings Mean for FIPS

The main implication is that Bloom-guided reachability semantics are not just a routing convenience. They are a potential **adversarial control surface**.

When combined with attacker observation and recovery-state effects, they allow malicious nodes to learn more about network structure than they should from passive participation alone.

### This is a privacy problem

Even partial topology inference is privacy-relevant.

An attacker does not need complete identity resolution to gain value. Knowing who is near whom, which branches appear central, and where recovery activity concentrates can already reduce uncertainty.

### This is also a disturbance and reconnaissance problem

The deterministic results are important here.

Even without the full topology-inference thesis, the protocol primitives already show that an attacker can:

- attract routing choices,
- suppress shortcut visibility,
- exploit recovery gating,
- influence which branch wins reverse-path state,
- and create divergent observable post-failure behavior.

Those are meaningful disturbance and reconnaissance capabilities on their own.

They show that the attack surface is not limited to passive observation. The same mechanisms that help reveal structure can also distort routing decisions, suppress efficient paths, and increase instability.

### The attacker value is cumulative

This is not just a single-shot exploit. A realistic attacker can use one round of manipulation to learn structure, then use that knowledge to improve the next round of attack.

That means the first campaign acts as reconnaissance for later, higher-value operations.

## What an Attacker Can Do With Partial Topology Knowledge

If an attacker can recover even a substantial fraction of the spanning tree, it can use that information strategically.

### In simple terms

Even an incomplete map is useful. It tells the attacker where to look, where to place nodes, and where disruption or monitoring will be most effective.

### Better malicious node placement

Recovered structure helps the attacker identify where future nodes should be placed to maximize visibility or influence.

### More targeted observation

If the attacker knows which branches are likely to carry discovery or repair traffic, it can focus observation on the most informative locations.

### More efficient disruption

Knowledge of branch boundaries, central nodes, or recovery-sensitive paths can improve selective disruption and lower the cost of causing visible effects.

### Better interpretation of external signals

Topology knowledge makes traffic patterns, discovery events, and recovery anomalies more interpretable.

That can strengthen later traffic-correlation or attribution attempts even if this project does not prove full deanonymization.

## The Most Defensible Final Claim

The strongest hackathon-safe wording remains aligned with [`research.md`](research.md:500) and [`docs/research/hackathon-topology-inference-results.md`](docs/research/hackathon-topology-inference-results.md:274):

> FIPS may currently allow a small coalition of malicious nodes to exploit Bloom-guided routing, discovery, and recovery behavior to amplify their visibility and infer meaningful network structure, with the strongest current operational evidence coming from clean suppression-dominated clustered conditions rather than a universal effect across all placements or disturbance regimes.

## Why This Is a Real Security Finding

This project contributes more than an abstract concern. It shows a credible chain:

1. protocol attack primitives are real,
2. those primitives compose into measurable topology inference,
3. that inferred structure has attacker value,
4. and the resulting capability is relevant to both privacy and network manipulation.

That is enough to justify treating the Bloom-guided control plane and recovery path as security-sensitive surfaces in [`FIPS`](src/bin/fips.rs:1), not merely implementation details.

### In simple terms

This is not just weird protocol behavior. It is an attack path with measurable results and practical value for an adversary.

## Closing Position

The cleanest conclusion is not that FIPS anonymity is “broken.” It is that FIPS currently appears to permit an attacker to convert semantically unaudited control-plane signals into practical reconnaissance.

That reconnaissance can reveal meaningful topology structure, improve future malicious placement, and make later disruption or observation attacks more efficient.

That is a concrete, defensible, and security-relevant finding.

### In simple terms

Attackers may be able to learn the network well enough to attack it better later. That is the core finding.
