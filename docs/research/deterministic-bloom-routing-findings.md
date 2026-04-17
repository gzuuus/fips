# Deterministic Bloom Routing Findings

## Purpose

This document records the first deterministic adversarial test results derived from the experimental path in [`research.md`](../../research.md:443), with emphasis on the Bloom-guided routing manipulation thesis stated in [`research.md`](../../research.md:504).

The goal of this first round was not full topology-reconstruction measurement yet. It was to determine whether the **attack building blocks are materially realizable** in the current implementation.

## Scope of This Deterministic Test Set

This deterministic set now covers four adversarial cases:

1. false-positive Bloom attraction,
2. false-negative Bloom suppression,
3. identity-cache-gated recovery after [`CoordsRequired`](../../src/node/handlers/session.rs:995),
4. identity-cache-gated recovery after [`PathBroken`](../../src/node/handlers/session.rs:1056).

These cases correspond directly to the Phase 1 recommendations in [`research.md`](../../research.md:449), especially malicious filter generation and suppression / false-negative experiments.

## Test Environment

- Test module: [`src/node/tests/routing.rs`](../../src/node/tests/routing.rs:1)
- Test modules: [`src/node/tests/routing.rs`](../../src/node/tests/routing.rs:1), [`src/node/tests/session.rs`](../../src/node/tests/session.rs:938)
- Execution mode: `cargo test --no-default-features ...`
- Reason for `--no-default-features`: avoids the default BLE feature path that requires system `dbus` development packages during local test execution from [`Cargo.toml`](../../Cargo.toml:12)

Executed commands:

```bash
cargo test --no-default-features test_routing_false_positive_bloom_attraction -- --nocapture
cargo test --no-default-features test_routing_false_negative_bloom_suppression -- --nocapture
cargo test --no-default-features test_coords_required_recovery_depends_on_identity_cache -- --nocapture
cargo test --no-default-features test_path_broken_recovery_depends_on_identity_cache -- --nocapture
```

## Implemented Test Cases

### 1. False-Positive Bloom Attraction

Implemented in [`test_routing_false_positive_bloom_attraction()`](../../src/node/tests/routing.rs:485).

#### Setup

- A local node has two peers:
  - one honest advertising peer,
  - one malicious peer.
- The destination coordinate is cached.
- The honest peer initially advertises the destination in its inbound Bloom filter.
- The malicious peer later forges Bloom membership for the same destination.

#### Assertion Logic

- Baseline: [`Node::find_next_hop()`](../../src/node/mod.rs:1586) should select the honest advertising peer.
- Adversarial case: after the malicious Bloom update, [`Node::find_next_hop()`](../../src/node/mod.rs:1586) should switch to the malicious peer.

#### Result

**Confirmed.** The forged Bloom membership changed next-hop selection from the honest peer to the malicious peer.

#### Interpretation

This is direct deterministic evidence that unaudited Bloom semantics can steer routing decisions, supporting the main exploitability claim in [`research.md`](../../research.md:510).

More specifically, it shows:

- a malicious peer does not need to break cryptographic integrity,
- it only needs to manipulate reachability semantics,
- and that manipulation is sufficient to redirect control-plane choice.

### 2. False-Negative Bloom Suppression

Implemented in [`test_routing_false_negative_bloom_suppression()`](../../src/node/tests/routing.rs:552).

#### Setup

- A local node has:
  - one honest upstream peer,
  - one shortcut/transit peer.
- The destination coordinates are cached.
- The shortcut peer initially advertises the destination in its Bloom filter.
- That Bloom advertisement is then removed.

#### Assertion Logic

- Before suppression, [`destination_in_filters()`](../../src/node/mod.rs:1680) should show only the shortcut peer as advertising the destination.
- After suppression, [`destination_in_filters()`](../../src/node/mod.rs:1680) should return no advertising peers.
- Routing should still succeed if greedy tree fallback from [`TreeState::find_next_hop()`](../../src/tree/state.rs:217) can use the cached destination coordinates.

