# Launch kit — gns3-lab-mcp

Ready-to-paste copy for each channel. Repo: https://github.com/FMB237/gns3-lab-mcp
Demo GIF: `docs/assets/demo.gif` (real recording, GNS3 2.2.61).

Post the PyPI announcement only after the package is published — the copy below
assumes `uvx gns3-lab-mcp` works.

## One-liner

MCP server + agent skill that lets AI coding agents build and run GNS3 network
labs: create projects, cable routers and switches, start nodes, and get a
Mermaid diagram back.

## Short description (160 char, for directories)

MCP server that lets AI agents build real GNS3 network labs — projects, nodes,
links, start/stop, and Mermaid topology diagrams. Works with any MCP client.

## Reddit — r/networking

**Title:** I built an MCP server that lets Claude/OpenCode build GNS3 labs

**Body:**

I'm a student, and I got tired of clicking through GNS3 to wire up the same
two-router lab every time I wanted to test something. So I built an MCP server
that gives an agent 13 tools over the GNS3 API: create a project, add nodes
from your existing templates, cable specific adapters/ports, start and stop
them, and render the topology as Mermaid.

It ships with an agent skill (`gns3-lab-designer`) that encodes the workflow:
discover templates, use consistent names (R1, R2, SW1), build, then verify.

What it does not do: configure devices, open consoles, delete projects, or
install images. It builds the lab; you still drive the config.

- Repo: https://github.com/FMB237/gns3-lab-mcp
- Install: `uv tool install --from git+https://github.com/FMB237/gns3-lab-mcp gns3-lab-mcp`
- MIT, Python 3.11+, works with OpenCode and Claude Code
- The README GIF is a real recording against GNS3 2.2.61 — the whole lab takes
  about 15 seconds

Happy to hear what would make it useful for your own labs. Console access via
telnet is the next thing on my list.

## Reddit — r/ccna

**Title:** Built an MCP server so an AI agent can build your GNS3 practice labs

**Body:**

If you're studying for CCNA/CCNP and rebuilding the same topologies in GNS3
over and over, this might save you some clicking.

It's an MCP server: you tell your agent "build me a two-router OSPF lab", and
it creates the project, adds the routers from your templates, cables them, and
starts them. You get a Mermaid diagram of what it built, and then you do the
actual configuration yourself — which is the part you're studying anyway.

The skill file has a worked two-router OSPF example and naming conventions.

- Repo: https://github.com/FMB237/gns3-lab-mcp
- Free, MIT, runs locally against your own GNS3 server

I'd love feedback from people actually using it for labs — especially which
topologies you rebuild most.

## Hacker News — Show HN

**Title:** Show HN: MCP server that lets AI agents build GNS3 network labs

**Body:**

I built an MCP server for GNS3, the network emulator a lot of people use for
CCNA/CCNP practice and for testing configs.

The agent gets 13 tools: list projects/templates/nodes, create a project, add
nodes from templates, cable specific adapter/port pairs, start/stop nodes, list
links, and draw the topology as Mermaid. There's also an agent skill that
describes the intended workflow, naming conventions, and a worked example.

Implementation notes: Python 3.11+, official `mcp` SDK (FastMCP), `gns3fy` for
the GNS3 v2 API. Tools never raise — failures come back as `Error: ...` strings.
Transport failures, 30-second timeouts, and GNS3's own HTTP errors are reported
distinctly, so "server down" doesn't get confused with "bad request". Tests are
51 passing, CI on 3.11–3.14; the demo GIF in the README is a real recording.

One thing worth calling out: the original node-creation endpoint I used worked
against mocks but failed live on GNS3 2.2.61 (`Compute ID None doesn't exist`
for builtin templates). The live run forced a switch to `POST /projects/{id}/nodes`
with `template_type`/`compute_id` from the template. That's the kind of bug
mocks don't catch, and it's why the integration test exists.

Not trying to replace the GNS3 GUI — this is for the repetitive "stand up the
lab so I can configure it" step.

## GNS3 community forum

**Title:** MCP server for GNS3 — let an AI agent build the lab, then configure it yourself

**Body:**

I've been using GNS3 for practice labs and built a small MCP server that lets
an AI agent (Claude Code, OpenCode, anything MCP-capable) drive the GNS3 API:
create a project, add nodes from your templates, cable adapter/port pairs,
start/stop, and return a Mermaid diagram.

It's deliberately scoped to lab construction — no device configuration, no
image installation. The agent skill documents the workflow and naming
conventions, and the README has a real recording against 2.2.61.

Repo: https://github.com/FMB237/gns3-lab-mcp (MIT)

Feedback welcome, especially from anyone running it against a remote GNS3
server or non-VPCS templates.

## MCP directories

| Directory | Where | What to paste |
| --- | --- | --- |
| mcp.so | https://mcp.so/submit | Repo URL + short description |
| PulseMCP | https://www.pulsemcp.com/submit | Repo URL + short description + category "Infrastructure" |
| Smithery | https://smithery.ai (sign in, "Add server") or `npx @smithery/cli` | Repo URL, stdio transport, command `gns3-lab-mcp` |
| Glama | https://glama.ai/mcp/servers (submit) | Repo URL |
| awesome-mcp-servers | PR against the list | One line: `- [gns3-lab-mcp](https://github.com/FMB237/gns3-lab-mcp) — build GNS3 network labs` |

## X / LinkedIn

Built an MCP server that lets AI agents build real GNS3 labs.

Tell the agent "build me a two-router OSPF lab" → it creates the project, adds
the nodes, cables the ports, starts them, and draws the topology.

Real recording, MIT, runs against your own GNS3 server:
https://github.com/FMB237/gns3-lab-mcp

#networking #ccna #mcp #aiagents

## Pre-post checklist

- [x] Repo public with README, SKILL.md, LICENSE, CI badge
- [x] Real demo GIF in the README
- [x] GitHub release v0.1.0 with notes
- [ ] Package on PyPI (blocked: needs a PyPI token or trusted publisher)
- [ ] Post to Reddit / HN / GNS3 forum (needs your accounts)
- [ ] Submit to MCP directories (needs your logins)
- [ ] Pin the repo on your GitHub profile
