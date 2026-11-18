"""Opt-in smoke test against a real GNS3 controller.

Set ``GNS3_TEST_URL`` (for example ``http://localhost:3080``) to run these
checks; without it the module is skipped. The test creates an empty project so
it can inspect real responses, and deliberately never deletes anything.
"""

import json
import os
import uuid

import pytest
from mcp.client import Client

from gns3_mcp import server as server_module
from gns3_mcp.gns3_client import Gns3Client

GNS3_TEST_URL = os.environ.get("GNS3_TEST_URL")

pytestmark = pytest.mark.skipif(
    not GNS3_TEST_URL,
    reason="set GNS3_TEST_URL to smoke-test a real GNS3 server",
)


@pytest.fixture
def real_server(monkeypatch):
    monkeypatch.setattr(server_module, "_client", Gns3Client(GNS3_TEST_URL))
    return server_module.server


@pytest.mark.asyncio
async def test_real_server_smoke(real_server):
    async with Client(real_server) as session:

        def payload(result):
            text = result.content[0].text
            assert not text.startswith("Error:"), text
            return json.loads(text)

        version = payload(await session.call_tool("gns3_version", {}))
        assert version["version"]

        assert isinstance(
            payload(await session.call_tool("list_projects", {})), list
        )
        assert isinstance(
            payload(await session.call_tool("list_templates", {})), list
        )

        # Build an empty project and read it back through every inspection tool.
        project = payload(
            await session.call_tool(
                "create_project", {"name": f"mcp-smoke-{uuid.uuid4().hex[:8]}"}
            )
        )
        project_id = project["project_id"]

        opened = payload(
            await session.call_tool("open_project", {"project_id": project_id})
        )
        assert opened == {"project_id": project_id, "status": "opened"}

        nodes = payload(
            await session.call_tool("list_nodes", {"project_id": project_id})
        )
        assert nodes == []
        links = payload(
            await session.call_tool("list_links", {"project_id": project_id})
        )
        assert links == []

        topology = await session.call_tool("draw_topology", {"project_id": project_id})
        assert topology.content[0].text == "Empty topology — add nodes first."
