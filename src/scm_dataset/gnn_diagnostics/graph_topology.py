"""Structural-proxy diagnostics for oversquashing: degree, connectivity,
diameter, algebraic connectivity (Fiedler value), and effective resistance
on the graph that actually determines message-passing reach.

IMPORTANT: every quantity in this module is a STRUCTURAL PROXY, not a
measurement of information loss in any specific trained model. The
literature (Topping et al. 2022 "Understanding over-squashing and
bottlenecks on graphs via curvature"; Alon & Yahav 2021 "On the Bottleneck
of Graph Neural Networks") treats low algebraic connectivity / high
effective resistance between distant nodes as *risk factors* for
oversquashing -- not proof that a given model actually loses information
over them. The measured counterpart (Jacobian-based sensitivity) lives in
`oversquashing.py`; this module's results are consumed as
`structural_proxy` entries in the final report, never as `measured`.

This project's graphs are bipartite-only (no relation has src==dst --
confirmed against `schema/edges.py::EDGE_ENDPOINTS`), so there is no
meaningful single-node-type subgraph to analyze message-passing reach on:
a message from one supplier to another always passes through at least one
intermediate node (a shared material/plant/procurement/region). This
module therefore builds one combined, homogeneous structural graph across
ALL node types (each node globally identified as f"{node_type}:{local_id}"
to avoid id collisions across types) from `GraphTopology`, since that is
the graph HeteroConv's message passing actually traverses.
"""
from __future__ import annotations

import networkx as nx


def build_global_structural_graph(topology) -> nx.Graph:
    """`topology`: a `hetero_graph.GraphTopology`. Builds an undirected,
    simple (non-multi) graph: each forward relation in
    `topology.edge_index_dict` contributes its edges once (the
    `rev_<relation>` keys are the same edges reversed, not new
    information, and are skipped to avoid double-counting degree/weight).
    """
    g = nx.Graph()
    for node_type, index_map in topology.node_index.items():
        for local_id in index_map.values():
            g.add_node(f"{node_type.value}:{local_id}")

    for (src_type, rel, dst_type), edge_index in topology.edge_index_dict.items():
        if rel.startswith("rev_"):
            continue
        src_idx = edge_index[0].tolist()
        dst_idx = edge_index[1].tolist()
        for s, d in zip(src_idx, dst_idx):
            g.add_edge(f"{src_type}:{s}", f"{dst_type}:{d}")
    return g


def degree_stats(g: nx.Graph) -> dict:
    degrees = [d for _, d in g.degree()]
    if not degrees:
        return {"n_nodes": 0, "n_edges": 0, "mean_degree": float("nan"), "min_degree": float("nan"), "max_degree": float("nan")}
    return {
        "n_nodes": g.number_of_nodes(),
        "n_edges": g.number_of_edges(),
        "mean_degree": float(sum(degrees) / len(degrees)),
        "min_degree": int(min(degrees)),
        "max_degree": int(max(degrees)),
    }


def connectivity_summary(g: nx.Graph) -> dict:
    """Connected-component structure and, for the largest component, its
    diameter -- the longest shortest path any message would need to
    travel, an upper bound on how many layers are needed for any two
    nodes in that component to influence each other at all (independent
    of whether that influence then actually survives at a measurable
    magnitude, which is the Jacobian question `oversquashing.py` answers).
    """
    components = list(nx.connected_components(g))
    largest = max(components, key=len) if components else set()
    result = {
        "n_connected_components": len(components),
        "largest_component_size": len(largest),
        "largest_component_fraction": (len(largest) / g.number_of_nodes()) if g.number_of_nodes() else float("nan"),
    }
    if len(largest) > 1:
        sub = g.subgraph(largest)
        try:
            result["largest_component_diameter"] = int(nx.diameter(sub))
            result["largest_component_avg_shortest_path"] = float(nx.average_shortest_path_length(sub))
        except nx.NetworkXError:
            result["largest_component_diameter"] = None
            result["largest_component_avg_shortest_path"] = None
    else:
        result["largest_component_diameter"] = None
        result["largest_component_avg_shortest_path"] = None
    return result


def algebraic_connectivity_proxy(g: nx.Graph, max_nodes_for_exact: int = 5000) -> float | None:
    """Fiedler value (second-smallest Laplacian eigenvalue) of the
    largest connected component -- low values are the classic
    "bottleneck" signature (the graph is close to disconnected, i.e. has
    a narrow cut separating two large regions). STRUCTURAL PROXY only.
    Skipped (returns None) above `max_nodes_for_exact` nodes to avoid an
    expensive eigensolve in a context where it wasn't requested.
    """
    components = list(nx.connected_components(g))
    if not components:
        return None
    largest = max(components, key=len)
    if len(largest) > max_nodes_for_exact or len(largest) < 3:
        return None
    sub = g.subgraph(largest)
    try:
        return float(nx.algebraic_connectivity(sub, method="tracemin_pcg"))
    except (nx.NetworkXError, ArithmeticError):
        return None


def sampled_effective_resistance(g: nx.Graph, node_pairs: list[tuple[str, str]]) -> list[dict]:
    """Effective resistance for specific (sampled) node pairs --
    STRUCTURAL PROXY. High effective resistance between two nodes means
    few/weak alternate paths connect them (a bottleneck specific to that
    pair), associated in the literature with oversquashing risk for
    information flowing between them, but not a measurement of whether
    this model's gradients actually decay there (see `oversquashing.py`).
    """
    results = []
    for a, b in node_pairs:
        entry = {"node_a": a, "node_b": b}
        if a not in g or b not in g:
            entry["effective_resistance"] = None
            entry["error"] = "node not in structural graph"
        elif not nx.has_path(g, a, b):
            entry["effective_resistance"] = None
            entry["error"] = "no path (disconnected)"
        else:
            try:
                entry["effective_resistance"] = float(nx.resistance_distance(g, a, b))
                entry["shortest_path_length"] = int(nx.shortest_path_length(g, a, b))
            except (nx.NetworkXError, ZeroDivisionError) as exc:
                entry["effective_resistance"] = None
                entry["error"] = str(exc)
        results.append(entry)
    return results


def bfs_hop_distances(g: nx.Graph, source: str) -> dict[str, int]:
    if source not in g:
        return {}
    return dict(nx.single_source_shortest_path_length(g, source))


def nodes_at_hop_distance(hop_distances: dict[str, int], hop: int, node_type_prefix: str | None = None) -> list[str]:
    nodes = [n for n, d in hop_distances.items() if d == hop]
    if node_type_prefix is not None:
        nodes = [n for n in nodes if n.startswith(f"{node_type_prefix}:")]
    return nodes
