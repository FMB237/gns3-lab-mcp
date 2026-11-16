"""Tests for the GNS3 REST client wrapper."""

from unittest.mock import MagicMock

import pytest

from gns3_mcp import gns3_client as gc


def test_version(client, connector):
    connector.get.return_value = {"version": "2.2.44", "local": True}
    assert client.version() == {"version": "2.2.44", "local": True}
    connector.get.assert_called_once_with("version")


def test_list_projects(client, connector):
    connector.get.return_value = [
        {"project_id": "p1", "name": "ospf-lab", "status": "opened"},
        {"project_id": "p2", "name": "vlan-lab", "status": "closed"},
    ]
    projects = client.list_projects()
    assert [p.project_id for p in projects] == ["p1", "p2"]
    assert projects[0] == gc.ProjectInfo(
        project_id="p1", name="ospf-lab", status="opened"
    )
    connector.get.assert_called_once_with("projects")


def test_unreachable_server(client, connector):
    connector.get.side_effect = ConnectionError("refused")
    with pytest.raises(gc.Gns3Error, match="localhost:3080"):
        client.version()


def test_connector_initialised_with_base_url(monkeypatch, connector):
    fake_connector = MagicMock(return_value=connector)
    monkeypatch.setattr(gc, "Gns3Connector", fake_connector)

    gc.Gns3Client("http://192.0.2.10:3080")

    fake_connector.assert_called_once_with("http://192.0.2.10:3080")
