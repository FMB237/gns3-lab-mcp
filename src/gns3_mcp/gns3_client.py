"""Thin wrapper around gns3fy that normalises results and errors."""

import re

import requests
from gns3fy import Gns3Connector

from .models import LinkInfo, NodeInfo, ProjectInfo, TemplateInfo

DEFAULT_BASE_URL = "http://localhost:3080"

# Every request is bounded: a mistyped GNS3_BASE_URL must not hang a tool call.
REQUEST_TIMEOUT = 30

# gns3fy prefixes server-side HTTP errors with the status code ("409: message").
_HTTP_STATUS_PREFIX = re.compile(r"^\d{3}:\s*")


class Gns3Error(Exception):
    """Raised when a call to the GNS3 server fails."""


class Gns3TransportError(Gns3Error):
    """Raised when the GNS3 server cannot be reached at all."""


class Gns3TimeoutError(Gns3Error):
    """Raised when the GNS3 server does not answer within the timeout."""


def _http_error_detail(exc: requests.HTTPError) -> str:
    """Return the GNS3 server's own message for an HTTP error."""
    message = str(exc).strip()
    response = getattr(exc, "response", None)
    if response is not None:
        try:
            body = response.json()
        except ValueError:
            body = None
        if isinstance(body, dict) and body.get("message"):
            message = str(body["message"])
    return _HTTP_STATUS_PREFIX.sub("", message)


def _normalize_base_url(base_url: str) -> str:
    """Drop a trailing slash or /v2; Gns3Connector appends the version itself."""
    url = base_url.strip().rstrip("/")
    if url.endswith("/v2"):
        url = url[: -len("/v2")].rstrip("/")
    return url


class _TimeoutSession(requests.Session):
    """A requests session that gives every call a default timeout."""

    def request(self, *args, **kwargs):
        kwargs.setdefault("timeout", REQUEST_TIMEOUT)
        return super().request(*args, **kwargs)


def _install_timeout(connector) -> None:
    """Make the connector's session bound every request it sends."""
    session = getattr(connector, "session", None)
    if not isinstance(session, requests.Session) or isinstance(
        session, _TimeoutSession
    ):
        return
    # Reassigning the class keeps the headers, auth and adapters gns3fy set up.
    session.__class__ = _TimeoutSession


