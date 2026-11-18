"""Render a GNS3 topology as a Mermaid diagram."""

from .models import LinkInfo, NodeInfo

EMPTY_TOPOLOGY = "Empty topology — add nodes first."

# Characters that would end the quoted label or its node shape early, start a
# Mermaid entity reference, or split one node over several lines.
_LABEL_ESCAPES = {
    '"': "&quot;",
    "]": "&rsqb;",
    "#": "&num;",
    "\r": " ",
    "\n": " ",
}


def _label(name: str) -> str:
    """Escape a node name for a Mermaid quoted label.

    Replacing each Mermaid-corrupting character with an HTML character
    reference (or a space, for newlines) keeps the name readable while the
    diagram stays parseable.
    """
    return "".join(_LABEL_ESCAPES.get(char, char) for char in name)


def render_mermaid(nodes: list[NodeInfo], links: list[LinkInfo]) -> str:
    """Draw nodes and links as a Mermaid `graph TD` flowchart.

    Mermaid identifiers are positional (`n0`, `n1`, ...) because GNS3 node ids
    are UUIDs, which Mermaid does not accept unquoted; each node's GNS3 name is
    kept as its label. Links whose endpoints are not both in `nodes` are
    skipped rather than drawn as dangling references.
    """
    if not nodes:
        return EMPTY_TOPOLOGY

    aliases = {node.node_id: f"n{index}" for index, node in enumerate(nodes)}
    lines = ["graph TD"]
    lines.extend(
        f'    {aliases[node.node_id]}["{_label(node.name)}"]' for node in nodes
    )
    for link in links:
        endpoints = [aliases.get(node_id) for node_id in link.node_ids]
        if len(endpoints) != 2 or None in endpoints:
            continue
        lines.append(f"    {endpoints[0]} --- {endpoints[1]}")
    return "\n".join(lines)
