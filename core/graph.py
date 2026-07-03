"""Applicant trust graph (from Repo B, upgraded).

v2 changes: nodes are color-coded — identity values shared by multiple
documents render green (corroborated), values that conflict within the
same field render red (contested), single-source values amber. This
turns the graph from decoration into evidence.
"""

import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import networkx as nx

REPORT_DIR = "reports"

_DOC_COLOR = "#1d4ed8"
_SHARED_COLOR = "#16a34a"
_CONFLICT_COLOR = "#dc2626"
_SINGLE_COLOR = "#d97706"


def build_trust_graph(documents: list):
    graph = nx.Graph()
    value_sources = {}   # (kind, value) -> set(doc)
    kind_values = {}     # kind -> set(value)

    for doc in documents:
        doc_node = f"DOC: {doc['filename']}"
        graph.add_node(doc_node, kind="document")
        ents = doc["entities"]

        items = ([("Name", n) for n in ents["names"]]
                 + [("PAN", p) for p in ents["pans"]]
                 + [("GSTIN", g) for g in ents["gstins"]])
        f = ents["fields"]
        if f.get("aadhaar"):
            items.append(("Aadhaar", f["aadhaar"]))
        if f.get("accountNumber"):
            items.append(("A/C", f["accountNumber"]))

        for kind, value in items:
            node = f"{kind}: {value}"
            graph.add_node(node, kind="entity")
            graph.add_edge(doc_node, node)
            value_sources.setdefault((kind, value), set()).add(doc_node)
            kind_values.setdefault(kind, set()).add(value)

    colors = []
    for node, attrs in graph.nodes(data=True):
        if attrs.get("kind") == "document":
            colors.append(_DOC_COLOR)
            continue
        kind, value = node.split(": ", 1)
        if len(kind_values.get(kind, set())) > 1:
            colors.append(_CONFLICT_COLOR)
        elif len(value_sources.get((kind, value), set())) > 1:
            colors.append(_SHARED_COLOR)
        else:
            colors.append(_SINGLE_COLOR)

    return graph, colors


def save_trust_graph_image(documents: list) -> str:
    graph, colors = build_trust_graph(documents)
    os.makedirs(REPORT_DIR, exist_ok=True)
    path = os.path.join(REPORT_DIR, "trust_graph.png")

    plt.figure(figsize=(13, 7), facecolor="#0b1220")
    ax = plt.gca()
    ax.set_facecolor("#0b1220")

    pos = nx.spring_layout(graph, k=0.9, seed=42)
    nx.draw_networkx_nodes(graph, pos, node_color=colors, node_size=1800,
                           alpha=0.95)
    nx.draw_networkx_edges(graph, pos, edge_color="#64748b", alpha=0.7)
    nx.draw_networkx_labels(graph, pos, font_size=7, font_color="white")

    legend = [
        plt.Line2D([0], [0], marker="o", color="w", label="Document",
                   markerfacecolor=_DOC_COLOR, markersize=10),
        plt.Line2D([0], [0], marker="o", color="w", label="Corroborated",
                   markerfacecolor=_SHARED_COLOR, markersize=10),
        plt.Line2D([0], [0], marker="o", color="w", label="Conflicting",
                   markerfacecolor=_CONFLICT_COLOR, markersize=10),
        plt.Line2D([0], [0], marker="o", color="w", label="Single source",
                   markerfacecolor=_SINGLE_COLOR, markersize=10),
    ]
    plt.legend(handles=legend, loc="lower left", facecolor="#111827",
               labelcolor="white", framealpha=0.9)
    plt.title("Applicant Trust Graph", color="white")
    plt.tight_layout()
    plt.savefig(path, dpi=180, facecolor="#0b1220")
    plt.close()
    return path
