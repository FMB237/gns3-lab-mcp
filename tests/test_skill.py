"""Tests for the agent skill that ships with the server."""

from pathlib import Path

TOOLS = [
    "ping",
    "gns3_version",
    "list_projects",
    "create_project",
    "open_project",
    "list_templates",
    "list_nodes",
    "add_node",
    "start_node",
    "stop_node",
    "add_link",
    "list_links",
    "draw_topology",
]


def test_skill_frontmatter():
    text = Path(__file__).parent.parent.joinpath("SKILL.md").read_text()
    assert text.startswith("---\n")
    assert "name: gns3-lab-designer" in text
    assert "description:" in text
    for tool in TOOLS:
        assert tool in text, f"skill must document {tool}"