#### Result

**Partially confirmed.** Suppression successfully removed the advertised shortcut from the Bloom-visible candidate set, but did **not** cause total reachability failure in this topology.

Instead:

- the Bloom-guided shortcut disappeared,
- but routing persisted through greedy tree fallback,
- and the next hop remained usable because cached coordinates still permitted a valid path.

#### Interpretation

This does not yet prove complete denial in the tested shape. It does prove that Bloom suppression can:

- alter the observable advertised route set,
- remove shortcut visibility,
- and change how the forwarding decision is justified.

That is still valuable for the research thesis because the privacy question is not only “can the attacker fully disconnect traffic?” but also “can the attacker **bias path selection and observation opportunities**?”

### 3. Identity-Cache-Gated Recovery After `CoordsRequired`

Implemented in [`test_coords_required_recovery_depends_on_identity_cache()`](../../src/node/tests/session.rs:970).

#### Setup

- A deterministic three-node chain establishes a session from source to destination through a transit node.
- The source receives a synthetic [`CoordsRequired`](../../src/node/handlers/session.rs:995) error from the transit node.
- The scenario is executed twice:
  - once with the destination identity still present in the source cache,
  - once after clearing the relevant identity cache state.

#### Assertion Logic

- With identity present, [`has_cached_identity()`](../../src/node/mod.rs:1487) should permit [`maybe_initiate_lookup()`](../../src/node/handlers/discovery.rs:430), producing one pending lookup.
- With identity absent, discovery should be skipped even though the same recovery signal is received.
- In both cases, the source should still reset the session warmup counter, proving the divergence is specifically in repair initiation rather than generic signal handling.

#### Result

**Confirmed.** [`CoordsRequired`](../../src/node/handlers/session.rs:995) produces divergent recovery behavior based solely on destination identity-cache state.

#### Interpretation

This demonstrates a genuine recovery-state dependency: the same external routing failure signal leads either to active rediscovery or to local recovery suppression, depending on hidden cached identity state.

### 4. Identity-Cache-Gated Recovery After `PathBroken`

Implemented in [`test_path_broken_recovery_depends_on_identity_cache()`](../../src/node/tests/session.rs:1033).

#### Setup

- The same three-node chain establishes a source→destination session.
- The source is given cached destination coordinates.
- A synthetic [`PathBroken`](../../src/node/handlers/session.rs:1056) error is then injected from the transit node.
- The scenario is run with and without destination identity cache state.

#### Assertion Logic

- [`handle_path_broken()`](../../src/node/handlers/session.rs:1056) should always invalidate cached destination coordinates.
- Only the identity-cached case should trigger rediscovery via [`maybe_initiate_lookup()`](../../src/node/handlers/discovery.rs:430).
- Both branches should reset the session warmup counter, isolating the difference to discovery initiation.

#### Result

**Confirmed.** [`PathBroken`](../../src/node/handlers/session.rs:1056) always clears cached coordinates, but only triggers rediscovery when [`has_cached_identity()`](../../src/node/mod.rs:1487) is true.

#### Interpretation

This is the stronger deterministic finding from the second round: a path failure can be turned into a sharper repair dead zone when the destination identity is absent, because the node loses both its stale coordinates and its ability to start proof-verifiable rediscovery.

### 5. Reverse-Path Ownership Overrides Originator Acceptance

Implemented in [`test_response_reverse_path_ownership_overrides_originator_acceptance()`](../../src/node/tests/discovery.rs:167).

#### Setup

- A node is prepared with the target identity already present in its cache, so originator-side proof verification would be possible.
- A synthetic [`LookupResponse`](../../src/node/handlers/discovery.rs:104) is then delivered while a matching [`RecentRequest`](../../src/node/mod.rs:190) entry already exists for the same `request_id`.
- That entry points at a different reverse-path peer, simulating prior reverse-path ownership established by an earlier request arrival.

