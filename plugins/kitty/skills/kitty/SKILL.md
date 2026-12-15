---
name: kitty
description: |
  Use Cartographing Kittens MCP tools for structural codebase intelligence — dependency mapping, impact analysis, code exploration, refactoring planning, and semantic search via LLM-annotated summaries. Trigger this skill whenever the user asks about codebase structure, what depends on something, what a module contains, how files relate, impact of a change, dependency graphs, or anything that benefits from understanding code relationships rather than just text search. Also use when the user asks to explore, navigate, understand, or analyze a codebase — even informally like "what's in this project?" or "how is this organized?". Cartographing Kittens parses code with tree-sitter, stores relationships in a SQLite graph, and supports agent-driven annotation. Prefer Cartographing Kittens over grep/glob for structural and relational questions. Requires the Cartographing Kittens MCP server (`uvx cartographing-kittens`).
metadata:
  short-description: Router skill — graph-powered codebase intelligence over grep/glob for structural
    questions.
requires:
  mcp_servers:
  - kitty
---

# Cartographing Kittens — Codebase Intelligence

Cartographing Kittens gives you a graph-based mental model of the codebase. It knows about
functions, classes, modules, imports, calls, and inheritance — not just text matches.

## Using Kitty in Codex

Resolve names like `kitty:explore` to the sibling skill `../kitty-explore/SKILL.md`
(`$kitty:kitty-explore`). Use the installed `kitty` MCP tools by operation name.
Run the steps inline, preserving entry checks, memory, and plan updates. Claude Code
handles the Workflow and Task dispatch described below. For interactive decisions,
use Codex's question tool when available or ask the user directly.

## When Cartographing Kittens beats grep/glob

| You need... | Use |
|---|---|
| What imports/calls/inherits X? | Cartographing Kittens (`find_dependents`, `query_node`) |
| What does X depend on? | Cartographing Kittens (`find_dependencies`) |
| What's in this file and how does it connect? | Cartographing Kittens (`get_file_structure`) |
| Token-efficient overview of multiple files | Cartographing Kittens (`get_context_summary`) |
| Look up multiple symbols at once | Cartographing Kittens (`batch_query_nodes`) |
| What breaks if I change Y? | Cartographing Kittens (`find_dependents`) |
| What's most important in this area? | Cartographing Kittens (`rank_nodes`) |
| Structural diff after changes | Cartographing Kittens (`graph_diff`) |
| Structural health checks | Cartographing Kittens (`validate_graph`) |
| Stale annotations after code changes | Cartographing Kittens (`find_stale_annotations`) |
| Durable workflow lessons | Cartographing Kittens (`query_litter_box`, `query_treat_box`) |
| Code by concept/domain ("authentication", "payment") | Cartographing Kittens (`search`) — after annotation |
| A specific string/pattern/TODO | grep/glob |

## Decision heuristic

When you get a request, follow this mental model and delegate to the appropriate sub-skill:

1. **Structural/relational question?** (definitions, imports, call chains, file contents, class hierarchy)
   → Use **`kitty:explore`** — uses `get_context_summary`, `batch_query_nodes`, `rank_nodes` for efficient multi-file/multi-symbol exploration.

2. **Planning a change?** (blast radius, what breaks, dependency analysis)
   → Use **`kitty:impact`** — uses `find_dependents`, `find_dependencies`, `rank_nodes`, `validate_graph` for comprehensive impact context.

3. **Verifying structural health?** (cycles, orphans, missing edges)
   → Use `validate_graph(scope=...)` directly, or **`kitty:impact`** for full analysis.

4. **What's most important here?** (key symbols, high-connectivity nodes)
   → Use `rank_nodes(scope=..., kind=..., limit=N)` directly, or through **`kitty:explore`**.

5. **What changed structurally?** (after code modifications)
   → Use `graph_diff(file_paths=[...])` after `index_codebase()` to see structural diffs.

6. **Planning, working, or reviewing?**
   → Query memory first: `query_litter_box` for lessons to avoid and `query_treat_box`
   for validated patterns to follow. Record new durable lessons with
   `add_litter_box_entry` or `add_treat_box_entry` after validated failures or successes.

7. **Semantic/domain question?** ("find all auth code", "what handles payments?")
   → Check `annotation_status`. If many nodes are pending, use **`kitty:annotate`**
   first, then `search`. Use `find_stale_annotations` to detect outdated annotations.

