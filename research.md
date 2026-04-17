# FIPS Privacy Research: Bloom-Filter Manipulation and Topology Inference

## Purpose

This document captures the current research framing, threat model, hypotheses, and experimental direction for investigating whether FIPS nodes can abuse Bloom-filter advertisements to attract routing/discovery traffic and infer network structure.

The immediate goal is **not** to prove generic metadata leakage. FIPS already documents that some metadata is visible to transit nodes. The research goal is to determine whether the current routing design enables a **practical, low-cost, active topology-inference attack** that exceeds the protocol's intended privacy baseline.

## Research Framing

The most useful framing for this work is:

> Unsigned semantic reachability advertisements + Bloom-guided discovery + visible `node_addr` metadata + recovery-state coupling + colluding vantage points may allow a small coalition of malicious nodes to actively increase their observation surface, suppress or attract lookups, infer subtree membership, and reconstruct much of the spanning-tree structure.

This is more interesting than simply claiming that FIPS is not an anonymity network.

## What the Documentation Already Acknowledges

Several important limitations are already explicitly documented:

- FIPS is **not an anonymity network** in [`docs/design/fips-intro.md:89`](docs/design/fips-intro.md:89).
- Transit nodes can see source and destination `node_addr` pairs in [`docs/design/fips-mesh-operation.md:725`](docs/design/fips-mesh-operation.md:725).
- Traffic analysis is not defended against in [`docs/design/fips-intro.md:539`](docs/design/fips-intro.md:539).
- Bogus Bloom filters are mentioned as a malicious behavior in [`docs/design/fips-intro.md:588`](docs/design/fips-intro.md:588).
- Eclipse risk is acknowledged in [`docs/design/fips-intro.md:599`](docs/design/fips-intro.md:599).
- Intermediate routers see `node_addr`, not npub identities, in [`docs/design/fips-intro.md:206`](docs/design/fips-intro.md:206).

### Devil's-Advocate Interpretation

If the result were only:

- “FIPS leaks some metadata,” or
- “Transit nodes can correlate traffic,” or
- “FIPS does not provide anonymity,”

then the research would mostly be restating known design limitations.

### Why This Research Still Looks Valuable

The interesting question is whether the protocol permits **active exploitation** of those baseline limitations through **manipulated reachability advertisements**.

In other words, the research becomes valuable if it can show:

1. A small coalition of malicious nodes can increase the probability that traffic or lookups transit through them.
2. They can use that positioning to infer subtree membership or spanning-tree structure.
3. They can do so cheaply, without privileged access.
4. The effect is specifically tied to FIPS's current Bloom-filter/discovery design rather than generic mesh metadata exposure.

## Protocol Properties Relevant to the Attack

### 1. Bloom Filters Are Trusted Semantically

[`FilterAnnounce`](src/protocol/filter.rs:21) carries a filter, sequence, hash count, and size class, but no proof that the filter truthfully represents reachability.

Inbound processing in [`src/node/bloom.rs:131`](src/node/bloom.rs:131) verifies:

- wire-format correctness,
- v1 compliance,
- peer existence,
- sequence freshness,

but **does not verify semantic correctness**.

### 2. Tree State Has Stronger Integrity Than Bloom Filters

[`TreeAnnounce`](src/node/tree.rs:132) is signature-verified against the authenticated peer identity. The documentation explicitly describes signature verification in [`docs/design/fips-spanning-tree.md:166`](docs/design/fips-spanning-tree.md:166).

Even then, ancestry beyond the direct peer is still trusted transitively in v1 in [`docs/design/fips-spanning-tree.md:199`](docs/design/fips-spanning-tree.md:199).

Bloom filters are weaker still: they are accepted as truthful once they are fresh and structurally valid.

### 3. Routing and Discovery Depend on Bloom Membership

Per-peer reachability is checked through [`ActivePeer::may_reach()`](src/peer/active.rs:547), which simply tests the received filter for membership.

Multi-hop forwarding in [`Node::find_next_hop()`](src/node/mod.rs:1586) uses Bloom hits as candidates and then ranks them by:

- `link_cost`,
- tree distance,
- `node_addr` tie-break.

### 4. Discovery Is Especially Sensitive