class Gns3Client:
    """Client for a GNS3 controller's REST API."""

    def __init__(self, base_url: str = DEFAULT_BASE_URL):
        self.base_url = _normalize_base_url(base_url)
        self._connector = Gns3Connector(self.base_url)
        _install_timeout(self._connector)

    def version(self) -> dict:
        """Return the GNS3 server's version information."""
        return self._call(self._connector.get_version)

    def list_projects(self) -> list[ProjectInfo]:
        """Return every project on the GNS3 server."""
        projects = self._call(self._connector.get_projects)
        return [
            ProjectInfo(
                project_id=project["project_id"],
                name=project["name"],
                status=project["status"],
            )
            for project in projects
        ]

    def create_project(self, name: str) -> ProjectInfo:
        """Create a project on the GNS3 server and return it."""
        project = self._call(self._connector.create_project, name=name)
        return ProjectInfo(
            project_id=project["project_id"],
            name=project["name"],
            status=project["status"],
        )

    def open_project(self, project_id: str) -> None:
        """Open a project, doing nothing when it is already open."""
        project = self._call(self._connector.get_project, project_id=project_id)
        if project["status"] == "opened":
            return
        # gns3fy 0.5.2 has no connector-level open helper; its Project.open()
        # issues this same request. The connector's base_url already ends in
        # "/v2", so build the URL from it rather than the raw client URL.
        self._call(
            self._connector.http_call,
            "post",
            f"{self._connector.base_url}/projects/{project_id}/open",
        )

    def list_templates(self) -> list[TemplateInfo]:
        """Return every node template defined on the GNS3 server."""
        templates = self._call(self._connector.get_templates)
        return [
            TemplateInfo(
                template_id=template["template_id"],
                name=template["name"],
                category=template["category"],
            )
            for template in templates
        ]

    def list_nodes(self, project_id: str) -> list[NodeInfo]:
        """Return every node in a project."""
        nodes = self._call(self._connector.get_nodes, project_id=project_id)
        return [
            NodeInfo(
                node_id=node["node_id"],
                name=node["name"],
                status=node["status"],
                node_type=node["node_type"],
            )
            for node in nodes
        ]

    def add_node(
        self,
        project_id: str,
        template_id: str,
        name: str,
        x: int = 0,
        y: int = 0,
    ) -> NodeInfo:
        """Create a node from a template and return it."""
        # Nodes must be created through the project's nodes endpoint. GNS3
        # rejects POST .../projects/{id}/templates/{tid} for builtin templates
        # ("Compute ID None doesn't exist"), and the nodes endpoint requires the
        # template's template_type and compute_id in the payload.
        template = self._call(self._connector.get_template, template_id=template_id)
        response = self._call(
            self._connector.http_call,
            "post",
            f"{self._connector.base_url}/projects/{project_id}/nodes",
            json_data={
                "name": name,
                "node_type": template["template_type"],
                "compute_id": template.get("compute_id") or "local",
                "template_id": template_id,
                "x": x,
                "y": y,
            },
        )
        node = response.json()
        return NodeInfo(
            node_id=node["node_id"],
            name=node["name"],
            status=node["status"],
            node_type=node["node_type"],
        )

    def start_node(self, project_id: str, node_id: str) -> None:
        """Start a node."""
        # As with add_node, the connector has no named start helper; this is the
        # request gns3fy's Node.start() makes.
        self._call(
            self._connector.http_call,
            "post",
            f"{self._connector.base_url}/projects/{project_id}"
            f"/nodes/{node_id}/start",
        )

    def stop_node(self, project_id: str, node_id: str) -> None:
        """Stop a node."""
        self._call(
            self._connector.http_call,
            "post",
            f"{self._connector.base_url}/projects/{project_id}"
            f"/nodes/{node_id}/stop",
        )

    def add_link(
        self,
        project_id: str,
        node_a_id: str,
        adapter_a: int,
        port_a: int,
        node_b_id: str,
        adapter_b: int,
        port_b: int,
    ) -> LinkInfo:
        """Connect two node ports with a link and return it."""
        # The connector has no named create-link helper; gns3fy's Link.create()
        # POSTs this endpoint with a "nodes" list of endpoints, each carrying
        # its node id plus adapter and port numbers. link_type is left to the
        # server default (ethernet).
        response = self._call(
            self._connector.http_call,
            "post",
            f"{self._connector.base_url}/projects/{project_id}/links",
            json_data={
                "nodes": [
                    {
                        "node_id": node_a_id,
                        "adapter_number": adapter_a,
                        "port_number": port_a,
                    },
                    {
                        "node_id": node_b_id,
                        "adapter_number": adapter_b,
                        "port_number": port_b,
                    },
                ]
            },
        )
        link = response.json()
        return LinkInfo(
            link_id=link["link_id"],
            node_ids=[node["node_id"] for node in link["nodes"]],
        )

    def list_links(self, project_id: str) -> list[LinkInfo]:
        """Return every link in a project."""
        links = self._call(self._connector.get_links, project_id=project_id)
        return [
            LinkInfo(
                link_id=link["link_id"],
                node_ids=[node["node_id"] for node in link["nodes"]],
            )
            for link in links
        ]

    def _call(self, operation, *args, **kwargs):
        """Run a gns3fy operation, turning failures into Gns3Error."""
        try:
            return operation(*args, **kwargs)
        except Gns3Error:
            raise
        except (requests.exceptions.Timeout, TimeoutError) as exc:
            raise Gns3TimeoutError(
                f"timed out contacting GNS3 server at {self.base_url}"
            ) from exc
        except requests.exceptions.HTTPError as exc:
            # The server answered, so surface its own message rather than
            # pretending the controller is unreachable.
            raise Gns3Error(_http_error_detail(exc)) from exc
        except Exception as exc:  # refused sockets, DNS failures, ...
            raise Gns3TransportError(
                f"cannot reach GNS3 server at {self.base_url}"
            ) from exc
