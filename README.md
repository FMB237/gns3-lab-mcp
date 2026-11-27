# gns3-lab-mcp

[![CI](https://github.com/FMB237/gns3-lab-mcp/actions/workflows/ci.yml/badge.svg)](https://github.com/FMB237/gns3-lab-mcp/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)

An MCP server that lets an AI agent build real network labs in
[GNS3](https://www.gns3.com/): create a project, add routers, switches, and
hosts from the templates your GNS3 server already has, cable their ports
together, start them, and hand back a Mermaid diagram of the result. It wraps
the GNS3 controller's REST API through
[`gns3fy`](https://github.com/davidban77/gns3fy), turns every response into
clean JSON (or a friendly `Error: ...` string), and ships an
[agent skill](SKILL.md) that teaches the complete lab-design workflow.

The distribution is named **`gns3-lab-mcp`** (PyPI publication pending —
install from GitHub below); the import package is `gns3_mcp`.

![An agent building a two-router OSPF lab with gns3-lab-mcp](docs/assets/demo.gif)

> Recorded live against a GNS3 2.2.61 controller: the agent creates a project,
> adds two routers, cables them, starts them, and renders the diagram below in
> about 15 seconds. [SKILL.md](SKILL.md) documents the full workflow.

```mermaid
graph TD
    n0["R1"]
    n1["R2"]
    n0 --- n1
```

## Requirements

- GNS3 2.2 or newer, with its controller reachable over HTTP
  (default `http://localhost:3080`). `GNS3_BASE_URL` may include or omit a
  trailing `/v2`.
- Node templates with their images installed on that controller — the server
  can list and add nodes, but it cannot install images.
- No system Python setup is needed: `uv` builds and runs the server in an
  isolated environment.

## Install

Until the package is published on PyPI, install it straight from GitHub.
`uv` builds it in an isolated environment and puts the `gns3-lab-mcp` console
script on your `PATH`:

```bash
uv tool install --from git+https://github.com/FMB237/gns3-lab-mcp gns3-lab-mcp
```

The console script starts the MCP server on stdio. Point it at a GNS3
controller other than the default with:

```bash
GNS3_BASE_URL=http://192.168.1.10:3080 gns3-lab-mcp
```

Once the package is published, the shorter `uvx gns3-lab-mcp` works the same
way without a persistent install. To upgrade after pulling new commits:

```bash
uv tool install --force --from git+https://github.com/FMB237/gns3-lab-mcp gns3-lab-mcp
```

## Client configuration

Both examples assume you ran the `uv tool install` above so `gns3-lab-mcp` is
on your `PATH`; once the package is published you can swap it for
`uvx gns3-lab-mcp` in either snippet.

### OpenCode

Add this to `opencode.json` (project or global):

```json
{
  "$schema": "https://opencode.ai/config.json",
  "mcp": {
    "gns3": {
      "type": "local",
      "command": ["gns3-lab-mcp"],
      "enabled": true,
      "environment": {
        "GNS3_BASE_URL": "http://localhost:3080"
      }
    }
  }
}
```

### Claude Code

Add this to `.mcp.json` in the project root, or use `claude mcp add`:

```json
{
  "mcpServers": {
    "gns3": {
      "command": "gns3-lab-mcp",
      "env": {
        "GNS3_BASE_URL": "http://localhost:3080"
      }
    }
  }
}
```

## Tools

Every tool returns text. Mutating tools return the created or changed object as
indented JSON; failures come back as a string starting with `Error:` rather
than raising.

Error handling is deliberately split: failures to reach the controller say
`cannot reach GNS3 server at <url>` (with the `is gns3server running?` hint on
`gns3_version`), a request that hangs for 30 seconds says `timed out contacting
GNS3 server at <url>`, and a controller that answers with an HTTP error returns
GNS3's own message — for example `node name already used in this project`,
without the status-code prefix gns3fy adds.

| Tool | Arguments | Returns |
| --- | --- | --- |
| `ping` | — | `pong` when the MCP server is alive |
| `gns3_version` | — | GNS3 server version information |
| `list_projects` | — | JSON list of `{project_id, name, status}` |
| `create_project` | `name` | JSON `{project_id, name, status}` |
| `open_project` | `project_id` | JSON `{project_id, status: "opened"}`; already-open projects are left alone |
| `list_templates` | — | JSON list of `{template_id, name, category}` |
| `list_nodes` | `project_id` | JSON list of `{node_id, name, status, node_type}` |
| `add_node` | `project_id`, `template_id`, `name` | JSON node `{node_id, name, status, node_type}` |
| `start_node` | `project_id`, `node_id` | JSON `{project_id, node_id, status: "started"}` |
| `stop_node` | `project_id`, `node_id` | JSON `{project_id, node_id, status: "stopped"}` |
| `add_link` | `project_id`, `node_a_id`, `adapter_a`, `port_a`, `node_b_id`, `adapter_b`, `port_b` | JSON link `{link_id, node_ids}` |
| `list_links` | `project_id` | JSON list of `{link_id, node_ids}` |
| `draw_topology` | `project_id` | Mermaid `graph TD` diagram as text |

Notes:

- `add_node` has no position arguments: nodes are created at canvas position
  `(0, 0)` and overlap until moved in the GNS3 GUI. `draw_topology` is
  unaffected — it draws from nodes and links, not coordinates.
- Link ports are zero-based (`adapter_a=0, port_a=0` is the first port on the
  first adapter). GNS3 rejects a port that is already in use.
- The server does not configure devices, open consoles, delete objects, or take
  snapshots.

## Agent skill

[`SKILL.md`](SKILL.md) is an Agent-Skills-standard skill named
`gns3-lab-designer`. It covers template discovery, the build workflow, naming
conventions (`R1`, `R2`, `SW1`), a worked two-router OSPF example, and
troubleshooting. Install it by copying it into your agent's skills directory,
for example:

```bash
mkdir -p ~/.claude/skills/gns3-lab-designer
cp SKILL.md ~/.claude/skills/gns3-lab-designer/SKILL.md
```

## Development

```bash
uv sync
uv run pytest tests/ -v
```

The README demo GIF is a real recording: [asciinema](https://asciinema.org)
captures a scripted MCP session against a local GNS3 controller and
[agg](https://github.com/asciinema/agg) renders it to `docs/assets/demo.gif`.

## License

[MIT](LICENSE)
