"""Thin wrapper around gns3fy that normalises results and errors."""

from gns3fy import Gns3Connector

from .models import ProjectInfo, TemplateInfo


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
