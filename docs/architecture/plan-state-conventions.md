# Plan-State Conventions

Plans under `docs/plans/` track their state in two layers:

- **Plan-level `status`** in YAML frontmatter — a single rollup field.
- **Per-unit `**State:**`** lines under each `### Unit N` (or `## UN`) header in the body —
  the authoritative source of truth.

The `units:` list in frontmatter is a denormalised cache the parser keeps in sync. The audit
hook (`uv run python scripts/plan_status.py audit`) fails pre-commit if the cache disagrees
with the body or if required-companion fields are missing.

## Status Taxonomy

Plan-level `status:` (frontmatter):

| Status | Meaning | Required companions |
|---|---|---|
| `draft` | Written but not yet approved for work | — |
| `active` | Waiting for approval in V3 | — |
| `ready` | Approved for implementation | A pending unit and no work started |
| `in_progress` | At least one unit `in_progress` or `complete`, but not all `complete` | — |
| `complete` | Every unit `complete` (or `skipped`) | `implemented_in:` (commit hash, tag, or PR ref) |
| `superseded` | Replaced by another plan | `superseded_by:` (path to replacement plan) |
| `abandoned` | Explicitly dropped | `abandoned_reason:` (one-line text) |

Per-unit `state:`: one of `pending`, `in_progress`, `complete`, `skipped`. `skipped` requires a
`skipped_reason`.

## Unit Lifecycle

```
pending → in_progress    (set immediately before starting the unit)
in_progress → complete   (set after verification passes)
in_progress → pending    (set if the unit has to be aborted and retried)
* → skipped              (manual override with reason)
```

The plan-level `status` is auto-recomputed from the unit states by `set_unit_state`. The
approval step sets `ready` through `plan_set_status`. A resumed workflow can
start from `in_progress`. Completing the last unit records its implementation
reference on the plan. Use `worktree/<branch>` for verified uncommitted changes.
The CLI and MCP tools share the same transitions. MCP paths must resolve
inside the current project's `docs/plans/` directory.

## Frontmatter shape

```yaml
---
title: ...
type: feat|fix|refactor
status: active|ready|in_progress|complete|superseded|abandoned|draft
date: YYYY-MM-DD
origin: docs/brainstorms/...        # optional
parent: docs/plans/...              # optional
implemented_in: <commit-hash-or-pr> # required iff status == complete
superseded_by: docs/plans/...       # required iff status == superseded
abandoned_reason: "..."             # required iff status == abandoned
verifies:                           # optional — files/symbols whose existence proves implementation
  - src/cartograph/server/tools/lsp.py
units:
  - id: 1
    title: <unit title>
    state: pending
---
```

## Body shape

Each unit gets a `**State:**` line immediately under its header. Two header styles are
supported:

```markdown
### Unit 1 — Filesystem watcher

**State:** complete — implemented in abc1234

- [x] Goal: ...
```

```markdown
## U1 — Source-of-truth, generators, and validator

**State:** in_progress

- [ ] Goal: ...
```

Headers inside fenced code blocks are masked by the parser, so schema illustrations cannot
contaminate parsed unit data.

## CLI

`scripts/plan_status.py` (also available via the `/chatons-plans` slash command):

```bash
# Dashboard report (default subcommand).
uv run python scripts/plan_status.py report
uv run python scripts/plan_status.py report --format json

# Validate every plan; exits non-zero on errors. Used by pre-commit.
uv run python scripts/plan_status.py audit

# Mutate one unit.
uv run python scripts/plan_status.py set-unit <plan> <unit-id> <state> [--commit HASH] [--reason TEXT]

# Mutate plan-level status.
uv run python scripts/plan_status.py set-status <plan> <status> \
    [--implemented-in HASH | --superseded-by PATH | --abandoned-reason TEXT]
```

Mutation commands write the file in place; the parser keeps the frontmatter cache and the
body `**State:**` lines in sync.

## Workflow integration

The main conversation owns plan-state changes through the MCP tools. Create
each plan with `plan_create`, add the body, audit it, then use `plan_set_status`
for approval. The work skill calls `plan_set_unit_state` before and after each
verified unit. Framework agents consume only the relevant plan context.

## Related

- `src/cartograph/planning/state.py` and `lifecycle.py` — parser, serializer and transitions.
- `scripts/plan_status.py` — repository entry point for the packaged CLI.
- `tests/test_plan_state.py`, `tests/test_plan_status_cli.py` — schema and CLI tests.
- `docs/plans/2026-04-29-001-feat-plan-status-tracking-plan.md` — meta-plan that introduced
  the convention.
- `docs/plans/2026-04-29-002-feat-plugin-evolution-remaining-work-plan.md` — consolidated
  remaining-work tracker.
