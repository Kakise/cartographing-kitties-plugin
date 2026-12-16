---
name: chatons-plans
description: List implementation plans, check progress or audit plan state under docs/plans/. Use for
  status questions about existing work.
compatibility: Requires the Chatons Cartographes MCP server (chatons, version 4.x).
argument-hint: '[path | audit]'
allowed-tools: Glob Read mcp__plugin_chatons_chatons__plan_status mcp__plugin_chatons_chatons__plan_audit
metadata:
  short-description: Check progress across plans.
---

> **Hermes Agent** Use the user's input for unexpanded arguments.
> Read `skill_view(name="chatons:chatons", file_path="references/workspace.md")`.

# Check plan progress

This is a read-only check. If the [workspace](../chatons/references/workspace.md)
is unbound, suggest `chatons-index` and stop without indexing or creating files.

Treat $ARGUMENTS as an optional project-relative Markdown path under
`docs/plans/` or the literal mode `audit`. Never forward input to a shell.

- For `audit`, call `plan_audit()` and present errors with their paths.
- For one plan, call `plan_status(path)`. Otherwise list `docs/plans/*.md`
  and call it for each file. If none exist, report that directly.
- Show a table of plan path, title, status and completed/total units.
  Include skipped units separately. Read plan frontmatter as needed for
  title and implementation, supersession or abandonment details.
- A failed read is an unavailable plan. Report it and continue with the
  remaining plans. Never change plan state during this check.
