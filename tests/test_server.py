from mcp.client import Client
from gns3_mcp.server import server

import pytest


@pytest.mark.asyncio
async def test_ping_tool():
    async with Client(server) as client:
        result = await client.call_tool("ping", {})
        assert result.content[0].text == "pong"
