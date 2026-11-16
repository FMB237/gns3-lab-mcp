"""Value objects returned by the GNS3 client."""

from dataclasses import dataclass


@dataclass
class ProjectInfo:
    """A GNS3 project."""

    project_id: str
    name: str
    status: str


@dataclass
class TemplateInfo:
    """A GNS3 node template."""

    template_id: str
    name: str
    category: str


@dataclass
class NodeInfo:
    """A node inside a GNS3 project."""

    node_id: str
    name: str
    status: str
    node_type: str


@dataclass
class LinkInfo:
    """A link between two GNS3 nodes."""

    link_id: str
    node_ids: list[str]