8. **Plain text search?** (string literal, error message, TODO)
   → Fall back to grep/glob. Cartographing Kittens isn't a text search engine.

## Tool skills

| Sub-skill | Purpose |
|---|---|
| `kitty:explore` | Structural exploration — browse definitions, imports, relationships, importance |
| `kitty:impact` | Impact analysis — blast radius, dependency chains, importance, structural health |
| `kitty:annotate` | Enrich graph with summaries and tags for semantic search |

## Direct tools (for ad-hoc use outside sub-skills)

| Tool | Purpose |
|---|---|
| `graph_diff` | Structural diff after indexing — see what changed |
| `validate_graph` | Structural health checks — cycles, orphans, missing edges |
| `batch_query_nodes` | Multi-node query — look up several symbols at once |
| `get_context_summary` | Token-efficient context — overview of files and symbols |
| `find_stale_annotations` | Detect annotations invalidated by code changes |
| `rank_nodes` | Importance scoring — find the most connected/critical symbols |
| `query_litter_box` | Retrieve failures, regressions, unsupported paths, and anti-patterns to avoid |
| `query_treat_box` | Retrieve best practices, validated patterns, conventions, and optimizations to follow |
| `add_litter_box_entry` | Persist a reusable negative lesson discovered during work or review |
| `add_treat_box_entry` | Persist a reusable positive lesson validated during planning, work, or review |

## Workflow skills

Full engineering pipeline powered by Cartographing Kittens agent swarms:

| Skill | Purpose |
|---|---|
| `kitty:brainstorm` | Requirements gathering with Cartographing Kittens-powered research swarms |
| `kitty:plan` | Technical planning with parallel research agents for deep codebase understanding |
| `kitty:work` | Execute plans with Cartographing Kittens-first worker swarms |
| `kitty:review` | Multi-agent code review with structural impact analysis |
| `kitty:lfg` | Full autonomous pipeline: plan → work → review (no interaction needed) |

Pipeline: `kitty:brainstorm` → `kitty:plan` → `kitty:work` → `kitty:review`

Or use `kitty:lfg` to run plan → work → review autonomously.

## Conductor: run boundaries, bundles & dispatch

For the workflow pipeline, `kitty` is the **conductor**, not a passive router: it detects
intent, routes to the phase skill, enforces the pipeline gates, owns the run journal,
applies the AskUserQuestion gating contract, and builds the Context Bundle before
dispatching one fan-out. The **main-loop orchestrator is the sole MCP client** — agents are
MCP-free and never re-read the codebase.

**Run boundaries (spec §3).** Every MCP-gated step returns to the main loop: graph fetch,
bundle write, re-index / `graph_diff` / `validate_graph`, `submit_annotations`, plan-state
mutation, and memory writes are all run boundaries. Each dispatched fan-out is exactly one
MCP-free batch; the conductor reconciles results, performs the MCP-gated post-steps, then
advances. Never call MCP from inside a dispatched script or agent.

**Context Bundle handoff.** The conductor fetches graph context (graph-first, no raw
reads), writes ONE curated bundle to `.pawprints/runs/<run-id>/bundle.md`, computes a
per-item `(model, effort)` tier per
[`references/dispatch-policy.md`](references/dispatch-policy.md), and passes a SMALL args
object (bundle path + ids + resolved tiers) to the script. The bundle layout, the agent
read-prologue, and the `ok`/`bundle_unreadable`/`needs_more_context` status envelope are
defined in [`references/bundle-format.md`](references/bundle-format.md).

**Run identity (spec §10.3).** `<run-id> = <plan-slug>-<UTC-yyyymmddThhmmssZ>-<6char>`
(sortable, collision-free, plan-derived); plan-less phases (`explore`, `impact`) use a
`phase-` prefix. Each run dir holds `bundle.md`, `args.json`, and the run journal; the
journal header and `args.json` both record the absolute `plan_path` (the run→plan binding).
`.pawprints/runs/` is git-ignored and disposable — **git-tracked plan-state is the only
durable resume authority**. On cross-session resume, rebuild from plan-state and
re-dispatch any unit not `complete`-with-commit; recorded workflow run IDs are dead.

