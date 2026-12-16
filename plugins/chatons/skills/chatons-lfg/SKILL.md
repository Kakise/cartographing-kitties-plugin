---
name: chatons-lfg
description: Run planning, implementation, tests and review as one autonomous workflow when the user explicitly
  requests the full pipeline.
compatibility: Requires the Chatons Cartographes MCP server (chatons, version 4.x).
argument-hint: '[feature description]'
disable-model-invocation: true
allowed-tools: Read Grep Glob mcp__plugin_chatons_chatons__query_litter_box mcp__plugin_chatons_chatons__query_treat_box
  mcp__plugin_chatons_chatons__plan_status mcp__plugin_chatons_chatons__plan_audit
metadata:
  short-description: Run the full engineering workflow.
---

> **Hermes Agent** Run only on explicit user request.
> Use the user's input for unexpanded arguments.
> Read `skill_view(name="chatons:chatons", file_path="references/workspace.md")`.

# Run Chatons Cartographes autonomously

Before the first MCP call, follow [workspace selection](../chatons/references/workspace.md).
Verify the intended worktree and reuse the initial index result for this phase.

Treat $ARGUMENTS as the task. An explicit request authorizes the three
workflow phases and their safe fixes. Preserve the user's scope and host
permissions. Do not prompt for routine choices. Record blocked items and
their reasons instead of assuming missing permission.

Use the linked sibling instructions inline, including explicit-only skills.
In Codex and Hermes skip Claude Code dispatch scripts. Never require background agents.
On hosts without argument substitution use the user's request as input.

## Run and memory

- Use one run ID `<plan-slug>-<UTC-yyyymmddThhmmssZ>-<6char>`. Take an
  advisory lock at `.pawprints/runs/<plan-slug>.lock`, refuse a live lock,
  and release your own lock on success or failure. Append phase results
  sequentially to a shared journal under `.pawprints/runs/<run-id>/`.
- Follow the [memory protocol](../chatons/references/memory-workflow.md) in
  every phase. Call `query_litter_box` and `query_treat_box` before planning,
  work and each review. Include Memory Context in the plan. Record verified
  lessons through `add_litter_box_entry` and `add_treat_box_entry` as appropriate.
- The main conversation owns MCP calls. For optional delegation, prepare
  [the context bundle](../chatons/references/bundle-format.md) per phase.

## Pipeline

1. [Plan](../chatons-plan/SKILL.md) the request. Save the returned path. Require
   successful `plan_audit(path)` and inspect `plan_status(path)`. For a new
   pending plan, call `plan_set_status(path, "ready")` to approve it. Verify
   `ready`, or `in_progress` for a resumed plan. Stop on failure.
2. [Work](../chatons-work/SKILL.md) through the approved plan. Record progress
   using the plan tools and verify each unit before advancing.
3. [Review](../chatons-review/SKILL.md) with `mode:report-only plan:<path>`
   and run the project's full test suite. These may run in parallel. Wait for
   both and include any test failures in triage.
4. [Review](../chatons-review/SKILL.md) with `mode:autofix plan:<path>`.
   Apply safe fixes only. Re-run affected tests and the full suite after edits.
   Verify plan status, report unresolved issues and summarize memory queries,
   lessons applied and lessons recorded.
5. Commit, push or create a pull request only if explicitly authorized. Output
   `<promise>DONE</promise>` only when the requested workflow is complete.