#### Assertion Logic

- [`handle_lookup_response()`](../../src/node/handlers/discovery.rs:104) should treat the node as transit as soon as [`recent_requests`](../../src/node/mod.rs:190) contains the `request_id`.
- The response should increment transit forwarding state rather than originator acceptance state.
- No coordinates should be cached locally even though the node holds the target identity needed to verify the proof.

#### Result

**Confirmed.** Reverse-path ownership takes precedence over originator acceptance: a matching [`RecentRequest`](../../src/node/mod.rs:190) entry forces transit semantics and suppresses local acceptance.

#### Interpretation

This is the first deterministic confirmation that discovery behavior is controlled by local reverse-path state ownership, not just proof validity. A node that could otherwise accept and verify a response will instead forward-and-drop from its own perspective when the `request_id` is already claimed by transit state.

### 6. Duplicate Lookup Responses Are Suppressed After First Reverse-Path Forward

Implemented in [`test_duplicate_lookup_response_is_dropped_after_first_reverse_path_forward()`](../../src/node/tests/discovery.rs:219).

#### Setup

- A node is given a single [`RecentRequest`](../../src/node/mod.rs:190) entry for a synthetic response `request_id`.
- The same valid response is then delivered twice from the same sender.

#### Assertion Logic

- The first arrival should be forwarded along the owned reverse path and mark [`RecentRequest::response_forwarded`](../../src/node/mod.rs:201).
- The second arrival should still be counted as received, but must not be forwarded again.
- Transit duplicate handling must not fall through into originator acceptance or local route caching.

#### Result

**Confirmed.** Once a response has been forwarded once for a given reverse-path entry, later duplicates are dropped rather than re-forwarded or locally accepted.

#### Interpretation

This shows that response handling has a deterministic “single winner” property per reverse-path state entry. In convergent or racing conditions, whichever branch first claims the forwarding slot suppresses later arrivals, which is exactly the kind of ownership-sensitive behavior relevant to topology observation and branch inference.

### 7. First Convergent Request Arrival Wins Reverse-Path Ownership

Implemented in [`test_convergent_request_race_sets_reverse_path_owner_and_suppresses_losing_response()`](../../src/node/tests/discovery.rs:626).

#### Setup

- A node receives the same [`LookupRequest`](../../src/protocol/discovery.rs:15) twice from two different upstream branches using the same `request_id`.
- The first arrival represents the branch that wins reverse-path ownership; the second arrival represents a convergent loser reaching the same node later.
- A valid [`LookupResponse`](../../src/protocol/discovery.rs:155) is then delivered twice for that same `request_id` to model the resulting response race.

#### Assertion Logic

- The first request arrival should populate [`recent_requests`](../../src/node/mod.rs:190) with the winning branch as `from_peer`.
- The second request arrival should increment [`req_duplicate`](../../src/node/stats.rs:349) rather than replacing the reverse path.
- The first response arrival should increment [`resp_forwarded`](../../src/node/stats.rs:352), set [`RecentRequest::response_forwarded`](../../src/node/mod.rs:198), and avoid local acceptance.
- The later response arrival should increment [`resp_received`](../../src/node/stats.rs:351) but must not increment [`resp_forwarded`](../../src/node/stats.rs:352) again.

#### Result

**Confirmed.** In the deterministic convergent race, the first request arrival owns the reverse path, the losing request is counted as a duplicate, and later duplicate responses are suppressed after the winner forwards once.

#### Interpretation

This extends the earlier synthetic ownership result into a minimal live race structure: branch order alone is enough to lock in reverse-path ownership and produce measurable winner/loser counter divergence. That is a stronger bridge from “ownership-sensitive discovery exists” to “ownership-sensitive discovery can be exploited by placement and timing.”

### 8. Bloom Suppression + `PathBroken` Compose into Identity-Gated Recovery Divergence

