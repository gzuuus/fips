"""Topology-inference scoring for chaos simulation outputs.

Phase 2 uses already-collected artifacts to estimate how much tree structure an
observer or coalition could reconstruct from disturbed control-plane visibility.
"""

from __future__ import annotations

import json
import os
import re
from collections import defaultdict
from dataclasses import dataclass
from glob import glob


@dataclass
class ObserverMetrics:
    node_id: str
    triggers: int = 0
    initiated: int = 0
    succeeded: int = 0
    bloom_miss: int = 0
    backoff: int = 0
    dedup: int = 0
    timeout: int = 0
    parent_switches: int = 0
    peer_removals: int = 0
    handshake_timeouts: int = 0
    warnings: int = 0
    errors: int = 0

    @property
    def pressure_score(self) -> int:
        return (
            self.triggers * 5
            + self.initiated * 4
            + self.succeeded * 4
            + self.bloom_miss * 3
            + self.backoff * 2
            + self.parent_switches
            + self.peer_removals
        )


def _parse_metadata(path: str) -> dict[str, set[str]]:
    adjacency: dict[str, set[str]] = defaultdict(set)
    in_adjacency = False
    with open(path) as f:
        for raw in f:
            line = raw.rstrip("\n")
            if line == "adjacency:":
                in_adjacency = True
                continue
            if in_adjacency and not line.startswith("  "):
                break
            if not in_adjacency or not line.strip():
                continue
            left, right = line.strip().split(":", 1)
            node_id = left.split(" ", 1)[0]
            peers = [p.strip() for p in right.split(",") if p.strip()]
            for peer in peers:
                adjacency[node_id].add(peer)
    return dict(adjacency)


def _parse_per_node_analysis(path: str) -> dict[str, ObserverMetrics]:
    metrics: dict[str, ObserverMetrics] = {}
    with open(path) as f:
        for raw in f:
            line = raw.strip()
            if not line or line.startswith("===") or line.startswith("source |") or line.startswith("------"):
                continue
            parts = [p.strip() for p in line.split("|")]
            if len(parts) != 13:
                continue
            source = parts[0]
            node_id = source.split("-")[-1]
            metrics[node_id] = ObserverMetrics(
                node_id=node_id,
                triggers=int(parts[1]),
                initiated=int(parts[2]),
                succeeded=int(parts[3]),
                bloom_miss=int(parts[4]),
                backoff=int(parts[5]),
                dedup=int(parts[6]),
                timeout=int(parts[7]),
                parent_switches=int(parts[8]),
                peer_removals=int(parts[9]),
                handshake_timeouts=int(parts[10]),
                warnings=int(parts[11]),
                errors=int(parts[12]),
            )
    return metrics


def _load_tree_snapshot(path: str) -> dict[str, dict]:
    with open(path) as f:
        return json.load(f)


def _load_tree_snapshots(result_dir: str) -> list[tuple[str, dict[str, dict]]]:
    snapshots = []
    for path in sorted(glob(os.path.join(result_dir, "tree-snapshot-*.json"))):
        label = os.path.basename(path).removeprefix("tree-snapshot-").removesuffix(".json")
        snapshots.append((label, _load_tree_snapshot(path)))
    return snapshots


def _tree_parent_map(tree_snapshot: dict[str, dict]) -> tuple[dict[str, str | None], dict[str, str]]:
    addr_to_id = {
        node["my_node_addr"]: node_id for node_id, node in tree_snapshot.items()
    }
    parents: dict[str, str | None] = {}
    for node_id, node in tree_snapshot.items():
        parent_addr = node.get("parent")
        if node.get("is_root"):
            parents[node_id] = None
        else:
            parents[node_id] = addr_to_id.get(parent_addr)
    return parents, addr_to_id


def _tree_edges(parents: dict[str, str | None]) -> set[tuple[str, str]]:
    return {
        (parent, node_id)
        for node_id, parent in parents.items()
        if parent is not None
    }


def _subtree_memberships(parents: dict[str, str | None]) -> set[tuple[str, str]]:
    children: dict[str, list[str]] = defaultdict(list)
    roots: list[str] = []
    for node_id, parent in parents.items():
        if parent is None:
            roots.append(node_id)
            continue
        children[parent].append(node_id)

    memberships: set[tuple[str, str]] = set()

    def walk(node_id: str) -> set[str]:
        descendants: set[str] = set()
        for child in children.get(node_id, []):
            descendants.add(child)
            descendants.update(walk(child))
        for desc in descendants:
            memberships.add((node_id, desc))
        return descendants

    for root in roots:
        walk(root)
    return memberships