Discovery forwarding in [`forward_lookup_request()`](src/node/handlers/discovery.rs:307) sends requests toward peers whose filters claim reachability to the target.

Lookup initiation in [`maybe_initiate_lookup()`](src/node/handlers/discovery.rs:430) also performs a Bloom pre-check and suppresses lookups if no peer claims the target.

Therefore:

- false positives can attract requests,
- false negatives can suppress discovery,
- reverse-path discovery state can reveal where requests converged,
- and all of this can alter what malicious nodes get to observe.

### 5. Coordinate Caches Limit the Attack but Do Not Remove It

The current implementation requires cached destination coordinates before non-direct multi-hop forwarding can proceed in [`src/node/mod.rs:1599`](src/node/mod.rs:1599).

This is confirmed by the routing test commentary in [`src/node/tests/routing.rs:855`](src/node/tests/routing.rs:855): Bloom-filter-only transit routing does not work without cached coordinates.

This means the attack is strongest in:

- discovery,
- cache-warmed paths,
- repeated traffic patterns,
- and scenarios where the attacker can influence route establishment before harvesting steady-state observations.

### 6. Recovery Depends on Hidden Local State

Recovery is not purely a function of current network topology. It also depends on local protocol state that may or may not be present at the moment recovery is attempted.

- [`handle_coords_required()`](src/node/handlers/session.rs:995) only re-initiates discovery if [`has_cached_identity()`](src/node/mod.rs:1487) succeeds.
- [`handle_path_broken()`](src/node/handlers/session.rs:1056) has the same dependency.
- [`handle_lookup_response()`](src/node/handlers/discovery.rs:104) also depends on cached identity material to verify and accept discovery results.

This means the control-plane attack surface is not just about steering traffic. It also includes **who can successfully recover**, **when recovery is attempted**, and **whether manipulated routing events push honest nodes into more fragile states**.

### 7. Error Signaling Can Amplify Inference

The route-repair machinery can make a successful attraction attack more informative.

- [`send_routing_error()`](src/node/handlers/forwarding.rs:243) emits recovery signals upstream.
- [`handle_coords_required()`](src/node/handlers/session.rs:995) and [`handle_path_broken()`](src/node/handlers/session.rs:1056) trigger cache invalidation, rediscovery, warmup resets, and retried establishment.

So a malicious node that first attracts traffic may then selectively fail, degrade, or destabilize forwarding in order to observe:

- retries,
- alternate branches,
- repair timing,
- and which paths are robust versus brittle.

## Core Attack Hypothesis

A malicious node can partially falsify its Bloom filter so that it appears to reach selected destinations or subtrees, or suppress discovery toward destinations it wants to make less visible. If peers believe these claims, they may prefer the attacker during discovery or warmed routing, or fail to initiate lookups along alternative paths. The attacker can then observe who is looking for whom, infer likely subtrees, induce repair behavior, and accumulate enough directional evidence to reconstruct the network's spanning-tree structure.

The most dangerous version of this attack is likely **not** a blatant full-filter fabrication. It is more likely a **selective, statistically plausible partial falsification** that creates routing bias, selective invisibility, and recovery opportunities without making the node obviously dysfunctional.

## Why Partial Falsification Is More Interesting Than Total Fabrication

A fully bogus filter is noisy and likely operationally obvious:

- more failed lookups,
- more `PathBroken` / `CoordsRequired`,
- more obvious inconsistencies.

A partial falsification can instead:

- bias only some subtrees,
- remain statistically plausible,
- selectively attract traffic from chosen neighbors,
- and support long-term inference rather than immediate disruption.

## Threat Model

### Adversary Capabilities

The adversary can:

- spin up one or more valid FIPS nodes,
- establish authenticated peering with honest nodes,
- advertise false or partially false Bloom filters,
- coordinate observations across multiple malicious nodes,
- optionally maintain good link quality to improve candidate ranking,
- optionally induce selective failure after attracting traffic,
- and exploit recovery-state asymmetries once honest nodes depend on discovery or cache repair.

The adversary does **not** initially require:

- cryptographic breaks,
- forged TreeAnnounce signatures,
- privileged network placement,
- or total eclipse control.

### Adversary Goal

The primary goal is **network mapping and topology inference**, not merely disruption:

- identify subtree membership,
- infer parent/child or branch relationships,
- estimate relative position in the spanning tree,
- increase observation of communicating `node_addr` pairs,
- learn which nodes can or cannot repair paths under adverse conditions,
- potentially correlate protocol-layer observations with external information.

## Attack Surface Inventory

### A. Discovery Attraction

Most promising initial surface.

Why:

- direct dependence on Bloom reachability claims,
- semantically meaningful events (“who is looking for target X?”),
- less noisy than bulk application traffic,
- retry and fallback behavior provide extra inference signal,
- reverse-path state can reveal where responses converge.

### B. Discovery Suppression

The inverse surface is also important.

Because [`maybe_initiate_lookup()`](src/node/handlers/discovery.rs:430), [`initiate_lookup()`](src/node/handlers/discovery.rs:379), and [`forward_lookup_request()`](src/node/handlers/discovery.rs:307) all depend on Bloom-guided eligibility, a malicious coalition may be able to reduce which lookups happen at all or which branches they traverse.

That matters for privacy because suppression can be combined with attraction:

- attract the lookups you want to observe,
- suppress the ones that would otherwise reveal alternative routes,
- and create cleaner inference conditions.

### C. Warm-Path Harvesting

After discovery or session setup warms caches, the attacker may observe additional steady-state forwarded traffic.

This is important because the route-attraction problem may be two-stage:

1. attract discovery / warmup traffic,
2. retain visibility into later established flows.

### D. Retry / Fallback Observation

If attracted traffic sometimes fails, retries and alternative forwarding choices may reveal:

- backup branches,
- tree asymmetries,
- weak versus strong path ownership,
- discovery fallback patterns.

This becomes more important because failure handling is not just passive fallout; it can be part of the attack method through [`CoordsRequired`](src/lib.rs:50) and [`PathBroken`](src/lib.rs:51) propagation.

### E. Topology Dynamics

Over time, churn, parent reselection, and link-quality changes may reveal more than a single static snapshot.

Longitudinal observation may be one of the most powerful inference amplifiers.

## Colluding-Node Strategy

### Number of Malicious Nodes

There is likely no fixed optimal number such as 3.

The number should instead be determined by the smallest coalition that gives sufficient **independent cuts through the tree**.

Expected rough behavior:

- 1 node: mostly local inference.
- 2 nodes: some path overlap correlation.
- 3–5 nodes: likely enough for meaningful triangulation across branches.
- More than that: returns depend more on placement than count.

### Placement Heuristic

Optimal placement is likely:

- on different branches,
- near high-degree or topologically central honest peers,
- with at least one vantage not adjacent to the others,
- and preferably with good measured `link_cost`.

### Suggested Roles

Colluding nodes do not all need to behave identically.

Useful roles:

- **Attractor**: advertises selective false positives.
- **Suppressor**: advertises selective false negatives or omissions.
- **Observer**: remains stable and measures path changes.
- **Control**: behaves honestly to provide a baseline.
- **Perturbation node**: selectively fails after attracting lookups.

## Techniques to Maximize the Attack's Value

### 1. Differential False-Positive Signatures

Have each malicious node advertise a different biased false-positive set.

Example:

- attacker A lies about set α,
- attacker B lies about set β,
- attacker C lies about set γ.

This creates a routing fingerprint. Which honest peers or requests gravitate toward which attacker becomes an inference signal for likely subtree membership.

### 2. Time-Phased Probing

Change each attacker's false-positive set in rounds.

Observe:

- which honest nodes change behavior,
- which destinations migrate between attacker vantage points,
- how quickly those changes appear,
- whether the same clusters react together.

This helps distinguish causality from background noise.

### 3. Controlled Failure After Attraction

Attract some discovery traffic, then selectively fail or degrade forwarding.

Potential benefits:

- expose retries,
- reveal alternate routes,
- identify branch redundancy,
- infer “last-resort” versus “preferred” tree directions.

This technique is especially interesting because the implementation already turns forwarding failure into structured repair behavior through [`send_routing_error()`](src/node/handlers/forwarding.rs:243), [`handle_coords_required()`](src/node/handlers/session.rs:995), and [`handle_path_broken()`](src/node/handlers/session.rs:1056).

