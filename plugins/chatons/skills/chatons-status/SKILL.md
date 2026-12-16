---
name: chatons-status
description: Check graph size, annotation coverage and recent memory counts. Use for a read-only health
  report without refreshing the index.
compatibility: Requires the Chatons Cartographes MCP server (chatons, version 4.x).
allowed-tools: mcp__plugin_chatons_chatons__annotation_status mcp__plugin_chatons_chatons__query_litter_box
  mcp__plugin_chatons_chatons__query_treat_box
metadata:
  short-description: Inspect graph and memory status.
---

> **Hermes Agent** Read `skill_view(name="chatons:chatons", file_path="references/workspace.md")`.

# Inspect project status

This is a read-only check. If the [workspace](../chatons/references/workspace.md)
is unbound, suggest `chatons-index` and stop without indexing or creating files.

Call `annotation_status()`. Add pending, annotated and failed for the total.
Stale annotations are a subset of annotated nodes. Report stale separately and
compute coverage as annotated divided by total. For zero nodes, report an
empty graph and suggest `chatons-index` instead of dividing by zero.

Call `query_litter_box(limit=20)` and `query_treat_box(limit=20)`. Summarize
the returned entries by category, without exposing lesson text. Label counts
as the latest sample of up to 20 per box. Report unavailable data separately
from zero counts. Do not refresh the graph or write memory.
