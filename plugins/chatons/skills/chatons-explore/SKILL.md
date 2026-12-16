---
name: chatons-explore
description: Map an unfamiliar module, explain a symbol or trace how files fit together. Use for code
  navigation and architecture questions.
compatibility: Requires the Chatons Cartographes MCP server (chatons, version 4.x).
argument-hint: '[file path or symbol]'
allowed-tools: Read Grep Glob mcp__plugin_chatons_chatons__query_node mcp__plugin_chatons_chatons__batch_query_nodes
  mcp__plugin_chatons_chatons__get_context_summary mcp__plugin_chatons_chatons__get_file_structure mcp__plugin_chatons_chatons__find_dependents
  mcp__plugin_chatons_chatons__find_dependencies mcp__plugin_chatons_chatons__rank_nodes mcp__plugin_chatons_chatons__search
  mcp__plugin_chatons_chatons__annotation_status
metadata:
  short-description: Explore modules, symbols and calls.
---

> **Hermes Agent** Use the user's input for unexpanded arguments.
> Read `skill_view(name="chatons:chatons", file_path="references/workspace.md")`.

# Explore the project

Before the first MCP call, follow [workspace selection](../chatons/references/workspace.md).
Verify the intended worktree and reuse the initial index result for this phase.

Use the requested file or symbol, or start with an overview if no target was given.
Only the main conversation calls MCP. Run inline.

1. Refresh with `index_codebase(full=false)` if necessary. Check `annotation_status()`.
   When coverage is below 30%, rely on definitions and edges, mention limited
   summaries and offer `chatons-annotate` if useful. Never start annotation automatically.
2. Pick the narrowest query for the question.
   - **Overview** — `rank_nodes(limit=10)` identifies starting points. Pass their file
     paths to `get_context_summary(file_paths=[...])`.
   - **One file** — `get_file_structure(file_path=...)` shows definitions and ranges.
   - **Symbol** — `query_node(name=...)`, or `batch_query_nodes(names=[...],
     include_neighbors=true)` for several. Disambiguate with qualified names.
   - **Relationships** — `find_dependents(name=..., max_depth=2)` for callers
     and `find_dependencies(name=..., max_depth=2)` for dependencies.
   - **Concept** — `search(query=...)` finds names and annotated summaries.
3. Start with `response_shape="compact"` where supported. Follow `next_cursor`
   only if more evidence is needed. Verify uncertain edges in the source.
4. Answer with a short map of the relevant definitions, paths, line ranges and
   relationships. Distinguish inferred behavior from confirmed calls. A missing
   node may mean an unsupported file, stale index or ambiguous name.

See [tool details](../chatons/references/tool-reference/) as needed.
