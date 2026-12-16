---
name: chatons-brainstorm
description: Explore a feature idea, compare approaches against the codebase and write requirements before
  planning implementation.
compatibility: Requires the Chatons Cartographes MCP server (chatons, version 4.x).
argument-hint: '[feature or problem description]'
allowed-tools: Read Grep Glob mcp__plugin_chatons_chatons__query_node mcp__plugin_chatons_chatons__search
  mcp__plugin_chatons_chatons__get_file_structure mcp__plugin_chatons_chatons__find_dependencies mcp__plugin_chatons_chatons__find_dependents
  mcp__plugin_chatons_chatons__rank_nodes mcp__plugin_chatons_chatons__annotation_status mcp__plugin_chatons_chatons__query_litter_box
  mcp__plugin_chatons_chatons__query_treat_box
metadata:
  short-description: Turn an idea into requirements.
---

> **Hermes Agent** Use the user's input for unexpanded arguments.
> Read `skill_view(name="chatons:chatons", file_path="references/workspace.md")`.

# Chatons Cartographes: Brainstorm

Before the first MCP call, follow [workspace selection](../chatons/references/workspace.md).
Verify the intended worktree and reuse the initial index result for this phase.

Explore **WHAT** to build through dialogue and Chatons Cartographes-powered codebase analysis.
Produces a requirements document that feeds into `chatons-plan`.

<!-- entry-self-check -->
## Entry self-check (run first)

Brainstorm is the pipeline entry point and is otherwise ungated, but slash-command
invocation bypasses the `chatons` conductor, so this still runs at the top of the body (spec §7):

- **Topic present.** Confirm the request names a feature or problem to explore; if it is
  empty, ask the user what to brainstorm before proceeding.
- **Attach the run journal.** Lazily create/attach `.pawprints/runs/<run-id>/` if the
  conductor did not.

Run the steps inline on any host. In Codex and Hermes, skip Workflow scripts and apply
their checks inline. In Claude Code, use the referenced scripts only when
delegating. Keep all MCP calls in the main conversation. For interactive
decisions use `AskUserQuestion` when available or ask the user directly.
All relative links resolve from this skill directory.

## Workflow

### Phase 1: Index & Understand

1. Call `index_codebase(full=false)` to ensure the graph is fresh
2. If `$ARGUMENTS` is provided, use it as the feature description
3. If no arguments, ask the user in plain text: "What problem are you trying to
   solve or what feature are you considering?" This is the documented free-form
   exception in `../chatons/references/ask-user-protocol.md` (no enumerable options
   exist before research). Any follow-up refinement of the description must use
   `AskUserQuestion`.
4. Query memory for the topic using `query_litter_box(limit=20)` and `query_treat_box(limit=20)`,
   then filtered searches for the strongest 1-2 feature terms. Use relevant entries to frame
   constraints, prior failures, and validated patterns.

### Phase 2: Research Context

Build the subgraph context before any optional delegation:

1. **Annotation status** — Call `annotation_status()`. Record total nodes, annotated count, and coverage percentage.

2. **Search for relevant nodes** — Call `search` with 2-4 feature-area keywords extracted from the feature description. Collect matching qualified names, file paths, summaries, tags, and roles.

3. **File structures** — Call `get_file_structure` on the top 3-5 files identified by search results. Capture node listings with kinds, summaries, tags, and roles.

4. **Key symbol details** — Call `query_node` on the 3-5 most important symbols from search results (classes, entry points, core functions). Capture their metadata and neighbors.

5. **Dependency context** — Call `find_dependencies(name=target, max_depth=2)` for each key symbol. Understand what the feature area depends on (upstream constraints).

6. **Dependent context** — Call `find_dependents(name=target, max_depth=2)` for each key symbol. Understand who depends on the feature area (scope implications — changes here ripple outward).

Use [the context format](../chatons/references/subgraph-context-format.md).
Record annotation coverage, memory lessons and gaps, qualified names, source
paths, roles, tags and summaries, then group edges and neighbors by depth.
Start with compact responses and expand only the relevant nodes.

Research fan-out (`brainstorm.orch.js`):

The orchestrator writes the subgraph context as the Context Bundle
([`../chatons/references/bundle-format.md`](../chatons/references/bundle-format.md)) and dispatches the
parallel research swarm via
[`../chatons/references/workflows/brainstorm.orch.js`](../chatons/references/workflows/brainstorm.orch.js):
the consolidated `chaton-libraire` runs under two lenses in parallel, each reading one bundle
section with its injected lens prompt and tiered per
[`../chatons/references/dispatch-policy.md`](../chatons/references/dispatch-policy.md):

