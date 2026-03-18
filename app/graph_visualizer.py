from pyvis.network import Network
import streamlit.components.v1 as components


NODE_COLORS = {
    "Drug": {"background": "#2d5aa0", "border": "#4A90D9"},
    "Supplier": {"background": "#1a6b3a", "border": "#27ae60"},
}
NODE_SHAPES = {
    "Drug": "ellipse",
    "Supplier": "box",
}


def render_graph(nodes: list, edges: list):
    if not nodes:
        return

    net = Network(
        height="320px", width="100%",
        bgcolor="#0e1117", font_color="#e0e6f0",
        directed=True,
    )
    net.set_options("""{
        "physics": {
            "barnesHut": {"springLength": 130, "springConstant": 0.04},
            "stabilization": {"iterations": 150}
        },
        "nodes": {"font": {"size": 13}, "borderWidth": 2},
        "edges": {
            "font": {"size": 10, "align": "middle"},
            "arrows": {"to": {"enabled": true, "scaleFactor": 0.8}},
            "smooth": {"type": "curvedCW", "roundness": 0.2}
        }
    }""")

    for node in nodes:
        group = node.get("group", "Drug")
        net.add_node(
            node["id"],
            label=node["label"],
            color=NODE_COLORS.get(group, NODE_COLORS["Drug"]),
            shape=NODE_SHAPES.get(group, "ellipse"),
            title=group,
            size=22,
        )

    for edge in edges:
        is_contraindicated = edge.get("type") == "contraindicated"
        net.add_edge(
            edge["source"], edge["target"],
            label=edge.get("label", ""),
            color="#e74c3c" if is_contraindicated else "#6688aa",
            dashes=is_contraindicated,
        )

    html = net.generate_html()
    components.html(html, height=340)