Implemented in [`test_bloom_suppression_then_path_broken_drives_identity_gated_discovery_outcomes()`](../../src/node/tests/session.rs:1156).

#### Setup

- A three-node chain is established with a live session from the source to the destination using the transit node as the normal next hop.
- The source then clears the transit peer's Bloom advertisement for the destination, reproducing the candidate-set suppression from [`test_routing_false_negative_bloom_suppression()`](../../src/node/tests/routing.rs:552) while preserving greedy tree fallback.
- A synthetic [`PathBroken`](../../src/protocol/session.rs:980) is injected from the transit node after suppression, and the scenario is run once with the destination identity cached and once with the identity cache cleared.

#### Assertion Logic

- Bloom suppression should erase the destination from [`destination_in_filters()`](../../src/node/mod.rs:1680) while [`Node::find_next_hop()`](../../src/node/mod.rs:1586) still returns the same transit peer via tree fallback.
- In both branches, [`handle_path_broken()`](../../src/node/handlers/session.rs:1056) should invalidate cached coordinates and increment the path-broken error counter.
- In the cached-identity branch, recovery should continue far enough to observe a discovery Bloom miss, proving that the post-failure path reaches [`maybe_initiate_lookup()`](../../src/node/handlers/discovery.rs:430) even though no peer still advertises the destination.
- In the uncached branch, recovery should stop before that discovery pre-check, producing no lookup attempt and no Bloom-miss observation.
- A synthetic proof-valid [`LookupResponse`](../../src/protocol/discovery.rs:155) can then be accepted by the cached branch as originator behavior, restoring coordinates after the chained failure.

#### Result

**Confirmed.** The same Bloom-suppressed `PathBroken` event produces measurably different recovery outcomes depending on hidden identity-cache state: the cached branch reaches discovery and records a Bloom miss, while the uncached branch stalls earlier and never enters discovery logic.

#### Interpretation

This is the first deterministic composition proof across the three mechanism families. Bloom manipulation shapes visibility, induced failure clears working coordinates, and hidden local state decides whether the node even gets as far as discovery. The result is not merely “recovery may differ,” but “routing suppression and recovery gating compose into distinct observable post-failure states,” which is much closer to the exploit path needed for topology inference.

## Summary of Findings

### What This Test Round Confirms

The deterministic evidence currently supports these claims:

1. **False-positive attraction is feasible.**
   A malicious peer can attract routing by forging Bloom membership, as shown in [`test_routing_false_positive_bloom_attraction()`](../../src/node/tests/routing.rs:485).

2. **False-negative suppression changes candidate visibility.**
   Removing a Bloom advertisement changes the peer set returned by [`destination_in_filters()`](../../src/node/mod.rs:1680), as shown in [`test_routing_false_negative_bloom_suppression()`](../../src/node/tests/routing.rs:552).

3. **Suppression impact is topology-dependent.**
   In the current deterministic shape, suppression changes routing semantics without fully breaking reachability because [`Node::find_next_hop()`](../../src/node/mod.rs:1586) falls back to [`TreeState::find_next_hop()`](../../src/tree/state.rs:217).

4. **Recovery is gated by hidden identity-cache state.**
   Both [`handle_coords_required()`](../../src/node/handlers/session.rs:995) and [`handle_path_broken()`](../../src/node/handlers/session.rs:1056) only initiate discovery when [`has_cached_identity()`](../../src/node/mod.rs:1487) succeeds, as shown in [`src/node/tests/session.rs`](../../src/node/tests/session.rs:970).

5. **`PathBroken` creates a sharper failure surface than plain suppression alone.**
   In the uncached branch, [`handle_path_broken()`](../../src/node/handlers/session.rs:1056) removes stale coordinates and then skips rediscovery, producing a deterministic repair dead zone rather than mere candidate-set distortion.

6. **Discovery response handling is ownership-sensitive.**
   A matching [`RecentRequest`](../../src/node/mod.rs:190) entry causes [`handle_lookup_response()`](../../src/node/handlers/discovery.rs:104) to prefer reverse-path transit behavior over originator acceptance, even when proof verification would otherwise succeed.

