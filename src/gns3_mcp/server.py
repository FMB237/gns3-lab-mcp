"""FastMCP server for driving GNS3 network labs."""

import os

try:  # mcp 2.x renamed FastMCP to MCPServer
    from mcp.server.mcpserver import MCPServer as FastMCP
except ImportError:  # mcp 1.x
    from mcp.server.fastmcp import FastMCP

BASE_URL = "http://localhost:3080"

server = FastMCP("gns3-mcp")


@server.tool()
def ping() -> str:
    """Check that the gns3-mcp server is alive."""
    return "pong"


def main() -> None:
    """Run the server over stdio, reading the GNS3 base URL from the environment."""
    global BASE_URL
    BASE_URL = os.environ.get("GNS3_BASE_URL", "http://localhost:3080")
    server.run()


if __name__ == "__main__":
    main()