def _observer_visible_edges(
    observer_id: str,
    tree_snapshot: dict[str, dict],
    addr_to_id: dict[str, str],
) -> set[tuple[str, str]]:
    visible: set[tuple[str, str]] = set()
    observer = tree_snapshot.get(observer_id, {})
    peers = observer.get("peers", [])
    for peer in peers:
        coord_path = peer.get("coords", [])
        ids = [addr_to_id.get(addr) for addr in coord_path]
        ids = [node_id for node_id in ids if node_id is not None]
        if not ids:
            continue
        for child, parent in zip(ids, ids[1:]):
            visible.add((parent, child))
    return visible


def _observer_visible_subtrees(
    observer_id: str,
    tree_snapshot: dict[str, dict],
    addr_to_id: dict[str, str],
) -> set[tuple[str, str]]:
    visible: set[tuple[str, str]] = set()
    observer = tree_snapshot.get(observer_id, {})
    peers = observer.get("peers", [])
    for peer in peers:
        coord_path = peer.get("coords", [])
        ids = [addr_to_id.get(addr) for addr in coord_path]
        ids = [node_id for node_id in ids if node_id is not None]
        if not ids:
            continue
        node_id = ids[0]
        for ancestor in ids[1:]:
            visible.add((ancestor, node_id))
    return visible


def _ratio(numerator: int, denominator: int) -> float:
    if denominator == 0:
        return 0.0
    return numerator / denominator


def _default_coalition_sizes(node_count: int) -> tuple[int, ...]:
    """Return a compact, size-aware coalition ladder for threshold checks."""
    if node_count >= 64:
        return (1, 3, 5, 8, 11, 21, 24)
    if node_count >= 32:
        return (1, 3, 5, 8, 11)
    if node_count >= 24:
        return (1, 3, 5, 8)
    return (1, 3, 5)


def score_result_dir(result_dir: str) -> dict:
    metadata_path = os.path.join(result_dir, "metadata.txt")
    per_node_path = os.path.join(result_dir, "analysis-per-node.txt")
    tree_path = os.path.join(result_dir, "tree-snapshot-final.json")

    if not (os.path.exists(metadata_path) and os.path.exists(per_node_path) and os.path.exists(tree_path)):
        raise FileNotFoundError(
            f"Missing required artifacts in {result_dir}: metadata.txt, analysis-per-node.txt, tree-snapshot-final.json"
        )

    adjacency = _parse_metadata(metadata_path)
    observer_metrics = _parse_per_node_analysis(per_node_path)
    tree_snapshot = _load_tree_snapshot(tree_path)
    tree_snapshots = _load_tree_snapshots(result_dir)
    if not tree_snapshots:
        tree_snapshots = [("final", tree_snapshot)]
    parents, addr_to_id = _tree_parent_map(tree_snapshot)
    true_edges = _tree_edges(parents)
    true_subtrees = _subtree_memberships(parents)

    observers = []
    for node_id in sorted(tree_snapshot):
        metrics = observer_metrics.get(node_id, ObserverMetrics(node_id=node_id))
        visible_edges: set[tuple[str, str]] = set()
        visible_subtrees: set[tuple[str, str]] = set()
        snapshot_labels: list[str] = []
        for label, snapshot in tree_snapshots:
            if node_id not in snapshot:
                continue
            _, snapshot_addr_to_id = _tree_parent_map(snapshot)
            visible_edges.update(_observer_visible_edges(node_id, snapshot, snapshot_addr_to_id))
            visible_subtrees.update(_observer_visible_subtrees(node_id, snapshot, snapshot_addr_to_id))
            snapshot_labels.append(label)
        observers.append(
            {
                "node_id": node_id,
                "pressure_score": metrics.pressure_score,
                "metrics": metrics.__dict__,
                "visible_in_snapshots": snapshot_labels,
                "visible_tree_edges": sorted(visible_edges),
                "visible_subtree_memberships": sorted(visible_subtrees),
                "edge_recall": _ratio(len(visible_edges & true_edges), len(true_edges)),
                "subtree_recall": _ratio(len(visible_subtrees & true_subtrees), len(true_subtrees)),
                "adjacency_degree": len(adjacency.get(node_id, set())),
                "tree_depth": tree_snapshot[node_id].get("depth", 0),
            }
        )

    observers.sort(
        key=lambda o: (
            -o["pressure_score"],
            -o["edge_recall"],
            -o["subtree_recall"],
            o["node_id"],
        )
    )

    coalition_scores = []
    for coalition_size in _default_coalition_sizes(len(tree_snapshot)):
        coalition = observers[: min(coalition_size, len(observers))]
        coalition_edges: set[tuple[str, str]] = set()
        coalition_subtrees: set[tuple[str, str]] = set()
        for observer in coalition:
            coalition_edges.update(tuple(e) for e in observer["visible_tree_edges"])
            coalition_subtrees.update(tuple(s) for s in observer["visible_subtree_memberships"])
        coalition_scores.append(
            {
                "size": coalition_size,
                "members": [o["node_id"] for o in coalition],
                "combined_pressure": sum(o["pressure_score"] for o in coalition),
                "edge_recall": _ratio(len(coalition_edges & true_edges), len(true_edges)),
                "subtree_recall": _ratio(len(coalition_subtrees & true_subtrees), len(true_subtrees)),
            }
        )

    return {
        "result_dir": result_dir,
        "snapshot_labels": [label for label, _ in tree_snapshots],
        "node_count": len(tree_snapshot),
        "true_tree_edge_count": len(true_edges),
        "true_subtree_membership_count": len(true_subtrees),
        "top_observers": observers[:5],
        "coalitions": coalition_scores,
    }


