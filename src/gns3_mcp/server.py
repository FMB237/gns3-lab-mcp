"""FastMCP server for driving GNS3 network labs."""

import json
import os
from dataclasses import asdict, is_dataclass

try:  # mcp 2.x renamed FastMCP to MCPServer
    from mcp.server.mcpserver import MCPServer as FastMCP
except ImportError:  # mcp 1.x
    from mcp.server.fastmcp import FastMCP

from .gns3_client import (
    DEFAULT_BASE_URL,
    Gns3Client,
    Gns3Error,
    Gns3TransportError,
)
from .topology import render_mermaid

BASE_URL = DEFAULT_BASE_URL

# Built on first tool call so tests (and main) can replace it.
_client: Gns3Client | None = None

server = FastMCP("gns3-lab-mcp")

# Raised when a GNS3 response does not have the shape the client expects.
_MALFORMED_RESPONSE_ERRORS = (
    KeyError,
    TypeError,
    ValueError,
    AttributeError,
    IndexError,
)


def _get_client() -> Gns3Client:
    """Return the shared client, creating it from BASE_URL on first use."""
    global _client
    if _client is None:
        _client = Gns3Client(BASE_URL)
    return _client


def _json(value) -> str:
    """Render a dataclass, a list of dataclasses, or plain JSON data."""
    if is_dataclass(value) and not isinstance(value, type):
        value = asdict(value)
    elif isinstance(value, list):
        value = [asdict(item) if is_dataclass(item) else item for item in value]
    return json.dumps(value, indent=2)


def _unexpected(exc: Exception) -> str:
    """Describe a response the client could not map, without blaming transport."""
    return (
        f"Error: unexpected response from GNS3 server at {BASE_URL} "
        f"({type(exc).__name__}: {exc})"
    )


@server.tool()
def ping() -> str:
    """Check that the gns3-lab-mcp server is alive."""
    return "pong"


@server.tool()
def gns3_version() -> str:
    """Return the GNS3 server's version information."""
    try:
        return _json(_get_client().version())
    except Gns3Error as exc:
        # Only a genuine transport failure hints that gns3server may be down; an
        # HTTP error means the server answered and its message is the useful bit.
        message = f"Error: {exc}"
        if isinstance(exc, Gns3TransportError):
            # Version is the first call a user makes; almost always this means
            # the controller is not running.
            message += " — is gns3server running?"
        return message
    except _MALFORMED_RESPONSE_ERRORS as exc:
        return _unexpected(exc)


@server.tool()
def list_projects() -> str:
    """List every project on the GNS3 server."""
    try:
        return _json(_get_client().list_projects())
    except Gns3Error as exc:
        return f"Error: {exc}"
    except _MALFORMED_RESPONSE_ERRORS as exc:
        return _unexpected(exc)


@server.tool()
def create_project(name: str) -> str:
    """Create a GNS3 project and return its id, name and status."""
    try:
        return _json(_get_client().create_project(name))
    except Gns3Error as exc:
        return f"Error: {exc}"
    except _MALFORMED_RESPONSE_ERRORS as exc:
        return _unexpected(exc)


@server.tool()
def open_project(project_id: str) -> str:
    """Open a GNS3 project, doing nothing when it is already open."""
    try:
        _get_client().open_project(project_id)
    except Gns3Error as exc:
        return f"Error: {exc}"
    except _MALFORMED_RESPONSE_ERRORS as exc:
        return _unexpected(exc)
    return _json({"project_id": project_id, "status": "opened"})


@server.tool()
def list_templates() -> str:
    """List the node templates available on the GNS3 server."""
    try:
        return _json(_get_client().list_templates())
    except Gns3Error as exc:
        return f"Error: {exc}"
    except _MALFORMED_RESPONSE_ERRORS as exc:
        return _unexpected(exc)


@server.tool()
def list_nodes(project_id: str) -> str:
    """List every node in a GNS3 project."""
    try:
        return _json(_get_client().list_nodes(project_id))
    except Gns3Error as exc:
        return f"Error: {exc}"
    except _MALFORMED_RESPONSE_ERRORS as exc:
        return _unexpected(exc)


@server.tool()
def add_node(project_id: str, template_id: str, name: str) -> str:
    """Create a node in a project from a template and return it."""
    try:
        return _json(_get_client().add_node(project_id, template_id, name))
    except Gns3Error as exc:
        return f"Error: {exc}"
    except _MALFORMED_RESPONSE_ERRORS as exc:
        return _unexpected(exc)


@server.tool()
def start_node(project_id: str, node_id: str) -> str:
    """Start a node in a GNS3 project."""
    try:
        _get_client().start_node(project_id, node_id)
    except Gns3Error as exc:
        return f"Error: {exc}"
    except _MALFORMED_RESPONSE_ERRORS as exc:
        return _unexpected(exc)
    return _json(
        {"project_id": project_id, "node_id": node_id, "status": "started"}
    )


@server.tool()
def stop_node(project_id: str, node_id: str) -> str:
    """Stop a node in a GNS3 project."""
    try:
        _get_client().stop_node(project_id, node_id)
    except Gns3Error as exc:
        return f"Error: {exc}"
    except _MALFORMED_RESPONSE_ERRORS as exc:
        return _unexpected(exc)
    return _json(
        {"project_id": project_id, "node_id": node_id, "status": "stopped"}
    )


@server.tool()
def add_link(
    project_id: str,
    node_a_id: str,
    adapter_a: int,
    port_a: int,
    node_b_id: str,
    adapter_b: int,
    port_b: int,
) -> str:
    """Connect two node ports in a project and return the link."""
    try:
        return _json(
            _get_client().add_link(
                project_id,
                node_a_id,
                adapter_a,
                port_a,
                node_b_id,
                adapter_b,
                port_b,
            )
        )
    except Gns3Error as exc:
        return f"Error: {exc}"
    except _MALFORMED_RESPONSE_ERRORS as exc:
        return _unexpected(exc)


@server.tool()
def list_links(project_id: str) -> str:
    """List every link in a GNS3 project."""
    try:
        return _json(_get_client().list_links(project_id))
    except Gns3Error as exc:
        return f"Error: {exc}"
    except _MALFORMED_RESPONSE_ERRORS as exc:
        return _unexpected(exc)


@server.tool()
def draw_topology(project_id: str) -> str:
    """Draw a project's nodes and links as a Mermaid diagram."""
    try:
        client = _get_client()
        return render_mermaid(
            client.list_nodes(project_id), client.list_links(project_id)
        )
    except Gns3Error as exc:
        return f"Error: {exc}"
    except _MALFORMED_RESPONSE_ERRORS as exc:
        return _unexpected(exc)


def main() -> None:
    """Run the server over stdio, reading the GNS3 base URL from the environment."""
    global BASE_URL, _client
    BASE_URL = os.environ.get("GNS3_BASE_URL", DEFAULT_BASE_URL)
    _client = None
    server.run()


if __name__ == "__main__":
    main()