### 4. Link-Cost Enhancement

Because candidate ranking uses `link_cost` before distance in [`src/node/mod.rs:1631`](src/node/mod.rs:1631), stable low-latency attacker nodes may win more often.

This suggests the attack's practical cost may be low if the adversary uses stable infrastructure.

### 5. Longitudinal Correlation

Run the attack over time rather than treating it as a one-shot probe.

Track:

- parent changes,
- discovery retries,
- reappearance/disappearance of targets,
- churn effects,
- branch behavior during reconvergence.

### 6. Subtree-Boundary Inference

The split-horizon behavior explored in [`src/node/tests/bloom.rs:302`](src/node/tests/bloom.rs:302) suggests that directional filter asymmetry can itself become an inference asset for an attacker.

By comparing which nodes or requests are attracted from different sides of the tree, the attacker may infer branch cuts and complements.

### 7. Hybrid Strategy: Triangulation + Eclipse Pressure + Differential Manipulation

The strongest composite strategy may be:

- use multiple vantage points,
- maximize peering share around chosen victims,
- bias filters differentially for both attraction and suppression,
- and correlate resulting observations.

This is likely stronger than simple passive triangulation alone.

## On Inferring npubs

Pure protocol-level inference of npubs from `node_addr` seems unlikely by design.

The docs explicitly state that intermediates see only `node_addr` values and cannot enumerate endpoint identities from traffic alone in [`docs/design/fips-intro.md:206`](docs/design/fips-intro.md:206).

So direct “recover npub from routing metadata alone” is probably not the best core claim.

### More Realistic Deanonymization Paths

If npub attribution becomes possible, it will likely come from **cross-layer correlation**, such as:

- public application behavior over the FIPS overlay,
- known Nostr identities or service advertisements,
- reused infrastructure or transport endpoints,
- DNS naming conventions,
- sidecar/relay behavior,
- operational mistakes by node operators.

Therefore, the strongest careful phrasing is:

> The attack likely enables topology and communication-structure inference at `node_addr` granularity. In some deployments, auxiliary public data may allow partial attribution of some nodes to known identities.

## Most Defensible Research Claim

The most defensible current claim is now narrower and stronger than the original exploratory wording:

> A small coalition of colluding FIPS nodes can exploit unaudited Bloom-filter reachability advertisements to amplify attacker-visible discovery and recovery behavior, infer meaningful network structure, and in favorable placements reconstruct substantial portions of the spanning-tree structure at low operational cost, with the strongest operational evidence currently coming from clean suppression-dominated clustered scenarios.

This is better than overclaiming anonymity collapse.

The important point is not that every attacker placement or every operational tweak improves reconstruction equally. The important point is that the capability exists, is grounded in deterministic protocol behavior, and can become substantial under measured conditions.

## Research Questions

1. What is the minimum number of colluding nodes needed to reconstruct useful topology?
2. Is placement diversity more important than attacker count?
3. Do selective false positives outperform broad false positives?
4. How much does low `link_cost` amplify the effect?
5. How much do retries and fallback reveal extra structure?
6. Do false negatives and lookup suppression materially improve attacker inference quality?
7. How much does induced recovery behavior reveal beyond ordinary routing visibility?
8. How much of the spanning tree can be reconstructed under realistic churn?
9. How much of the result is unique to FIPS's current Bloom/discovery/recovery design versus generic mesh visibility?
10. Under what conditions can auxiliary data partially attribute `node_addr` values to known identities?

## Hypotheses to Test

### H1 — Discovery Attraction

Supported, with careful scope: selective false-positive Bloom manipulation increases attacker-visible discovery pressure and control-plane exposure, although the current emulation set is stronger on observable pressure than on a fully normalized universal traffic-share uplift.

### H2 — Multi-Vantage Topology Inference

Supported: a small, well-placed colluding coalition can infer meaningful network structure, and in the strongest current repaired run three nodes recovered a substantial fraction of both tree edges and subtree memberships.

### H3 — Placement Beats Count

Revised: placement materially affects inference quality, but the current repaired evidence does not support the stronger claim that branch-distributed placement consistently outperforms clustering.

### H4 — Link Quality Amplifies Influence