**Dispatch path (spec §5.3).** `args.dispatch` defaults to `auto`: the conductor runs one
cheap Workflow probe before dispatching work items; a tool-unavailable / version-gate /
flag-off / org-disabled error commits the run to the Task fallback, other errors surface.
Override with `args.dispatch ∈ {workflow, task, auto}`. The path is fixed once per run and
recorded in the journal. Model tiering is real on the Workflow path and advisory-only on
the Task fallback (#43869) — there, effort travels as a prompt hint.

**Redundant gates (spec §7).** Skills fire by description match and slash-command
invocation bypasses `kitty` entirely, so each pipeline phase skill **self-checks its entry
preconditions at the top of its body**, independent of whether the conductor ran. Gate
enforcement is redundant, not conductor-exclusive.

## Agent Spawn Map

Each workflow skill spawns a fixed roster of framework subagents declared in
`plugins/kitty/agents/manifest.json`. The roster is exactly seven agents — one
consolidated researcher (`librarian-kitten`, run under a per-dispatch lens), the
five reviewers (`expert-kitten-correctness`, `expert-kitten-testing`,
`expert-kitten-impact`, `expert-kitten-structure`, `expert-kitten-context`), and
the batch annotator (`cartographing-kitten`). Every agent must appear in at
least one column below — `scripts/validate_skills.py` enforces it.

| Skill | Always-on | Conditional |
|---|---|---|
| `kitty:plan` | `librarian-kitten` — lenses: architecture + pattern + flow + impact | — |
| `kitty:work` | (none — inline orchestrator) | `librarian-kitten` (per unit, when graph context is dense) — lenses: architecture, pattern |
| `kitty:review` | `expert-kitten-correctness`, `expert-kitten-testing` | `expert-kitten-impact` (≥3 files changed), `expert-kitten-structure` (new files / module boundary changes), `expert-kitten-context` (Context Bundle ≥10k tokens) |
| `kitty:annotate` | `cartographing-kitten` | — |
| `kitty:brainstorm` | `librarian-kitten` — lenses: architecture + pattern | — |
| `kitty:impact` | (none — inline orchestrator) | `librarian-kitten` — lens: impact |
| `kitty:lfg` | (delegates to `kitty:plan` → `kitty:work` → `kitty:review`) | — |
| `kitty:explore` | (none — inline orchestrator only) | — |

`librarian-kitten` is a single agent applied under one lens per dispatch
(`architecture`, `pattern`, `flow`, or `impact`); the orchestrator names the
lens and injects the matching guidance from `references/lenses/`.

Output contract: every agent returns the unified shape documented in
[`references/agent-output-contract.md`](references/agent-output-contract.md).

## Quick start

1. **First use or stale index** → call `index_codebase(full=false)` for incremental, `full=true` for full reindex
2. **Explore structure** → use `kitty:explore`
3. **Assess change impact** → use `kitty:impact`
4. **Enable semantic search** → use `kitty:annotate`
5. **Build a feature** → use `kitty:lfg "feature description"` for full autonomous pipeline

## Key conventions

- **Qualified names** use `::` separator: `module.path::ClassName::method_name`
- **Edge kinds** for filtering: `imports`, `calls`, `inherits`, `contains`, `depends_on`
- **Node kinds**: `module`, `class`, `function`, `method`, `variable`
- By default the graph lives in `.pawprints/graph.db` inside the project root
- Set `KITTY_STORAGE_ROOT` to keep per-project graph data under a centralized storage root instead
- Indexing is incremental by default — only changed files are re-parsed
- **Asking the user:** every interactive prompt — handoff menus, clarifying
  questions, triage decisions — must use Claude Code's `AskUserQuestion` tool
  with 2-4 enumerable options whenever 2-4 enumerable options exist. Pipeline
  modes (`kitty:lfg`, `mode:autofix`, `mode:report-only`, autonomous loops)
  skip prompts and pick the recommended option silently. See
  [`references/ask-user-protocol.md`](references/ask-user-protocol.md) for the
  full contract and worked examples.

## MCP Prompts

The server also exposes guided workflow prompts that MCP clients can invoke directly:

| Prompt | Purpose |
|---|---|
| `explore_codebase(focus?)` | Step-by-step codebase exploration guidance |
| `plan_refactor(target)` | Guided refactoring with blast radius analysis |
| `annotate_batch(batch_size?)` | Batch annotation workflow guidance |

## Tips

- Run `index_codebase` at conversation start if you're unsure about freshness
- Query litter/treat memory before planning, work, and review; record durable lessons after validation
- Combine sub-skills: explore first, then assess impact before changing code
- For large codebases (50+ pending nodes), `kitty:annotate` supports parallel subagents
- See `references/tool-reference/` for generated per-family tool parameter details
- See `references/memory-workflow.md` for the required memory preflight/postflight protocol
