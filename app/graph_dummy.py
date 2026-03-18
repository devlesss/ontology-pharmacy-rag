from pyvis.network import Network
import streamlit.components.v1 as components


DUMMY_NODES = [
    {"id": "타이레놀", "label": "타이레놀", "color": "#4A90D9", "group": "약품"},
    {"id": "아스피린", "label": "아스피린", "color": "#4A90D9", "group": "약품"},
    {"id": "이부프로펜", "label": "이부프로펜", "color": "#4A90D9", "group": "약품"},
    {"id": "아세트아미노펜", "label": "아세트아미노펜", "color": "#7ED321", "group": "성분"},
    {"id": "아세틸살리실산", "label": "아세틸살리실산", "color": "#7ED321", "group": "성분"},
    {"id": "해열진통제", "label": "해열진통제", "color": "#F5A623", "group": "분류"},
]

DUMMY_EDGES = [
    {"from": "타이레놀", "to": "아세트아미노펜", "label": "성분포함"},
    {"from": "아스피린", "to": "아세틸살리실산", "label": "성분포함"},
    {"from": "타이레놀", "to": "해열진통제", "label": "분류"},
    {"from": "아스피린", "to": "해열진통제", "label": "분류"},
    {"from": "이부프로펜", "to": "해열진통제", "label": "분류"},
    {"from": "아스피린", "to": "이부프로펜", "label": "병용금기", "color": "red", "dashes": True},
]


def render_dummy_graph():
    net = Network(height="280px", width="100%", bgcolor="#1e1e1e", font_color="white")
    net.toggle_physics(True)

    for node in DUMMY_NODES:
        net.add_node(
            node["id"],
            label=node["label"],
            color=node["color"],
            title=f"그룹: {node['group']}",
            size=25,
        )

    for edge in DUMMY_EDGES:
        net.add_edge(
            edge["from"],
            edge["to"],
            label=edge["label"],
            color=edge.get("color", "#aaaaaa"),
            dashes=edge.get("dashes", False),
        )

    html = net.generate_html()
    components.html(html, height=300)
