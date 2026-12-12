# Agent control: driving TouchDesigner through MCP

All servers below run code inside the user's TouchDesigner process. Treat them like a remote
Python shell: keep them on localhost, and confirm with the user before running anything that
deletes operators, writes files, or saves the project.

## 1. Derivative TDMCP (official, beta)
- Announced in a derivative.ca community post dated 25 Sept 2026
  (`/community-post/derivative-tdmcp-mcp-server-touchdesigner-beta/75406`). Repos: `github.com/TouchDesigner/TDMCP`,
  skills: `github.com/TouchDesigner/TDMCPSkills`. License: Derivative "Shared Use License"
  (use/modify for your projects; no redistribution of TDMCP itself).
- Form: one `TDMCP.tox`; the server runs **inside TD** (bundled Python), no separate process.
- Requirement: the README says **TouchDesigner 2025.33230 or newer**; the announcement post
  said 2025.33070 or later. Use the README's number.
- Endpoint: `http://127.0.0.1:13316/mcp` (streamable HTTP). Localhost-only by default;
  OAuth 2.1 consent ("Ask for authentication") on by default; optional HTTPS.
- Install (README): download `TDMCP.tox` from Releases, drag into the project root, turn on
  **Active** on its MCP page, choose your client in **Install For**, copy the generated
  **Add MCP** command and run it in your project directory, then pulse **Install Skills**.
  Claude Code command shown in the README:
  ```
  claude mcp add --transport http --scope local touchdesigner http://127.0.0.1:13316/mcp
  ```
  Claude Desktop: install `TDMCP.mcpb` via Settings > Extensions. Skills as a Claude Code
  plugin: `/plugin marketplace add TouchDesigner/TDMCPSkills` then
  `/plugin install tdmcp-skills@touchdesigner` (19 skills, `td-` prefix reserved).
- Tools (26, from docs/component.md): `project_info`, `list_operators`, `search_operators`,
  `get_operator_info`, `get_connections`, `get_help` (parameter names/types/menu values),
  `get_docs` (TD docs + Python API), `get_parameters`, `set_parameters`, `pulse_parameter`,
  `edit_custom_parameters`, `create_operator`, `build_network`, `wiring`, `edit_operator`,
  `reposition_operators`, `delete_operator`, `annotation`, `get_dat_content`,
  `set_dat_content` (optionally synced to a file), `get_errors`, `inspect_values`,
  `view_operator` (image of an OP's output), `get_cook_performance`, `execute_code`,
  `save_project`.
- Every agent change is one undo step; optional confirmation before deletes; the network
  editor follows the operators being touched. Derivative says code editing + live
  verification is the strongest use; building networks from scratch is "less tested".

## 2. touchdesigner-mcp (8beeeaaat, community, MIT)
- `github.com/8beeeaaat/touchdesigner-mcp`; npm package **`touchdesigner-mcp-server`**.
- TD side: download `touchdesigner-mcp-td.zip` from Releases, import
  `mcp_webserver_base.tox` (e.g. at `/project1/mcp_webserver_base`), keep the extracted
  folder layout (the .tox loads `modules/` by relative path). It runs a **WebServer DAT on
  port 9981** (`http://127.0.0.1:9981` default).
- Client side (installation guide): Node 22.18+, 24.x or 26+.
  ```
  claude mcp add -s user touchdesigner -- npx -y touchdesigner-mcp-server@latest
  ```
  or the plugin route: add the `8beeeaaat/touchdesigner-mcp` marketplace, install
  `touchdesigner@touchdesigner-mcp`, run `/touchdesigner:setup`. Claude Desktop: `.mcpb`
  bundle from Releases. Flags `--host=` / `--port=` only if TD is not at the default.
  Docker/HTTP mode exists (`TRANSPORT=http`, `http://localhost:6280/mcp`).
- Tools: `create_td_node`, `delete_td_node`, `describe_td_tools`, `exec_node_method`,
  `execute_python_script`, `get_td_class_details`, `get_td_classes`, `get_td_info`,
  `get_td_module_help`, `get_td_node_errors`, `get_td_node_parameters`, `get_td_nodes`,
  `get_top_image`, `update_td_node_parameters`. Prompts: search node, node connection,
  check node errors. Resources: not implemented.
- Compatibility is checked by API version between server and .tox (min API 1.3.0);
  `ECONNREFUSED` = TD not running or WebServer DAT inactive.

## 3. tdmcp / "MindDesigner" (Pantani, community, MIT)
- `github.com/Pantani/tdmcp`: large tool set (README cites 509 tools incl. generators like
  `create_feedback_network`, `create_audio_reactive`, `create_particle_system`).
- TD side: `tdmcp_bridge_package.tox` (drag into `/project1`, click Install). Bridge listens
  on **port 9980**, on **all interfaces** per README — set `TDMCP_BRIDGE_TOKEN` and/or
  `TDMCP_BRIDGE_ALLOW_EXEC=0` on untrusted networks. The README also offers a one-line
  Textport bootstrap that downloads and `exec`s remote Python: read that file before running
  it. Verify with `curl http://127.0.0.1:9980/api/info`.

## How an agent should work with any of them
1. **Inspect before building**: project info, list operators under the target COMP, read
   errors. Never assume `/project1` exists.
2. **Look up parameter names** (`get_help` / `get_td_node_parameters` / `par` dir) instead of
   guessing. Menu params take menu *names*.
3. **Build in a fresh Base COMP**, idempotently (destroy & recreate), like the scripts in
   `examples/` — they are designed to be pasted into `execute_code` /
   `execute_python_script` unchanged (set `ROOT_PATH` first).
4. **Verify**: read errors (`get_errors` / `get_td_node_errors`), sample values
   (`inspect_values`), and look at the image (`view_operator` / `get_top_image`) after each
   step. A network without errors can still be black.
5. **Check performance**: `get_cook_performance` or a Perform CHOP before calling it done.
6. Leave a Null at every output the user will reference, and say which path to use.

## Without MCP
TD's **Web Server DAT** (or a TCP/IP / OSC In DAT) + a callback that `exec`s or dispatches
commands is the do-it-yourself route — essentially what the community servers do. Only do
this on localhost and with an allow-list of commands.
