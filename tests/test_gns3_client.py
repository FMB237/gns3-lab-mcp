"""Tests for the GNS3 REST client wrapper."""

from unittest.mock import MagicMock

import pytest
import requests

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


def test_create_project(client, connector):
    connector.get.return_value = {
        "project_id": "p9",
        "name": "nat-lab",
        "status": "opened",
    }

    project = client.create_project("nat-lab")

    assert project == gc.ProjectInfo(
        project_id="p9", name="nat-lab", status="opened"
    )
    connector.get.assert_called_once_with("create_project", name="nat-lab")


def test_open_project_opens(client, connector):
    project = {"project_id": "p1", "name": "nat-lab", "status": "closed"}
    connector.get.side_effect = lambda key, **kw: dict(project)
    statuses_when_opened = []

    def open_project(method, url):
        statuses_when_opened.append(project["status"])
        project["status"] = "opened"
        return MagicMock()

    connector.http_call.side_effect = open_project

    assert client.open_project("p1") is None

    connector.get.assert_called_once_with("project", project_id="p1")
    connector.http_call.assert_called_once_with(
        "post", "http://localhost:3080/v2/projects/p1/open"
    )
    assert statuses_when_opened == ["closed"]


def test_open_project_idempotent(client, connector):
    connector.get.return_value = {
        "project_id": "p1",
        "name": "nat-lab",
        "status": "opened",
    }

    assert client.open_project("p1") is None

    connector.get.assert_called_once_with("project", project_id="p1")
    connector.http_call.assert_not_called()


def test_list_templates(client, connector):
    connector.get.return_value = [
        {"template_id": "t1", "name": "Alpine", "category": "guest"},
        {"template_id": "t2", "name": "Ethernet switch", "category": "switch"},
    ]

    templates = client.list_templates()

    assert templates == [
        gc.TemplateInfo(template_id="t1", name="Alpine", category="guest"),
        gc.TemplateInfo(
            template_id="t2", name="Ethernet switch", category="switch"
        ),
    ]
    connector.get.assert_called_once_with("templates")


def test_list_nodes(client, connector):
    connector.get.return_value = [
        {
            "node_id": "n1",
            "name": "R1",
            "status": "started",
            "node_type": "dynamips",
        },
        {
            "node_id": "n2",
            "name": "SW1",
            "status": "stopped",
            "node_type": "ethernet_switch",
        },
    ]

    nodes = client.list_nodes("p1")

    assert nodes == [
        gc.NodeInfo(
            node_id="n1", name="R1", status="started", node_type="dynamips"
        ),
        gc.NodeInfo(
            node_id="n2",
            name="SW1",
            status="stopped",
            node_type="ethernet_switch",
        ),
    ]
    connector.get.assert_called_once_with("nodes", project_id="p1")


def test_add_node(client, connector):
    connector.get.return_value = {
        "template_id": "t1",
        "name": "QEMU router",
        "template_type": "qemu",
        "compute_id": "local",
    }
    response = MagicMock()
    response.json.return_value = {
        "node_id": "n3",
        "name": "R2",
        "status": "stopped",
        "node_type": "qemu",
    }
    connector.http_call.return_value = response

    node = client.add_node("p1", "t1", "R2", x=120, y=240)

    assert node == gc.NodeInfo(
        node_id="n3", name="R2", status="stopped", node_type="qemu"
    )
    connector.get.assert_called_once_with("template", template_id="t1")
    connector.http_call.assert_called_once_with(
        "post",
        "http://localhost:3080/v2/projects/p1/nodes",
        json_data={
            "name": "R2",
            "node_type": "qemu",
            "compute_id": "local",
            "template_id": "t1",
            "x": 120,
            "y": 240,
        },
    )


def test_add_node_builtin_template_falls_back_to_local_compute(client, connector):
    # Builtin templates report compute_id: null; GNS3 expects "local" there.
    connector.get.return_value = {
        "template_id": "t1",
        "template_type": "vpcs",
        "compute_id": None,
    }
    response = MagicMock()
    response.json.return_value = {
        "node_id": "n4",
        "name": "PC1",
        "status": "stopped",
        "node_type": "vpcs",
    }
    connector.http_call.return_value = response

    client.add_node("p1", "t1", "PC1")

    payload = connector.http_call.call_args.kwargs["json_data"]
    assert payload["compute_id"] == "local"
    assert payload["node_type"] == "vpcs"


def test_start_node(client, connector):
    connector.http_call.return_value = MagicMock()

    assert client.start_node("p1", "n1") is None

    connector.http_call.assert_called_once_with(
        "post", "http://localhost:3080/v2/projects/p1/nodes/n1/start"
    )


def test_stop_node(client, connector):
    connector.http_call.return_value = MagicMock()

    assert client.stop_node("p1", "n1") is None

    connector.http_call.assert_called_once_with(
        "post", "http://localhost:3080/v2/projects/p1/nodes/n1/stop"
    )