def _format_ratio(value: float) -> str:
    return f"{value * 100:.1f}%"


def write_score_report(result_dir: str) -> dict:
    score = score_result_dir(result_dir)
    path = os.path.join(result_dir, "topology-inference-report.txt")
    lines = [
        "=== Topology Inference Report ===",
        "",
        f"result_dir: {os.path.basename(result_dir)}",
        f"snapshots_used: {', '.join(score['snapshot_labels'])}",
        f"nodes: {score['node_count']}",
        f"true_tree_edges: {score['true_tree_edge_count']}",
        f"true_subtree_memberships: {score['true_subtree_membership_count']}",
        "",
        "Top observers:",
        "node | pressure | edge_recall | subtree_recall | snapshots | triggers | initiated | bloom_miss | backoff | parent_switches",
        "---- | -------- | ----------- | -------------- | --------- | -------- | --------- | ---------- | ------- | ---------------",
    ]

    for observer in score["top_observers"]:
        metrics = observer["metrics"]
        lines.append(
            " | ".join(
                [
                    observer["node_id"],
                    str(observer["pressure_score"]),
                    _format_ratio(observer["edge_recall"]),
                    _format_ratio(observer["subtree_recall"]),
                    ", ".join(observer["visible_in_snapshots"]),
                    str(metrics["triggers"]),
                    str(metrics["initiated"]),
                    str(metrics["bloom_miss"]),
                    str(metrics["backoff"]),
                    str(metrics["parent_switches"]),
                ]
            )
        )

    lines.extend([
        "",
        "Coalition scores:",
        "size | members | combined_pressure | edge_recall | subtree_recall",
        "---- | ------- | ----------------- | ----------- | --------------",
    ])

    for coalition in score["coalitions"]:
        lines.append(
            " | ".join(
                [
                    str(coalition["size"]),
                    ", ".join(coalition["members"]),
                    str(coalition["combined_pressure"]),
                    _format_ratio(coalition["edge_recall"]),
                    _format_ratio(coalition["subtree_recall"]),
                ]
            )
        )

    with open(path, "w") as f:
        f.write("\n".join(lines) + "\n")

    json_path = os.path.join(result_dir, "topology-inference-report.json")
    with open(json_path, "w") as f:
        json.dump(score, f, indent=2)

    return score


def main():
    import argparse

    parser = argparse.ArgumentParser(description="Score topology inference from a chaos result dir")
    parser.add_argument("result_dir", help="Path to a simulation result directory")
    args = parser.parse_args()

    score = write_score_report(args.result_dir)
    best = (
        max(
            score["coalitions"],
            key=lambda c: (c["edge_recall"], c["subtree_recall"], c["combined_pressure"], -c["size"]),
        )
        if score["coalitions"]
        else None
    )
    if best:
        print(
            f"Scored {os.path.basename(args.result_dir)}: "
            f"best size-{best['size']} coalition edge_recall={_format_ratio(best['edge_recall'])} "
            f"subtree_recall={_format_ratio(best['subtree_recall'])}"
        )



if __name__ == "__main__":
    main()
