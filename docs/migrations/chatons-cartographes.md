# Move to Chatons Cartographes 4.0.0

Cartographing Kittens is now **Chatons Cartographes**. The code is the same: the
Python package (`cartograph`), the graph database under `.pawprints/`, project
memory, the 27 MCP tool names, the three prompts and the 14 skills behave as
before. Install identities changed, so each client needs one update.

## What changed

| Before | After |
|--------|-------|
| Repository `Kakise/cartographing-kitties-plugin` | `Kakise/chatons-cartographes-plugin` (GitHub redirects old URLs) |
| Plugin `kitty` | `chatons` |
| MCP server key `kitty` | `chatons` |
| Marketplaces `cartographing-kitties` (Claude Code) and `cartographing-kittens` (Codex) | `chatons-cartographes` for both |
| PyPI package and server command `cartographing-kittens` | `chatons-cartographes` |
| Skills `kitty`, `kitty-*` | `chatons`, `chatons-*` (`/chatons:chatons-plan`, `$chatons:chatons-plan`) |
| Agents `cartographing-kitten`, `expert-kitten-*`, `librarian-kitten` | `chaton-cartographe`, `chaton-expert-*`, `chaton-libraire` |
| Utility CLIs `kitty-*` | `chatons-*` (`chatons-graph`, `chatons-plan-status`, …) |
| Claude Code tool prefix `mcp__plugin_kitty_kitty__` | `mcp__plugin_chatons_chatons__` |
| Hermes tool prefix `mcp__kitty__` | `mcp__chatons__` |
| Environment variables `KITTY_*` | `CHATONS_*` |

`CHATONS_PROJECT_ROOT`, `CHATONS_STORAGE_ROOT`, `CHATONS_PLUGIN_ROOT` and
`CHATONS_EMBED_MODEL_PATH` are canonical. The previous `KITTY_*` and
`CARTOGRAPH_*` names of those four variables are still honoured, so existing
client configuration keeps working.

## Update a client

Remove the old plugin and marketplace, then follow the
[install instructions](../../README.md#install-the-chatons-cartographes-plugin).

Claude Code:

```bash
claude plugin uninstall kitty@cartographing-kitties
claude plugin marketplace remove cartographing-kitties
```

Codex:

```bash
codex plugin remove kitty@cartographing-kittens
codex plugin marketplace remove cartographing-kittens
```

Hermes Agent:

```bash
hermes plugins remove kitty
```

Allow-lists that name MCP tools or skills by their old prefix need the new
`chatons` names. A manual MCP client entry (`.mcp.json`, Hermes
`mcp_servers.kitty`) keeps precedence over the plugin: update its server key,
command and `--from` arguments, or remove it, otherwise the client silently
runs the old 3.x server.

## Maintainers

The first 4.x publish needs the `chatons-cartographes` project on PyPI with a
pending GitHub trusted publisher for this repository and `publish.yml`; trusted
publishers do not follow the rename from `cartographing-kittens`.
