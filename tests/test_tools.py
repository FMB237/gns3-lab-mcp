"""Tests for the MCP tool surface over the GNS3 client."""

import json
from unittest.mock import MagicMock

import pytest
import requests
from mcp.client import Client

from gns3_mcp import gns3_client as gc
from gns3_mcp import server as server_module


@pytest.fixture
def mcp_client(monkeypatch, client):
    """An in-memory MCP client whose tools drive the fixture's fake GNS3 client.

    The connection is opened by the test (`async with mcp_client`): pytest-asyncio
    runs async fixture setup and teardown in different tasks, which anyio's
    cancel scopes reject.
    """
    monkeypatch.setattr(server_module, "_client", client)
    return Client(server_module.server)


@pytest.mark.asyncio
async def test_ping_server_down(mcp_client, connector):
    connector.get.side_effect = ConnectionError("Connection refused")

    async with mcp_client as session:
        result = await session.call_tool("gns3_version", {})

    assert result.content[0].text.startswith("Error:")
    assert "localhost:3080" in result.content[0].text
    assert "gns3server" in result.content[0].text
    assert result.content[0].text == (
        "Error: cannot reach GNS3 server at http://localhost:3080 "
        "— is gns3server running?"
    )


@pytest.mark.asyncio
async def test_add_node_duplicate(mcp_client, connector):
    connector.http_call.side_effect = gc.Gns3Error(
        "node name already used in this project"
    )

    async with mcp_client as session:
        result = await session.call_tool(
            "add_node", {"project_id": "p1", "template_id": "t1", "name": "R1"}
        )

    assert result.content[0].text == "Error: node name already used in this project"


@pytest.mark.asyncio
async def test_add_node_duplicate_http_error(mcp_client, connector):
    # The real duplicate-name failure arrives as an HTTPError from gns3fy, not a
    # pre-wrapped Gns3Error; this pins the end-to-end path.
    connector.http_call.side_effect = requests.HTTPError(
        "409: node name already used in this project"
    )

    async with mcp_client as session:
        result = await session.call_tool(
            "add_node", {"project_id": "p1", "template_id": "t1", "name": "R1"}
        )

    assert result.content[0].text == "Error: node name already used in this project"


@pytest.mark.asyncio
async def test_gns3_version_http_error_detail(mcp_client, connector):
    # A reachable server that rejects the call is not a "server down" story.
    connector.get.side_effect = requests.HTTPError("401: Unauthorized")

    async with mcp_client as session:
        result = await session.call_tool("gns3_version", {})

    assert result.content[0].text == "Error: Unauthorized"
    assert "gns3server running?" not in result.content[0].text


@pytest.mark.asyncio
async def test_gns3_version_timeout(mcp_client, connector):
    # A bad GNS3_BASE_URL must fail fast and say what happened, not hang.
    connector.get.side_effect = requests.Timeout("read timed out")

    async with mcp_client as session:
        result = await session.call_tool("gns3_version", {})

    assert result.content[0].text == (
        "Error: timed out contacting GNS3 server at http://localhost:3080"
    )


@pytest.mark.asyncio
async def test_start_node_surfaces_gns3_error(mcp_client, connector):
    connector.http_call.side_effect = gc.Gns3Error(
        "409: cannot start, IOS image missing"
    )

    async with mcp_client as session:
        result = await session.call_tool(
            "start_node", {"project_id": "p1", "node_id": "n1"}
        )

    assert "IOS image missing" in result.content[0].text


@pytest.mark.asyncio
async def test_list_projects_returns_json(mcp_client, connector):
    connector.get.return_value = [
        {"project_id": "p1", "name": "ospf-lab", "status": "opened"}
    ]

    async with mcp_client as session:
        result = await session.call_tool("list_projects", {})

    assert '"name": "ospf-lab"' in result.content[0].text


@pytest.mark.asyncio
async def test_list_projects_malformed_payload(mcp_client, connector):
    # A malformed payload must come back as text, not escape as a KeyError.
    connector.get.return_value = [{"project_id": "p1"}]

    async with mcp_client as session:
        result = await session.call_tool("list_projects", {})

    assert result.content[0].text.startswith("Error: unexpected response")
    assert "localhost:3080" in result.content[0].text


