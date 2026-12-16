---
name: chatons-work
description: Implement or resume an approved plan in docs/plans/. Use when explicitly asked to execute
  its units and verify the changes.
compatibility: Requires the Chatons Cartographes MCP server (chatons, version 4.x).
argument-hint: '[plan file path]'
disable-model-invocation: true
allowed-tools: Read Grep Glob mcp__plugin_chatons_chatons__query_node mcp__plugin_chatons_chatons__get_file_structure
  mcp__plugin_chatons_chatons__find_dependents mcp__plugin_chatons_chatons__find_dependencies mcp__plugin_chatons_chatons__rank_nodes
  mcp__plugin_chatons_chatons__annotation_status mcp__plugin_chatons_chatons__graph_diff mcp__plugin_chatons_chatons__validate_graph
  mcp__plugin_chatons_chatons__query_litter_box mcp__plugin_chatons_chatons__query_treat_box mcp__plugin_chatons_chatons__plan_status
metadata:
  short-description: Execute and verify an approved plan.
---

> **Hermes Agent** Run only on explicit user request or as part of a user-requested `chatons-lfg` run.
> Use the user's input for unexpanded arguments.
> Read `skill_view(name="chatons:chatons", file_path="references/workspace.md")`.

# Execute a plan

Before the first MCP call, follow [workspace selection](../chatons/references/workspace.md).
Verify the intended worktree and reuse the initial index result for this phase.

<!-- entry-self-check -->
## Entry self-check

Call `plan_status(path)` on the requested plan. Start at `ready` or resume at
`in_progress`. Otherwise stop and route to `chatons-plan`. Skip completed and skipped
units after checking the recorded evidence. Preserve any edits in the workspace.
Attach the journal at `.pawprints/runs/<run-id>/`, recording the absolute plan path.

## Prepare

1. Read the plan and list units in dependency order. Honor the requested branch
   strategy. On a protected branch, offer an isolated branch or worktree using
   [the question protocol](../chatons/references/ask-user-protocol.md). In pipeline
   mode default to an isolated branch if the user did not specify a strategy.
2. Run `index_codebase(full=false)` and check `annotation_status()`. When coverage
   is below 30%, verify conclusions against definitions and targeted source lines.
3. Follow the [memory protocol](../chatons/references/memory-workflow.md). Call
   `query_litter_box(limit=20)` and `query_treat_box(limit=20)`, then search both
   for the strongest one or two terms. Include risks, patterns and any gaps in
   each unit's Memory Context.

## Implement each unit

1. Mark the start with `plan_set_unit_state(path, unit_id, "in_progress")`.
   Check the returned state. A failed plan mutation stops the workflow. Never
   hand-edit frontmatter state values or `**State:**` lines.
2. Use `get_file_structure(file_path=...)` for each existing target and
   `query_node(name=...)` for changed symbols. Inspect `find_dependents` and
   `find_dependencies` with `max_depth=2`. Use `rank_nodes(scope=unit_files)`
   to prioritize checks. Inspect literal text and unindexed sources directly.
3. Write a failing test or characterize current behavior as appropriate, then
   implement the unit following local conventions. Keep new code modular and
   prefer files below 300 nonblank lines. If an authored file would cross 400
   lines, look for a natural split and surface any unavoidable exception.
4. Check both requirements and code quality before accepting a unit. Run tests,
   fix failures, and inspect downstream callers for unintended changes.
5. In the main conversation run `index_codebase(full=false)` immediately followed
   by `graph_diff(file_paths=changed_files)`, then `validate_graph(scope=changed_files)`.
   Record the evidence in the journal. Resolve unexpected breakage before advancing.
6. Call `plan_set_unit_state(path, unit_id, "complete", commit=<reference>)`.
   Use an actual commit SHA only if committed. For uncommitted changes use
   a truthful working-tree reference like `worktree/feat-name`. Never claim
   unrelated HEAD commits as evidence. For an explicitly dropped unit use
   `plan_set_unit_state(..., "skipped", reason="<why>")`.
7. Save durable lessons from verified failures with `add_litter_box_entry`
   and validated practices with `add_treat_box_entry`. Use `source_agent="chatons:work"`.

## Optional delegation

Run inline by default, including in Codex and Hermes. In Claude Code, only delegate if workers
can write the assigned files and the tasks have disjoint ownership. Give each
worker a scoped section of the [context bundle](../chatons/references/bundle-format.md).
Use [work.orch.js](../chatons/references/workflows/work.orch.js) with
[resolved tiers](../chatons/references/dispatch-policy.md) when supported.
Never ask read-only researchers to implement changes. The main conversation owns
all MCP calls and plan writes. Retry failed items once, then surface unresolved
failures. Require both review gates to pass before accepting worker changes.

## Verify and hand off

Run the full test suite and linter, verify each requirement and inspect
`plan_status(path)`. Once all required units pass use
`plan_set_status(path, "complete", implemented_in=<reference>)` if needed.
Leave unfinished plans in progress. Never mark incomplete work complete.

Report changed files, impact on callers, test results, plan path, memory queries,
lessons applied and lessons recorded. Stage, commit, push or create a pull request
only when authorized by the user. In pipeline mode leave changes uncommitted by default.

## Orchestration

- **Orchestration script:** `../chatons/references/workflows/work.orch.js`
- **Dispatch policy:** `../chatons/references/dispatch-policy.md`
- **Entry self-check:** required — refuses unless an approved plan exists via the plan_status MCP tool, else routes to chatons-plan