7. **Duplicate discovery responses have a single forward winner.**
   Once [`RecentRequest::response_forwarded`](../../src/node/mod.rs:201) is set, later copies of the same response are suppressed rather than re-forwarded, giving convergent discovery paths deterministic winner/loser semantics.

8. **Convergent request races deterministically assign reverse-path ownership to the first arrival.**
   The winning branch fixes [`RecentRequest::from_peer`](../../src/node/mod.rs:191), the losing branch increments duplicate counters, and later response handling follows that ownership decision, as shown in [`test_convergent_request_race_sets_reverse_path_owner_and_suppresses_losing_response()`](../../src/node/tests/discovery.rs:626).

9. **Bloom suppression, induced failure, and recovery gating already compose into distinct deterministic post-failure outcomes.**
   The cached branch records a discovery Bloom miss after [`PathBroken`](../../src/node/handlers/session.rs:1056), while the uncached branch never reaches that stage at all, as shown in [`test_bloom_suppression_then_path_broken_drives_identity_gated_discovery_outcomes()`](../../src/node/tests/session.rs:1156).

### What This Test Round Does Not Yet Prove

This first round does **not** yet establish:

- full discovery suppression,
- sustained denial under larger topologies,
- recovery amplification after induced breakage in larger or more competitive topologies,
- partial topology reconstruction percentages,
- or whether attacker-controlled branch selection can be forced in a full multi-node live topology rather than only in synthetic or minimally constructed convergent races.

It also does not yet quantify:

- how often identity-cache absence occurs under realistic churn,
- whether Bloom steering can reliably force traffic into the `CoordsRequired` / `PathBroken` branch at scale,
- how often composed Bloom-suppression-plus-failure scenarios create discovery-visible versus discovery-silent outcomes under realistic churn,
- or how much additional observer advantage these state-dependent recovery failures create in emulated topologies.

Those remain for the next phases described in [`research.md`](../../research.md:459).

## Research Value

These findings already refine the thesis in a useful way.

The strongest current phrasing is:

> Bloom manipulation already yields deterministic **path steering** and **control-plane visibility distortion**; recovery handling adds a second lever, where the same induced failure can either trigger discovery-visible repair logic or collapse into a **state-dependent repair dead zone**; and discovery response handling adds a third lever, where **reverse-path state ownership** determines whether a proof-bearing response is accepted, forwarded, or suppressed.

The newest hybrid result sharpens the composition claim: suppression and induced failure can push one branch into discovery-observable failure accounting while another branch halts earlier due only to hidden identity state. The convergent-race result separately sharpens the discovery lever further: ownership is not merely present as local state, but is awarded by first-arrival ordering and preserved across later response suppression.

That refinement is consistent with the broader claim in [`research.md`](../../research.md:504): the most defensible privacy finding is not necessarily total breakage, but **amplified adversarial visibility through routing, discovery, and recovery manipulation**.

## Recommended Immediate Next Step

With one hybrid composition path now confirmed, the next step should move from “does it compose?” to “how often and how strongly does it compose?” from [`docs/research/novel-vulnerability-hypotheses.md`](novel-vulnerability-hypotheses.md:133):

- metric-oriented variants of the new hybrid scenario that count discovery-visible versus discovery-silent failure outcomes,
- dependence on [`recent_requests`](../../src/node/mod.rs:190) under richer packet races than the current minimal first-arrival test,
- and whether manipulated routing / timing can selectively suppress proof-bearing responses or alter origin-vs-transit behavior in topologies with competing branches.

After that, the most useful progression is metric-oriented expansion:

- count recovery success and failure rates,
- count path shifts after induced recovery,
- count how often hidden identity state determines whether a failure becomes discovery-visible,
- then move toward larger emulation runs from [`research.md`](../../research.md:459).
