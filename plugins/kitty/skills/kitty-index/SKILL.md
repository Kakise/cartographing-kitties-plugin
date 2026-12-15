---
name: kitty-index
description: Build or refresh the project graph on request. Supports incremental updates and explicit
  full rebuilds.
compatibility: Requires the Cartographing Kittens MCP server (kitty, version 3.x).
argument-hint: '[full]'
disable-model-invocation: true
allowed-tools: mcp__plugin_kitty_kitty__index_codebase
metadata:
  short-description: Index the project graph.
---

> **Hermes Agent** Run only on explicit user request.
> Use the user's input for unexpanded arguments.
> Read `skill_view(name="kitty:kitty", file_path="references/workspace.md")`.

# Index the project

Treat $ARGUMENTS as a mode, never a shell command. Follow
[workspace selection](../kitty/references/workspace.md). Pass the intended
absolute worktree to `index_codebase(project_root=<absolute workspace>, full=false)`.
Use `full=true` only for an explicit full rebuild or re-index request.

Report the verified `project_root`, files parsed and deleted, nodes and edges
created, and any errors.
These are counts for this pass. If nothing changed, say so. If the call fails,
report the failure and stop before drawing conclusions about the graph.