Not supported in the strong form: better attacker-adjacent `link_cost` changed discovery pressure in the repaired placement runs, but did not improve topology reconstruction quality in that experiment family.

### H5 — Controlled Failure Reveals More Structure

Not supported in the stronger operational form: added failure and recovery pressure clearly increases attacker-visible signal, but in the current emulation family it does not reliably improve reconstruction quality and can reduce interpretability when the disturbance becomes too broad.

### H6 — Suppression Improves Mapping Efficiency

Supported, with careful operational wording: selective false negatives improve mapping quality by reducing competing discovery paths and forcing cleaner attacker-visible control-plane behavior, and this remains the strongest operational branch in the current evidence.

### H7 — Recovery-State Coupling Creates Extra Signal

Strongly supported at the deterministic level, with limited operational reinforcement: discovery and recovery behavior leaks additional structure when induced failures interact with identity-cache-dependent repair, but the mixed-technique emulation branch suggests that this extra signal is noisier and less stable than the clean suppression-only reconstruction path.

## Suggested Evaluation Metrics

- percentage of lookups attracted to malicious nodes,
- percentage of lookups suppressed or diverted away from honest alternatives,
- attacker share of warmed steady-state paths,
- subtree-membership reconstruction accuracy,
- spanning-tree edge reconstruction accuracy,
- false-positive rate required for useful attraction,
- false-negative rate required for useful suppression,
- additional inference gained from retries/fallback,
- additional inference gained from induced recovery cycles,
- effect of attacker count,
- effect of attacker placement,
- effect of link quality,
- effect of identity-cache presence or absence on recovery success,
- attack cost in terms of nodes, time, and peering relationships.

## Recommended Experimental Path

### Phase 1 — Deterministic Rust Integration Tests

Use the existing test harness in [`src/node/tests/spanning_tree.rs`](src/node/tests/spanning_tree.rs) and the Bloom-focused tests in [`src/node/tests/bloom.rs`](src/node/tests/bloom.rs).

Add adversarial tests for:

- malicious filter generation,
- multi-attacker coordination,
- biased destination sets,
- controlled-failure experiments,
- suppression / false-negative experiments,
- identity-cache-sensitive recovery experiments,
- topology reconstruction scoring.

### Phase 2 — Larger Emulated Runs

Use the Docker-based chaos framework described in [`testing/chaos/README.md`](testing/chaos/README.md) for:

- larger topologies,
- realistic link delay/loss,
- churn,
- mixed transports,
- longer observation windows.

### Phase 3 — Cost and Robustness Analysis

Measure how much attack value depends on:

- open versus discretionary peering,
- placement quality,
- number of colluding nodes,
- stable infra quality,
- network size and density,
- and churn.

## Initial Practical Assessment

### Likely Feasible

The attack appears plausible because Bloom advertisements are not semantically auditable, discovery uses them directly, recovery depends on local cached state, and transit nodes already observe `node_addr` pairs.

### Likely Low Cost

Operational cost seems dominated by **gaining useful peering position**, not by compute, bandwidth, or cryptography.

### Likely Privacy-Relevant

Even if the protocol never intended anonymity, active topology inference, selective suppression, and repair-state exploitation would still represent a meaningful privacy weakness if they substantially exceed the documented baseline.

## Intended Hackathon Deliverable

The strongest deliverable would be a measured result of the form:

> N colluding malicious nodes can use Bloom-guided attraction, suppression, and recovery-state effects to reconstruct X% of subtree memberships and Y% of spanning-tree edges in a Z-node network under specified conditions, with attack quality strongly dependent on placement, network size, and scenario dynamics.

That would convert a design concern into a concrete, reproducible privacy finding.

## Bottom Line

This research is most valuable if it demonstrates a **practical exploit path** from currently unaudited Bloom-filter reachability claims to **active network mapping through discovery and recovery manipulation**.

The right claim is not “FIPS lacks anonymity.”

The right claim is:

> FIPS may currently allow a small coalition of malicious nodes to exploit Bloom-guided routing, discovery, and recovery behavior in order to amplify their visibility and infer meaningful network structure beyond the documented privacy baseline, with the strongest current evidence showing substantial reconstruction under favorable clustered suppression-dominated conditions rather than a universal effect across all placements or disturbance regimes.
