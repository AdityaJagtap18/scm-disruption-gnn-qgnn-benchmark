"""Oversquashing diagnostics: a MEASURED Jacobian-based sensitivity-by-hop-
distance analysis (the model's actual gradient flow), reported alongside
(never merged with) the STRUCTURAL PROXIES from `graph_topology.py`.

The sensitivity measurement follows Alon & Yahav (2021, "On the Bottleneck
of Graph Neural Networks") and Topping et al. (2022): if a receiver node's
output embedding has near-zero gradient with respect to a sender node's
input features, that sender's information was effectively squashed out by
the time it reached the receiver, regardless of how many layers formally
connect them. This is computed directly via autograd on the existing,
unmodified `model.encode(...)` -- no changes to any encoder are needed,
since `encode()` already returns tensors that support backward().
"""
from __future__ import annotations

import torch

from . import graph_topology as gt


def jacobian_sensitivity(
    model: torch.nn.Module,
    x_dict: dict[str, torch.Tensor],
    edge_index_dict: dict[tuple[str, str, str], torch.Tensor],
    receiver_type: str,
    receiver_idx: int,
    sender_type: str,
    sender_idx: int,
) -> float:
    """sum(|d h_receiver[receiver_idx] / d x_sender[sender_idx]|) across
    the receiver's embedding dimensions and the sender's input-feature
    dimensions -- a scalar sensitivity score. 0.0 (to float precision)
    means that sender's features have no detectable influence on that
    receiver's embedding at the model's current weights.
    """
    was_training = model.training
    model.eval()
    x_dict = {nt: x.clone().detach().requires_grad_(nt == sender_type) for nt, x in x_dict.items()}
    h_dict = model.encode(x_dict, edge_index_dict)
    if receiver_type not in h_dict:
        raise ValueError(f"receiver_type {receiver_type!r} not among encode() outputs {list(h_dict.keys())}")
    receiver_vec = h_dict[receiver_type][receiver_idx]
    target = receiver_vec.sum()
    grads = torch.autograd.grad(target, x_dict[sender_type], retain_graph=False, allow_unused=True)[0]
    if was_training:
        model.train()
    if grads is None:
        return 0.0
    return float(grads[sender_idx].abs().sum().item())


def sensitivity_by_hop_distance(
    model: torch.nn.Module,
    x_dict: dict[str, torch.Tensor],
    edge_index_dict: dict[tuple[str, str, str], torch.Tensor],
    topology,
    receiver_type: str = "supplier",
    receiver_local_id: int = 0,
    max_hop: int = 6,
    max_senders_per_hop: int = 15,
    seed: int = 0,
) -> dict:
    """For one fixed receiver node, measures sensitivity to sender nodes
    sampled at each hop distance 1..max_hop (BFS distance in the combined
    structural graph). Returns per-hop mean/max sensitivity -- the
    MEASURED counterpart to `graph_topology`'s structural proxies.
    Expected (literature) pattern under oversquashing: sensitivity decays
    toward 0 well before `max_hop`, faster than the graph's actual
    diameter would suggest is topologically necessary.
    """
    g = gt.build_global_structural_graph(topology)
    receiver_key = f"{receiver_type}:{receiver_local_id}"
    hop_distances = gt.bfs_hop_distances(g, receiver_key)

    rng = torch.Generator().manual_seed(seed)
    report = {"receiver": receiver_key, "max_hop_requested": max_hop, "by_hop": []}
    for hop in range(1, max_hop + 1):
        candidates_by_type: dict[str, list[int]] = {}
        for node_key, d in hop_distances.items():
            if d != hop:
                continue
            node_type, local_id = node_key.split(":", 1)
            candidates_by_type.setdefault(node_type, []).append(int(local_id))

        sensitivities = []
        for sender_type, candidates in candidates_by_type.items():
            if sender_type not in x_dict:
                continue
            if len(candidates) > max_senders_per_hop:
                perm = torch.randperm(len(candidates), generator=rng)[:max_senders_per_hop]
                candidates = [candidates[i] for i in perm.tolist()]
            for sender_idx in candidates:
                s = jacobian_sensitivity(
                    model, x_dict, edge_index_dict,
                    receiver_type=receiver_type, receiver_idx=receiver_local_id,
                    sender_type=sender_type, sender_idx=sender_idx,
                )
                sensitivities.append(s)

        if sensitivities:
            report["by_hop"].append({
                "hop": hop,
                "n_sampled_senders": len(sensitivities),
                "mean_sensitivity": float(sum(sensitivities) / len(sensitivities)),
                "max_sensitivity": float(max(sensitivities)),
                "min_sensitivity": float(min(sensitivities)),
            })
        else:
            report["by_hop"].append({"hop": hop, "n_sampled_senders": 0, "mean_sensitivity": None, "max_sensitivity": None, "min_sensitivity": None})
    return report


def sensitivity_decay_summary(report: dict) -> dict:
    """Headline question: does measured sensitivity decay to ~0 at a hop
    distance *smaller* than the number of conv layers would suggest is
    necessary? (A node outside an L-layer model's receptive field
    SHOULD have exactly 0 sensitivity -- that's expected, not
    oversquashing. Oversquashing is sensitivity collapsing to ~0 WITHIN
    the receptive field, i.e. at hop <= num_layers.)
    """
    by_hop = [h for h in report["by_hop"] if h["mean_sensitivity"] is not None]
    if not by_hop:
        return {"has_data": False}
    nonzero_hops = [h["hop"] for h in by_hop if h["mean_sensitivity"] > 1e-8]
    return {
        "has_data": True,
        "max_hop_with_nonzero_sensitivity": max(nonzero_hops) if nonzero_hops else 0,
        "mean_sensitivity_by_hop": {h["hop"]: h["mean_sensitivity"] for h in by_hop},
    }


def run_oversquashing_analysis(
    model: torch.nn.Module,
    x_dict: dict[str, torch.Tensor],
    edge_index_dict: dict[tuple[str, str, str], torch.Tensor],
    topology,
    num_layers: int,
    receiver_type: str = "supplier",
    receiver_local_id: int = 0,
    structural_pair_sample: list[tuple[str, str]] | None = None,
) -> dict:
    """Combines the measured sensitivity-by-hop analysis with the
    structural proxies from `graph_topology.py`, keeping them in
    separate top-level keys so a report consumer cannot accidentally
    treat a structural proxy as a measurement.
    """
    g = gt.build_global_structural_graph(topology)
    sensitivity_report = sensitivity_by_hop_distance(
        model, x_dict, edge_index_dict, topology,
        receiver_type=receiver_type, receiver_local_id=receiver_local_id, max_hop=max(num_layers + 2, 4),
    )
    structural_proxy = {
        "degree_stats": gt.degree_stats(g),
        "connectivity_summary": gt.connectivity_summary(g),
        "algebraic_connectivity_fiedler_value": gt.algebraic_connectivity_proxy(g),
    }
    if structural_pair_sample:
        structural_proxy["sampled_effective_resistance"] = gt.sampled_effective_resistance(g, structural_pair_sample)

    return {
        "num_layers": num_layers,
        "measured": {
            "sensitivity_by_hop": sensitivity_report,
            "sensitivity_decay_summary": sensitivity_decay_summary(sensitivity_report),
        },
        "structural_proxy": structural_proxy,
    }
