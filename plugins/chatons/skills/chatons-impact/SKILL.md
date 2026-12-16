---
name: chatons-impact
description: Find what calls, imports or depends on a symbol. Use before a rename, deletion or refactor
  to identify affected files and tests.
compatibility: Requires the Chatons Cartographes MCP server (chatons, version 4.x).
argument-hint: '[symbol or file path]'
allowed-tools: Read Grep Glob mcp__plugin_chatons_chatons__query_node mcp__plugin_chatons_chatons__get_file_structure
  mcp__plugin_chatons_chatons__find_dependents mcp__plugin_chatons_chatons__find_dependencies mcp__plugin_chatons_chatons__rank_nodes
  mcp__plugin_chatons_chatons__validate_graph mcp__plugin_chatons_chatons__annotation_status
metadata:
  short-description: Trace dependencies and assess change impact.
---

> **Hermes Agent** Use the user's input for unexpanded arguments.
> Read `skill_view(name="chatons:chatons", file_path="references/workspace.md")`.

# Chatons Cartographes: Impact Analysis

Before the first MCP call, follow [workspace selection](../chatons/references/workspace.md).
Verify the intended worktree and reuse the initial index result for this phase.

Assess the blast radius of changes and understand dependency chains using
Chatons Cartographes' transitive graph traversal.

Use the supplied symbol or file. For a file, resolve the relevant definitions
through `get_file_structure(file_path=...)` after indexing. Run the analysis inline.
For dense dependency trees, optionally prepare the [context bundle](../chatons/references/bundle-format.md)
and [dispatch an impact pass](../chatons/references/workflows/impact.orch.js) in Claude Code.

### Step 1: Index & Check Coverage

1. Call `index_codebase(full=false)` to ensure the graph is fresh
2. Call `annotation_status()` — check coverage percentage
   - If coverage <30%, warn: "Annotation coverage is low (X%). Impact analysis may miss semantic relationships. Consider running `chatons-annotate` first."

### Step 2: Build Impact Context

1. **Identify the target** — Call `query_node(name="TargetSymbol")` to confirm the right
   node and capture its metadata, neighbors, and edge kinds.

2. **Assess blast radius** — Call `find_dependents(name="TargetSymbol", max_depth=4)` for
   the transitive blast radius. Pay attention to:
   - `depth: 1` = direct dependents (most affected)
   - Higher depth = transitive (may need testing but less likely to break)

3. **Understand upstream constraints** — Call `find_dependencies(name="TargetSymbol", max_depth=3)`
   to see what the target relies on.

4. **Rank by importance** — Call `rank_nodes(scope=dependent_files)` to weight which
   dependents are most structurally important (highest-ranked dependents deserve the
   most attention).

5. **Structural health check** — Call `validate_graph(scope=target_files)` to detect
   dangling edges, orphaned nodes and stale annotations in the affected area.

6. **Filter by relationship type** — use `edge_kinds` to focus:
   - `["calls"]` — who calls this function?
   - `["imports"]` — who imports this module?
   - `["inherits"]` — what subclasses this class?

### Step 3. Prepare the evidence

Use [the context format](../chatons/references/subgraph-context-format.md).
Include coverage, target and location, direct and indirect dependents, upstream
constraints, importance, graph health and any incomplete results.

### Step 4: Dispatch the impact lens (optional)

Dispatch a single **`chaton-libraire`** under the impact lens via `impact.orch.js`, passing
the bundle path, the target symbol name, and the user's question/intent. A return that throws /
is empty / is schema-invalid is recorded `failed` in the ledger, never dropped (spec §6). For
small blast radii the orchestrator may skip the dispatch and summarize inline.

### Step 5: Present Results

Relay the agent's findings to the user, including:
- Impact summary with severity assessment
- List of affected files and symbols ranked by importance
- Recommended actions (test updates, contract checks, etc.)

### Interpreting results

- **High dependent count at depth 1** → change will have wide direct impact, proceed carefully
- **Deep dependency chains** → consider whether transitive dependents will actually break
- **Cross-file dependents** → identify test files that need updating
- **No dependents found** → check public APIs, dynamic calls and unindexed consumers before declaring a change safe
- **High-importance dependents** → extra care needed, verify contracts

See [tool details](../chatons/references/tool-reference/) as needed.

## Orchestration

- **Orchestration script:** `../chatons/references/workflows/impact.orch.js`
- **Dispatch policy:** `../chatons/references/dispatch-policy.md`