TOOL_NAMES = {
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
}


@pytest.mark.asyncio
async def test_tool_names_are_stable(mcp_client):
    async with mcp_client as session:
        result = await session.list_tools()

    assert {tool.name for tool in result.tools} == TOOL_NAMES


PROJECT = {"project_id": "p1", "name": "ospf-lab", "status": "opened"}
NODE = {"node_id": "n1", "name": "R1", "status": "started", "node_type": "iou"}
LINK = {
    "link_id": "l1",
    "nodes": [
        {"node_id": "n1", "adapter_number": 0, "port_number": 0},
        {"node_id": "n2", "adapter_number": 0, "port_number": 0},
    ],
}


def _configure_success(connector):
    """Give the fake connector a healthy response for every tool."""
    responses = {
        "version": {"version": "2.2.44", "local": True},
        "projects": [PROJECT],
        "project": PROJECT,
        "create_project": PROJECT,
        "templates": [
            {"template_id": "t1", "name": "Alpine", "category": "guest"}
        ],
        "template": {
            "template_id": "t1",
            "name": "Alpine",
            "category": "guest",
            "template_type": "qemu",
            "compute_id": "local",
        },
        "nodes": [NODE],
        "links": [LINK],
    }
    connector.get.side_effect = lambda key, **kwargs: responses[key]

    def http_call(method, url, **kwargs):
        response = MagicMock()
        if url.endswith("/links"):
            response.json.return_value = LINK
        else:
            response.json.return_value = NODE
        return response

    connector.http_call.side_effect = http_call


# (tool, arguments, predicate over the decoded JSON response)
SUCCESS_CASES = [
    ("gns3_version", {}, lambda data: data["version"] == "2.2.44"),
    (
        "list_projects",
        {},
        lambda data: isinstance(data, list) and data[0]["name"] == "ospf-lab",
    ),
    ("create_project", {"name": "ospf-lab"}, lambda data: data["project_id"] == "p1"),
    (
        "open_project",
        {"project_id": "p1"},
        lambda data: data == {"project_id": "p1", "status": "opened"},
    ),
    (
        "list_templates",
        {},
        lambda data: data[0]
        == {"template_id": "t1", "name": "Alpine", "category": "guest"},
    ),
    ("list_nodes", {"project_id": "p1"}, lambda data: data[0]["node_id"] == "n1"),
    (
        "add_node",
        {"project_id": "p1", "template_id": "t1", "name": "R1"},
        lambda data: data
        == {"node_id": "n1", "name": "R1", "status": "started", "node_type": "iou"},
    ),
    (
        "start_node",
        {"project_id": "p1", "node_id": "n1"},
        lambda data: data
        == {"project_id": "p1", "node_id": "n1", "status": "started"},
    ),
    (
        "stop_node",
        {"project_id": "p1", "node_id": "n1"},
        lambda data: data
        == {"project_id": "p1", "node_id": "n1", "status": "stopped"},
    ),
    (
        "add_link",
        {
            "project_id": "p1",
            "node_a_id": "n1",
            "adapter_a": 0,
            "port_a": 0,
            "node_b_id": "n2",
            "adapter_b": 0,
            "port_b": 0,
        },
        lambda data: data == {"link_id": "l1", "node_ids": ["n1", "n2"]},
    ),
    (
        "list_links",
        {"project_id": "p1"},
        lambda data: data[0]["node_ids"] == ["n1", "n2"],
    ),
]


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "tool, arguments, check",
    SUCCESS_CASES,
    ids=[case[0] for case in SUCCESS_CASES],
)
async def test_tool_returns_json(
    mcp_client, connector, tool, arguments, check
):
    _configure_success(connector)

    async with mcp_client as session:
        result = await session.call_tool(tool, arguments)

    text = result.content[0].text
    assert not text.startswith("Error:"), text
    assert check(json.loads(text))
