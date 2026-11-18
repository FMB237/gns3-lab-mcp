---
name: gns3-lab-designer
description: Build, wire, start, and inspect GNS3 network labs from an AI agent, then report the result as a Mermaid topology diagram.
---

# GNS3 Lab Designer

Use this skill when the user wants to create, populate, cable, start, or inspect
a GNS3 network lab: practice topologies, protocol labs (OSPF, BGP, VLANs,
routing), CCNA/CCNP-style scenarios, or a diagram of an existing project.

The `gns3-lab-mcp` server exposes GNS3 through thirteen MCP tools. It creates and
wires the lab; device configuration (IP addressing, routing protocols) happens
on the devices' consoles, normally in the GNS3 GUI.

## Prerequisites

- A running GNS3 controller reachable over HTTP (GNS3 2.2 or newer).
- Node templates whose images are installed on that controller. A template
  with a missing image can be listed and added, but its node will not start.
- `gns3-lab-mcp` registered with your MCP client (see the project README).
- The controller URL comes from `GNS3_BASE_URL`, default
  `http://localhost:3080`.

## Tool surface

All tools return text. Failures come back as a string starting with `Error:`
instead of raising, so read the response before assuming a call worked.

| Tool | Arguments | Returns |
| --- | --- | --- |
| `ping` | none | `pong` when the MCP server itself is alive |
| `gns3_version` | none | GNS3 server version information |
| `list_projects` | none | JSON list of `{project_id, name, status}` |
| `create_project` | `name` | JSON `{project_id, name, status}` |
| `open_project` | `project_id` | JSON `{project_id, status: "opened"}`; does nothing if already open |
| `list_templates` | none | JSON list of `{template_id, name, category}` |
| `list_nodes` | `project_id` | JSON list of `{node_id, name, status, node_type}` |
| `add_node` | `project_id`, `template_id`, `name` | JSON node `{node_id, name, status, node_type}` |
| `start_node` | `project_id`, `node_id` | JSON `{project_id, node_id, status: "started"}` |
| `stop_node` | `project_id`, `node_id` | JSON `{project_id, node_id, status: "stopped"}` |
| `add_link` | `project_id`, `node_a_id`, `adapter_a`, `port_a`, `node_b_id`, `adapter_b`, `port_b` | JSON link `{link_id, node_ids}` |
| `list_links` | `project_id` | JSON list of `{link_id, node_ids}` |
| `draw_topology` | `project_id` | Mermaid `graph TD` diagram as text |

## Lab-design workflow

Follow this order. Reuse the ids each call returns; never invent an id.

1. **Check the connection.** `gns3_version`. If it returns
   `Error: cannot reach GNS3 server ... is gns3server running?`, stop and ask
   the user to start the GNS3 controller; nothing else will work.
2. **Find a template.** `list_templates`, then choose by `name`/`category`
   (for example a router template named `IOSv` or `c7200`, or an Ethernet
   switch template). Templates are per-server; their ids are UUIDs, so always
   copy the id from the listing rather than guessing one.
3. **Create or reopen the project.** `create_project` with a short, descriptive
   name such as `ospf-lab` or `vlan-trunking`. For an existing lab, use
   `list_projects` and then `open_project`.
4. **Add nodes.** One `add_node` call per device, using the chosen
   `template_id` and a unique `name`.
5. **Add links.** One `add_link` call per cable, using the node ids from
   step 4. Ports are zero-based: the first link on a device normally uses
   `adapter_a=0, port_a=0`, the next free port is `port=1`, and so on. If GNS3
   rejects a port as in use, try the next port number on the same adapter.
6. **Start devices.** `start_node` for each node that should boot. A failed
   start names the reason (typically a missing image); relay it to the user
   instead of retrying blindly.
7. **Draw and report.** `draw_topology` returns Mermaid text for the finished
   lab. Use `list_nodes` and `list_links` if you also need ids or statuses.

To verify a link exists, `list_links` returns each link's `node_ids`. To check
whether devices finished booting, `list_nodes` reports each node's `status`.

## Naming conventions

Use short, conventional, unique names — they become the labels in
`draw_topology` output:

