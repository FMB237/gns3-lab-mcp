"""Shared test fixtures."""

from unittest.mock import MagicMock

import pytest

from gns3_mcp import gns3_client as gc


class FakeConnector:
    """Stands in for gns3fy.Gns3Connector; tests attach .get(...) returns."""

    def __init__(self, base_url=None, **kw):
        self.base_url = base_url
        self.get = MagicMock()
        self.http_call = MagicMock()

    # gns3fy offers named helpers rather than a generic .get(); delegate so tests
    # can keep driving behaviour through the single .get mock.
    def get_version(self):
        return self.get("version")

    def get_projects(self):
        return self.get("projects")

    def get_project(self, name=None, project_id=None):
        return self.get("project", project_id=project_id)

    def get_templates(self):
        return self.get("templates")

    def get_template(self, name=None, template_id=None):
        return self.get("template", template_id=template_id)

    def get_nodes(self, project_id):
        return self.get("nodes", project_id=project_id)

    def get_links(self, project_id):
        return self.get("links", project_id=project_id)

    def create_project(self, **kwargs):
        return self.get("create_project", **kwargs)


@pytest.fixture
def connector():
    return FakeConnector()


@pytest.fixture
def client(monkeypatch, connector):
    # gns3fy normalises the connector URL to include the API version.
    connector.base_url = "http://localhost:3080/v2"
    monkeypatch.setattr(gc, "Gns3Connector", MagicMock(return_value=connector))
    return gc.Gns3Client("http://localhost:3080")
