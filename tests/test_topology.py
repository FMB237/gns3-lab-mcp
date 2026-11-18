"""Tests for the Mermaid topology renderer."""

from gns3_mcp.models import LinkInfo, NodeInfo
from gns3_mcp.topology import render_mermaid


def node(node_id: str, name: str) -> NodeInfo:
    return NodeInfo(
        node_id=node_id, name=name, status="started", node_type="iou"
    )


def test_mermaid_empty():
    assert render_mermaid([], []) == "Empty topology — add nodes first."


def test_mermaid_two_nodes_one_link():
    nodes = [node("a1b2", "R1"), node("c3d4", "R2")]
    links = [LinkInfo(link_id="l1", node_ids=["a1b2", "c3d4"])]

    diagram = render_mermaid(nodes, links)

    assert diagram.startswith("graph TD")
    assert '["R1"]' in diagram
    assert '["R2"]' in diagram
    assert len([line for line in diagram.splitlines() if "---" in line]) == 1


def test_mermaid_isolated_node():
    nodes = [node("a1b2", "R1"), node("c3d4", "R2"), node("e5f6", "R3")]
    links = [LinkInfo(link_id="l1", node_ids=["a1b2", "c3d4"])]

    diagram = render_mermaid(nodes, links)

    assert '["R3"]' in diagram


def test_mermaid_label_escapes_mermaid_syntax():
    nodes = [node("a1b2", 'R1 ] #"x"\nline2')]

    diagram = render_mermaid(nodes, [])

    assert diagram == (
        "graph TD\n"
        '    n0["R1 &rsqb; &num;&quot;x&quot; line2"]'
    )
