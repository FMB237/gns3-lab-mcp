"""Shared test fixtures."""

from unittest.mock import MagicMock

import pytest

from gns3_mcp import gns3_client as gc


class FakeConnector:
    """Stands in for gns3fy.Gns3Connector; tests attach .get(...) returns."""

    def __init__(self, base_url=None, **kw):
        self.base_url = base_url
        self.get = MagicMock()

    # gns3fy offers named helpers rather than a generic .get(); delegate so tests
    # can keep driving behaviour through the single .get mock.
    def get_version(self):
        return self.get("version")

    def get_projects(self):
        return self.get("projects")


@pytest.fixture
def connector():
    return FakeConnector()


@pytest.fixture
def client(monkeypatch, connector):
    monkeypatch.setattr(gc, "Gns3Connector", MagicMock(return_value=connector))
    return gc.Gns3Client("http://localhost:3080")
