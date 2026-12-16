---
name: chatons-annotate
description: Generate summaries, roles and tags for pending graph nodes when explicitly asked to annotate
  a project or repair semantic search.
compatibility: Requires the Chatons Cartographes MCP server (chatons, version 4.x).
disable-model-invocation: true
allowed-tools: Read Grep Glob mcp__plugin_chatons_chatons__annotation_status mcp__plugin_chatons_chatons__get_pending_annotations
  mcp__plugin_chatons_chatons__find_low_quality_annotations
metadata:
  short-description: Enrich the graph for semantic search.
---

> **Hermes Agent** Run only on explicit user request.
> Read `skill_view(name="chatons:chatons", file_path="references/workspace.md")`.

# Chatons Cartographes: Annotate

Before the first MCP call, follow [workspace selection](../chatons/references/workspace.md).
Verify the intended worktree and reuse the initial index result for this phase.

Enrich the Chatons Cartographes graph with human-readable summaries, semantic tags, and role
descriptions so that `search` returns meaningful results for domain queries.

## When to use

- After initial indexing when `annotation_status` shows pending nodes
- When `search` results are poor or empty despite the graph being indexed
- When the user wants semantic search ("find auth code", "what handles payments")
- Only on explicit request. Never initiate annotation from an unrelated search.

## Workflow

The annotate skill orchestrator owns all MCP tool calls. The annotator agent receives
pre-fetched context and returns annotation results as JSON.

In Codex and Hermes, process each batch inline using the annotation fields in step 5, including
for large codebases. Skip Claude Code agent dispatch and keep all reads and writes
on the MCP server.

## MCP-only execution

Annotation must use the Chatons Cartographes MCP tools exclusively.

- Do not run scripts, CLIs, shell commands, Python snippets, Node snippets, `uv`,
  package tasks, database commands, or any other local process to annotate nodes.
- Do not read or write the graph database directly, even for bulk updates or cleanup.
- Do not use helper scripts from this repository, the skill directory, or reference
  docs as a shortcut for annotation.
- The only allowed way to read annotation work is through MCP tools such as
  `annotation_status()`, `get_pending_annotations(...)`, and
  `find_low_quality_annotations(...)`.
- The only allowed way to write annotation results is through MCP tools such as
  `submit_annotations(...)` and `requeue_low_quality_annotations(...)`.
- If MCP tools are unavailable or fail, stop and report the blocker instead of
  falling back to scripts or direct file/database access.

### 1. Ensure fresh graph

Call `index_codebase(full=false)` to ensure the graph is up to date.

### 2. Check status

Call `annotation_status()` to see how many nodes are pending, annotated, and failed.
If `pending` is 0, annotation is complete.

### 3. Fetch a batch

Call `get_pending_annotations(batch_size=N)` through MCP to receive pending nodes with:
- Source code and file context
- Neighbor information (what calls/imports the node)
- The seed taxonomy of suggested tags
- `recommended_model_tier` (`fast` or `strong`) for advisory model routing
- `requeue_reason` when a previous annotation was rejected by quality gates

### 4. Format context for the annotator agent

Prepare the batch data as structured context for the annotator agent:
- Include each node's qualified name, source code, file path, and metadata
- Include neighbor context (callers, callees, imports) from the batch
- Include the seed taxonomy reference
- Tell the annotator to honor `recommended_model_tier` and to directly address
  any `requeue_reason`

### 5. Dispatch annotator agent

Generate one annotation per node inline or delegate a batch to `chaton-cartographe`
through the [context bundle](../chatons/references/bundle-format.md). For delegation
require `status="ok"` and extract `findings_or_observations` from the
[agent envelope](../chatons/references/agent-output-contract.md). Each entry has
`qualified_name`, `summary`, `tags`, `role` and `failed`.

### 6. Submit results

Verify exactly one result per requested qualified name. Reject duplicate or
out-of-batch names. Only the main conversation calls `submit_annotations(annotations=[...])`.
Check written, skipped and failed counts before continuing.

### 7. Repeat

Check if more nodes are pending with `annotation_status()`. If `pending > 0`, loop
back to step 3 and fetch the next batch. If no progress is made or a batch
repeats unchanged, stop and report skipped or failed nodes.

### Quality gates

Before starting a cleanup pass, call `find_low_quality_annotations(limit=N)` to audit
annotated nodes for placeholder summaries, too-short summaries, missing name references,
or generic fallback roles. To repair them, call
`requeue_low_quality_annotations(dry_run=true)` first, inspect the reasons, then call
`requeue_low_quality_annotations(dry_run=false)` to mark them pending for the next pass.

## Parallel processing for large codebases

For codebases with **50+ pending nodes**, dispatch the annotation fan-out via
[`../chatons/references/workflows/annotate.orch.js`](../chatons/references/workflows/annotate.orch.js):

1. Check total pending count with `annotation_status`.
2. Fetch one batch via `get_pending_annotations(batch_size=100)` and split it into disjoint
   groups by qualified name. Repeated reads can return the same pending nodes. Tier each group by its
   `recommended_model_tier` per
   [`../chatons/references/dispatch-policy.md`](../chatons/references/dispatch-policy.md).
3. Write each batch into the Context Bundle and dispatch `chaton-cartographe` agents in
   parallel; each returns its annotation JSON (it does NOT submit).
4. **Submit run boundary (spec §8):** back in the main loop, call `submit_annotations(...)`
   for each batch's results — agents are MCP-free, so the orchestrator owns every
   `submit_annotations` call. A batch that throws / returns empty / returns schema-invalid is
   recorded `failed` in the ledger and re-dispatched once, never dropped (spec §6). Loop until
   the pending set is drained.

See the `chaton-cartographe` agent definition for the agent's input/output contract.

## Seed taxonomy

Use these tags when they fit, but don't force them:

`authentication`, `database`, `api`, `validation`, `configuration`, `middleware`,
`service`, `model`, `controller`, `utility`, `testing`, `error-handling`,
`caching`, `logging`, `serialization`, `formatting`, `parsing`, `io`

Create new tags for domain-specific concepts (e.g., "payment-processing", "websocket").

## Quality guidance

- **Be specific** — "Formats datetime to ISO 8601" beats "Formatting utility"
- **Use neighbor context** — understanding callers helps summarize accurately
- **Skip trivial nodes quickly** — simple getters/constants need only terse summaries
- **Mark uncertain nodes as failed** — better to retry than to pollute the graph

## Tips

- Start with `batch_size=10`, adjust based on node complexity
- Run annotation after major code changes to keep semantic search accurate
- See `../chatons/references/annotation-workflow.md` only as documentation for the
  MCP workflow, never as permission to run helper scripts
- See `../chatons/references/tool-reference/` for MCP parameter details

## Orchestration

- **Orchestration script:** `../chatons/references/workflows/annotate.orch.js`
- **Dispatch policy:** `../chatons/references/dispatch-policy.md`
