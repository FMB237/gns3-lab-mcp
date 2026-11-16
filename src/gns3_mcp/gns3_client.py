"""Thin wrapper around gns3fy that normalises results and errors."""

from gns3fy import Gns3Connector

from .models import ProjectInfo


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

    def _call(self, operation):
        """Run a gns3fy operation, turning transport failures into Gns3Error."""
        try:
            return operation()
        except Gns3Error:
            raise
        except Exception as exc:  # requests errors, timeouts, refused sockets, ...
            raise Gns3Error(
                f"cannot reach GNS3 server at {self.base_url}: {exc}"
            ) from exc