- **architecture lens** — architecture, technology stack, module organization.
- **pattern lens** — existing patterns relevant to the feature area.

A lens that throws / returns empty / returns schema-invalid is recorded `failed` in the
per-lens ledger and re-dispatched once, never dropped (spec §6). On the Task fallback the two
lenses run sequentially. The orchestrator then synthesizes the lens returns inline:
- technology stack
- relevant patterns
- key files
- existing conventions

### Phase 3: Adaptive Questioning

Use research findings to ask targeted questions. Each question must be issued via
`AskUserQuestion` with 2-4 options derived from the research (not invented).
Follow `../chatons/references/ask-user-protocol.md` — recommended option first with
the `(Recommended)` suffix, header ≤ 12 chars, single-select unless choices are
truly non-exclusive.

Cover at most these four categories, one prompt at a time so the user's answer
to the previous question can shape the next:

1. **Problem clarity** — header: `"Problem"`. Options enumerate the alternative
   readings of the request that match research findings (e.g., "Fix the auth
   middleware bug", "Replace the auth middleware altogether").
2. **Scope boundaries** — header: `"Scope"`. Options enumerate the related
   areas surfaced by the `chaton-libraire` pattern lens / `find_dependents` (e.g.,
   "Just `src/auth/`", "Auth + session storage", "Auth + session + audit log").
3. **Success criteria** — header: `"Success"`. Options enumerate observable
   outcomes (e.g., "All callers migrate", "New callers use new API; old callers
   stay", "Strict cutover").
4. **Constraints** — header: `"Pattern"` / `"Constraint"`. Options enumerate the
   choice between following an existing pattern or proposing a new one.

Stop questioning when:
- Problem is clear
- Scope is bounded
- Success criteria are defined
- 3-5 prompts have fired (don't over-question)

If a follow-up cannot be enumerated as 2-4 options, fall back to a free-form
plain-text question per `ask-user-protocol.md`.

**Pipeline mode:** If invoked from `chatons-lfg` or another orchestrator, skip the
`AskUserQuestion` calls. Infer requirements from the feature description and
research findings, picking the recommended option silently for each category.

### Phase 4: Write Requirements

Create the requirements document at:
`docs/brainstorms/YYYY-MM-DD-NNN-<topic>-requirements.md`

Create `docs/brainstorms/` if it doesn't exist. Check existing files for today's date to determine sequence number.

Template:
```
# [Feature Title] — Requirements

## Problem Frame
[What problem this solves and for whom]

## Codebase Context
[Key findings from Chatons Cartographes research — relevant patterns, architecture, existing code]

## Requirements
- R1. [Specific, testable requirement]
- R2. [Specific, testable requirement]

## Success Criteria
- [Observable outcome that proves requirements are met]

## Scope Boundaries
- In scope: [explicit inclusions]
- Out of scope: [explicit exclusions]

## Key Decisions
- [Decision]: [Rationale]

## Open Questions
### Resolve Before Planning
- [Blocking question]

### Deferred
- [Non-blocking question]
```

### Phase 5: Handoff

**Pipeline mode:** Return the requirements file path and continue.

**Interactive mode:** Issue a single `AskUserQuestion` (single-select, header
`"Brainstorm"`) with the recommended option first. Follow
`../chatons/references/ask-user-protocol.md`:

```yaml
question: "What would you like to do next with this requirements doc?"
header: "Brainstorm"
multiSelect: false
options:
  - label: "Run chatons-plan (Recommended)"
    description: "Turn the requirements into an actionable implementation plan now."
  - label: "Open in editor"
    description: "Read or refine the requirements locally before planning."
  - label: "Keep refining requirements"
    description: "Stay in brainstorm and ask another round of clarifying questions."
```

## Contract

- Must work without subagents.
- May use preserved framework subagents when the runtime supports it.
- Must not assume a blocking-question tool or a plugin-backed agent registry.
- Must query litter/treat memory and include relevant lessons in Codebase Context.
- Must issue every interactive prompt via `AskUserQuestion` per
  `../chatons/references/ask-user-protocol.md`, except for the single free-form
  feature-description question in Phase 1 step 3.

## Orchestration

- **Orchestration script:** `../chatons/references/workflows/brainstorm.orch.js`
- **Dispatch policy:** `../chatons/references/dispatch-policy.md`
- **Entry self-check:** required — attaches the run journal and confirms there is a topic to explore