- Routers: `R1`, `R2`, `R3`, ...
- Switches: `SW1`, `SW2`, ...
- Firewalls: `FW1`, ...
- End hosts / servers: `PC1`, `SRV1`, ...

GNS3 rejects duplicate node names inside one project. Keep names free of
quotes, brackets, and newlines; Mermaid labels escape them, but the raw names
are easier to read in the GNS3 GUI.

## Node positioning

`add_node` creates every node at canvas position `(0, 0)`, so nodes overlap in
the GNS3 GUI until someone drags them apart. This does not affect
`draw_topology`: the diagram is built from nodes and links, not coordinates.
Mention the overlap when handing the lab to the user.

## Worked example: two routers, one link, OSPF

Goal: `R1` and `R2` connected on `10.0.0.0/24`, sharing routes through OSPF
area 0.

```text
list_templates()
# pick the router template, e.g. {"template_id": "<iosv-id>",
#                                 "name": "IOSv", "category": "router"}

create_project(name="ospf-lab")
# {"project_id": "<pid>", ...}

add_node(project_id="<pid>", template_id="<iosv-id>", name="R1")
# {"node_id": "<r1>", "name": "R1", ...}
add_node(project_id="<pid>", template_id="<iosv-id>", name="R2")
# {"node_id": "<r2>", "name": "R2", ...}

add_link(project_id="<pid>", node_a_id="<r1>", adapter_a=0, port_a=0,
         node_b_id="<r2>", adapter_b=0, port_b=0)
# {"link_id": "<link>", "node_ids": ["<r1>", "<r2>"]}

start_node(project_id="<pid>", node_id="<r1>")
start_node(project_id="<pid>", node_id="<r2>")

draw_topology(project_id="<pid>")
```

`draw_topology` returns:

```mermaid
graph TD
    n0["R1"]
    n1["R2"]
    n0 --- n1
```

The tools do not open device consoles or push configuration. Give the user the
commands to paste into each console (interface names depend on the template):

On `R1`:

```text
enable
configure terminal
hostname R1
interface GigabitEthernet0/0
 ip address 10.0.0.1 255.255.255.0
 no shutdown
router ospf 1
 network 10.0.0.0 0.0.0.255 area 0
end
write memory
```

On `R2`:

```text
enable
configure terminal
hostname R2
interface GigabitEthernet0/0
 ip address 10.0.0.2 255.255.255.0
 no shutdown
router ospf 1
 network 10.0.0.0 0.0.0.255 area 0
end
write memory
```

Then verify from `R1` with `show ip ospf neighbor` (expect `R2` in `FULL`
state) and `show ip route ospf`.

## Reporting back

A good lab hand-off contains:

- project name and id,
- a table of devices: name, node id, template, status,
- a table of links in `name:adapter/port` form,
- the Mermaid diagram from `draw_topology`, in a fenced `mermaid` block,
- what remains for the human: moving nodes on the canvas, console
  configuration, or fixing a device that failed to start.

## Troubleshooting

| Response | Meaning | Next step |
| --- | --- | --- |
| `Error: cannot reach GNS3 server at ... is gns3server running?` | Controller down or wrong URL | Ask the user to start GNS3 or set `GNS3_BASE_URL` |
| `Error: timed out contacting GNS3 server at ...` | Host unreachable or not a GNS3 controller; every request has a 30 s timeout | Check `GNS3_BASE_URL` (a trailing `/v2` is accepted) and whether the host answers at all |
| `Error: node name already used in this project` | Duplicate `name` | Pick another name (`R3`, `SW2`, ...) |
| `Error: ... image ...` on `start_node` | Template image missing | Ask the user to install the image for that template |
| `Error: ... port ...` on `add_link` | Port already in use or out of range | Try the next port number; check the template's port count |
| `Error: unexpected response from GNS3 server` | Version/shape mismatch | Report the raw message; do not retry unchanged |

Any other `Error: <message>` whose text reads like GNS3's own wording is the
controller rejecting the call (duplicate name, busy port, missing image); quote
it to the user rather than retrying.

## Scope

These tools do not delete nodes, links, or projects, take snapshots, or type
into consoles. Build the lab with the tools, then hand console work to the
user or to the GNS3 GUI.
