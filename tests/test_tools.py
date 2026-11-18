"""Tests for the MCP tool surface over the GNS3 client."""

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

        # A malformed payload must come back as text, not escape as a KeyError.
        connector.get.return_value = [{"project_id": "p1"}]
        result = await session.call_tool("list_projects", {})

    assert result.content[0].text.startswith("Error: unexpected response")
