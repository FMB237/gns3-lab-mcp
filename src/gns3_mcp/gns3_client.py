"""Thin wrapper around gns3fy that normalises results and errors."""

from gns3fy import Gns3Connector

from .models import LinkInfo, NodeInfo, ProjectInfo, TemplateInfo


class Gns3Error(Exception):
    """Raised when a call to the GNS3 server fails."""


class Gns3Client:
    """Client for a GNS3 controller's REST API."""

    def __init__(self, base_url: str = "http://localhost:3080"):
        self.base_url = base_url
        self._connector = Gns3Connector(base_url)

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
        # The connector has no named create-node helper; gns3fy's Node.create()
        # POSTs to this template endpoint. The GNS3 API accepts name/x/y on that
        # request, so one call creates and positions the node.
        response = self._call(
            self._connector.http_call,
            "post",
            f"{self._connector.base_url}/projects/{project_id}"
            f"/templates/{template_id}",
            json_data={"name": name, "x": x, "y": y},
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
        """Run a gns3fy operation, turning transport failures into Gns3Error."""
        try:
            return operation(*args, **kwargs)
        except Gns3Error:
            raise
        except Exception as exc:  # requests errors, timeouts, refused sockets, ...
            raise Gns3Error(
                f"cannot reach GNS3 server at {self.base_url}: {exc}"
            ) from exc
