---
name: chatons-plan
description: Turn a feature request or requirements document into a technical implementation plan with
  dependencies, tests and trackable units.
compatibility: Requires the Chatons Cartographes MCP server (chatons, version 4.x).
argument-hint: '[feature description or requirements doc path]'
allowed-tools: Read Grep Glob mcp__plugin_chatons_chatons__query_node mcp__plugin_chatons_chatons__batch_query_nodes
  mcp__plugin_chatons_chatons__search mcp__plugin_chatons_chatons__get_context_summary mcp__plugin_chatons_chatons__get_file_structure
  mcp__plugin_chatons_chatons__find_dependencies mcp__plugin_chatons_chatons__find_dependents mcp__plugin_chatons_chatons__rank_nodes
  mcp__plugin_chatons_chatons__annotation_status mcp__plugin_chatons_chatons__query_litter_box mcp__plugin_chatons_chatons__query_treat_box
  mcp__plugin_chatons_chatons__plan_audit mcp__plugin_chatons_chatons__plan_status
metadata:
  short-description: Plan implementation and verification.
---

> **Hermes Agent** Use the user's input for unexpanded arguments.
> Read `skill_view(name="chatons:chatons", file_path="references/workspace.md")`.

# Chatons Cartographes: Plan

Before the first MCP call, follow [workspace selection](../chatons/references/workspace.md).
Verify the intended worktree and reuse the initial index result for this phase.

Define **HOW** to build through Chatons Cartographes-powered research and structured planning.
Produces an implementation plan that feeds into `chatons-work`.

<!-- entry-self-check -->
## Entry self-check (run first)

Slash-command invocation (`/chatons:chatons-plan …`) bypasses the `chatons` conductor, so this
gate runs at the top of the body regardless (spec §7):

- **Brainstorm output for net-new features.** For a net-new feature, confirm a brainstorm
  requirements doc exists (e.g. under `docs/brainstorms/`); if missing, route to
  [brainstorm](../chatons-brainstorm/SKILL.md) first. Refinements to an existing plan skip this.
- **Attach the run journal.** Lazily create/attach `.pawprints/runs/<run-id>/` if the
  conductor did not, recording the absolute `plan_path` in the journal header.

Run the steps inline on any host. In Codex and Hermes, skip Workflow scripts and apply
their checks inline. In Claude Code, use the referenced scripts only when
delegating. Keep all MCP calls in the main conversation. For interactive
decisions use `AskUserQuestion` when available or ask the user directly.
All relative links resolve from this skill directory.

## Workflow

### Phase 0: Source & Resume

1. Check `docs/plans/` for existing plans matching the topic. When one or more
   matches exist, issue an `AskUserQuestion` (single-select, header `"Resume"`,
   recommended option first) per `../chatons/references/ask-user-protocol.md`:

   ```yaml
   question: "Resume an existing plan, or start fresh?"
   header: "Resume"
   multiSelect: false
   options:
     - label: "Resume <plan-file> (Recommended)"
       description: "Continue with the most recent matching plan."
     - label: "Start a new plan"
       description: "Ignore matches and create a new plan file."
     - label: "Open existing plan in editor"
       description: "Read the matching plan locally before deciding."
   ```

   Pipeline mode skips the prompt. Respect a request to start fresh. Resume only
   a matching unfinished plan, using `plan_status(path)` to preserve its state.
   Never overwrite an existing plan or reset completed units.
2. Check `docs/brainstorms/` for requirements documents — use as origin if found
3. If no origin document, assess whether the request is clear enough for direct planning
4. Classify plan depth: **Lightweight** (2-4 units), **Standard** (3-6), **Deep** (4-8)

### Phase 0b: Memory Preflight

Use the memory protocol in `../chatons/references/memory-workflow.md` before research:

1. Extract 2-4 terms from the feature description, requirements doc, or target area.
2. Call `query_litter_box(limit=20)` and `query_treat_box(limit=20)` with no filters.
3. For the strongest 1-2 feature terms, call filtered `query_litter_box(search=term, limit=10)`
   and `query_treat_box(search=term, limit=10)`.
4. Carry relevant entries into the plan as `### Memory Context`:
   - Litter lessons become risks, non-goals, or explicit approaches to avoid.
   - Treat lessons become patterns to follow, key decisions, or implementation-unit guidance.
5. If memory returns no relevant entries, state that in `Memory Context` so the absence is visible.

### Phase 1: Index & Build Research Context

Call `index_codebase(full=false)` to ensure the graph is fresh.

Build the subgraph context that the orchestrator and any optional research agents will consume:

1. **Annotation status** — Call `annotation_status()`. Record total nodes, annotated count, and coverage percentage.

2. **Search for target nodes** — Call `search` with 2-4 feature-area keywords extracted from the feature description or requirements. Collect the matching qualified names, file paths, summaries, tags, and roles.

3. **Context summary** — Call `get_context_summary(file_paths=[top 3-5 files from search])` for a token-efficient overview of file structures, node listings, and key metadata. This replaces N x `get_file_structure` calls.

4. **Key symbol details** — Call `batch_query_nodes(names=[3-5 most important symbols], include_neighbors=true)` for detailed info on multiple symbols at once. This replaces N x `query_node` calls.

5. **Importance ranking** — Call `rank_nodes(scope=target_files, limit=10)` to identify the most structurally important symbols in the target area. Include importance scores in the context passed to research agents.

6. **Dependency context** — Call `find_dependencies` on the primary target symbols (depth 2-3) to understand what the target area relies on. Call `find_dependents` on the same symbols (depth 2-3) to understand what relies on the target area.

7. **Flow-specific context** — Call `find_dependencies(name=entry_point, edge_kinds=["calls"], max_depth=3)` on entry points at depth 3-4 to pre-compute the call chains the flow-analyzer needs.

8. **Impact-specific context** — Call `find_dependents` on the symbols most likely to be changed, at depth 3-4, to pre-compute the transitive blast radius the impact-analyst needs.

Use [the context format](../chatons/references/subgraph-context-format.md).
Record annotation coverage, memory lessons and gaps, qualified names, source
paths, roles, tags and summaries, then group edges and neighbors by depth.
Start with compact responses and expand only the relevant nodes.

Add importance scores, call chains and the potential impact of each change.

### Phase 1b: Research fan-out (`plan.orch.js`)

The conductor writes the Phase 1 subgraph context as the Context Bundle to
`.pawprints/runs/<run-id>/bundle.md`
([`../chatons/references/bundle-format.md`](../chatons/references/bundle-format.md)) and dispatches
the research fan-out via
[`../chatons/references/workflows/plan.orch.js`](../chatons/references/workflows/plan.orch.js): the
consolidated `chaton-libraire` runs in parallel under four lenses, each reading one bundle
section with its injected lens prompt from `../chatons/references/lenses/`:

- **architecture** — stack, layering, and key abstractions of the target area.
- **pattern** — existing patterns/conventions the new work should follow.
- **flow** — call chains and data flow (the bundle's call-edge section).
- **impact** — blast radius (the bundle's transitive-dependents section).

Tiers come from [`../chatons/references/dispatch-policy.md`](../chatons/references/dispatch-policy.md);
a lens that throws / returns empty / returns schema-invalid is recorded `failed` in the per-item
ledger and re-dispatched once, never dropped (spec §6). On the Task fallback the four lenses run
sequentially with schema validation, and an optional second round resolves lens cross-talk. The
orchestrator then synthesizes the lens returns into:
- Relevant patterns and file paths
- Dependency chains and blast radius
- Technology constraints
- Existing conventions to follow

### Phase 2: Resolve Questions

Build question list from origin document + research gaps.

For each question, decide:
- **Resolve now** — answer is knowable from Chatons Cartographes research or user input
- **Defer to implementation** — depends on runtime behavior or code changes

When the answer materially affects architecture, scope, or risk AND research can
enumerate 2-4 alternatives, ask the user via `AskUserQuestion` per
`../chatons/references/ask-user-protocol.md`. Each question's options come from the
subgraph context (e.g., the existing patterns surfaced by the `chaton-libraire`
pattern lens, the blast radius surfaced by `find_dependents`).

Issue one prompt at a time so each answer can shape the next. Skip the prompt
when the answer is non-material or when no enumerable options exist — defer
those to the plan body's Open Questions section.

**Pipeline mode:** Skip the `AskUserQuestion` calls. Resolve material questions
automatically from research findings (pick the recommended option silently),
and record the implicit choices in the plan's Open Questions section so they
can be audited later.

### Phase 3: Structure the Plan

Break work into implementation units. Each unit:
- **Goal** — what it accomplishes
- **Requirements** — which R1, R2, etc. it advances
- **Dependencies** — what must exist first
- **Files** — exact paths to create/modify/test
- **Approach** — key design decisions
- **Patterns to follow** — from the `chaton-libraire` pattern-lens findings
- **Test scenarios** — specific input -> expected outcome for each category:
  - Happy path (always)
  - Edge cases (when meaningful boundaries exist)
  - Error paths (when failure modes exist)
  - Integration (when crossing layers)
- **Verification** — how to know the unit is complete

### Phase 4: Write Plan

Write to `docs/plans/YYYY-MM-DD-NNN-<type>-<name>-plan.md`.

For new plans call `plan_create(path, title, type, units)` **before** editing
the file. Give every unit a unique integer `id` and `title`. Check the returned
path and stop on error. For an existing plan, read it first and preserve its
frontmatter, `units` and per-unit `**State:**` lines.

Fill in overview, requirements, boundaries, research, technical decisions, open
questions and memory context. Under each generated unit heading add the goal,
tasks, files and verification steps. Include impact, risks and references.
Call `plan_audit(path)`. Resolve any errors before handing off.

### Phase 5: Confidence Check

Automatically evaluate whether the plan needs strengthening:
- Score each section for confidence gaps
- Select top 2-3 weak sections
- Dispatch targeted research agents to fill gaps when delegation is available; otherwise deepen the analysis inline
- Update the plan with stronger rationale

**Gate:** Skip for Lightweight plans unless high-risk. Always run for Standard/Deep.

### Phase 6: Handoff

After any refinements, call `plan_audit(path)` again and verify success.
Return the plan path and summarize the units and open risks.

- **Pipeline mode** returns the path to `chatons-lfg` for automatic approval.
- **Interactive mode** offers approval for implementation, revision, or leaving
  the plan pending. With affirmative approval call `plan_set_status(path, "ready")`
  for a pending plan, verify `plan_status(path)` reports `ready`, then offer
  `/chatons:chatons-work <plan>` or `$chatons:chatons-work <plan>`. An `in_progress`
  plan resumes without resetting approval. On any failed mutation, stop and
  report the reason.

## Contract

- Must work without subagents.
- May use preserved framework subagents when the runtime supports it.
- Must not depend on a blocking-question tool or a plugin-backed agent registry.
- Must query litter/treat memory and include a Memory Context section in every non-trivial plan.
- Keep `**State:**` lines and the frontmatter `units` list in sync through
  the MCP tools. Validate with `plan_audit(path)` before handoff.
- Must issue every interactive prompt (resume offer, material decisions in
  Phase 2, handoff menu) via `AskUserQuestion` per
  `../chatons/references/ask-user-protocol.md`. Pipeline mode skips prompts.

## Orchestration

- **Orchestration script:** `../chatons/references/workflows/plan.orch.js`
- **Dispatch policy:** `../chatons/references/dispatch-policy.md`
- **Entry self-check:** required — for a net-new feature, confirms brainstorm output exists first