def test_add_link(client, connector):
    response = MagicMock()
    response.json.return_value = {
        "link_id": "l1",
        "nodes": [
            {"node_id": "n1", "adapter_number": 0, "port_number": 3},
            {"node_id": "n2", "adapter_number": 1, "port_number": 4},
        ],
    }
    connector.http_call.return_value = response

    link = client.add_link("p1", "n1", 0, 3, "n2", 1, 4)

    assert link == gc.LinkInfo(link_id="l1", node_ids=["n1", "n2"])
    connector.http_call.assert_called_once_with(
        "post",
        "http://localhost:3080/v2/projects/p1/links",
        json_data={
            "nodes": [
                {"node_id": "n1", "adapter_number": 0, "port_number": 3},
                {"node_id": "n2", "adapter_number": 1, "port_number": 4},
            ]
        },
    )


def test_list_links(client, connector):
    connector.get.return_value = [
        {
            "link_id": "l1",
            "nodes": [
                {"node_id": "n1", "adapter_number": 0, "port_number": 0},
                {"node_id": "n2", "adapter_number": 0, "port_number": 1},
            ],
        }
    ]

    links = client.list_links("p1")

    assert links == [gc.LinkInfo(link_id="l1", node_ids=["n1", "n2"])]
    assert links[0].node_ids == ["n1", "n2"]
    connector.get.assert_called_once_with("links", project_id="p1")


def test_unreachable_server(client, connector):
    connector.get.side_effect = ConnectionError("refused")
    with pytest.raises(gc.Gns3Error, match="localhost:3080"):
        client.version()


def test_http_error_surfaces_gns3_detail(client, connector):
    # gns3fy formats server-side errors as "status: message"; the status code is
    # server bookkeeping, not something the user needs echoed back to them.
    connector.http_call.side_effect = requests.HTTPError(
        "409: node name already used in this project"
    )

    with pytest.raises(gc.Gns3Error) as excinfo:
        client.add_node("p1", "t1", "R1")

    assert str(excinfo.value) == "node name already used in this project"


def test_http_error_detail_from_response_body(client, connector):
    response = requests.Response()
    response.status_code = 500
    response.json = MagicMock(return_value={"status": 500, "message": "boom"})
    connector.get.side_effect = requests.HTTPError("500 Server Error", response=response)

    with pytest.raises(gc.Gns3Error) as excinfo:
        client.version()

    assert str(excinfo.value) == "boom"


def test_unreachable_server_has_no_http_detail(client, connector):
    connector.get.side_effect = requests.ConnectionError("refused")

    with pytest.raises(gc.Gns3TransportError) as excinfo:
        client.version()

    assert str(excinfo.value) == (
        "cannot reach GNS3 server at http://localhost:3080"
    )


def test_connector_initialised_with_base_url(monkeypatch, connector):
    fake_connector = MagicMock(return_value=connector)
    monkeypatch.setattr(gc, "Gns3Connector", fake_connector)

    gc.Gns3Client("http://192.0.2.10:3080")

    fake_connector.assert_called_once_with("http://192.0.2.10:3080")


def test_base_url_version_suffix_is_normalised(monkeypatch, connector):
    # Gns3Connector appends /v2 itself, so a /v2 in GNS3_BASE_URL would double it.
    fake_connector = MagicMock(return_value=connector)
    monkeypatch.setattr(gc, "Gns3Connector", fake_connector)

    client = gc.Gns3Client("http://192.0.2.10:3080/v2/")

    fake_connector.assert_called_once_with("http://192.0.2.10:3080")
    assert client.base_url == "http://192.0.2.10:3080"


def test_request_timeout_is_installed(monkeypatch, connector):
    connector.session = requests.Session()
    connector.session.headers["Accept"] = "application/json"
    connector.session.auth = ("user", "pass")
    monkeypatch.setattr(gc, "Gns3Connector", MagicMock(return_value=connector))

    gc.Gns3Client("http://localhost:3080")

    session = connector.session
    assert isinstance(session, gc._TimeoutSession)
    # gns3fy's headers and auth must survive the upgrade.
    assert session.headers["Accept"] == "application/json"
    assert session.auth == ("user", "pass")

    seen = _capture_send_kwargs(session)
    session.request("get", "http://localhost:3080/v2/version")
    assert seen["timeout"] == gc.REQUEST_TIMEOUT

    session.request("get", "http://localhost:3080/v2/version", timeout=1)
    assert seen["timeout"] == 1


def test_timeout_is_translated(client, connector):
    connector.get.side_effect = requests.Timeout("read timed out")

    with pytest.raises(gc.Gns3TimeoutError) as excinfo:
        client.version()

    assert str(excinfo.value) == (
        "timed out contacting GNS3 server at http://localhost:3080"
    )


def _capture_send_kwargs(session):
    """Stub a session's transport and record the kwargs requests passes it."""
    seen = {}

    def send(request, **kwargs):
        seen.update(kwargs)
        response = requests.Response()
        response.status_code = 200
        response._content = b"{}"
        response.request = request
        return response

    session.send = send
    return seen
