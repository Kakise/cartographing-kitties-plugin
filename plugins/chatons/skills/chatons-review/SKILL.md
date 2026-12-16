---
name: chatons-review
description: Review uncommitted changes, a branch or a pull request for bugs, missing tests and effects
  on callers. Apply safe fixes only on request.
compatibility: Requires the Chatons Cartographes MCP server (chatons, version 4.x).
argument-hint: '[branch|PR number] [mode:autofix|mode:report-only] [plan:path]'
allowed-tools: Read Grep Glob mcp__plugin_chatons_chatons__query_node mcp__plugin_chatons_chatons__batch_query_nodes
  mcp__plugin_chatons_chatons__get_file_structure mcp__plugin_chatons_chatons__find_dependents mcp__plugin_chatons_chatons__find_dependencies
  mcp__plugin_chatons_chatons__rank_nodes mcp__plugin_chatons_chatons__validate_graph mcp__plugin_chatons_chatons__search
  mcp__plugin_chatons_chatons__annotation_status mcp__plugin_chatons_chatons__query_litter_box mcp__plugin_chatons_chatons__query_treat_box
metadata:
  short-description: Review a diff and trace affected code.
---

> **Hermes Agent** Use the user's input for unexpanded arguments.
> Read `skill_view(name="chatons:chatons", file_path="references/workspace.md")`.

# Chatons Cartographes: Review

Before the first MCP call, follow [workspace selection](../chatons/references/workspace.md).
Verify the intended worktree and reuse the initial index result for this phase.

Perform each pass inline on any host. In Codex and Hermes skip Workflow scripts and apply
their checks inline. In Claude Code use the referenced scripts only when delegating.
For interactive decisions use `AskUserQuestion` when available or ask the user directly.

<!-- entry-self-check -->
## Entry self-check (run first)

Slash-command invocation (`/chatons:chatons-review …`) bypasses the `chatons` conductor, so this
gate runs at the top of the body regardless (spec §7):

- **Reviewable change required.** Assert a since-baseline diff or uncommitted changes exist
  (e.g. `git diff`, `git status`). If there is nothing to review, explain that and stop.
- **Attach the run journal.** Lazily create/attach `.pawprints/runs/<run-id>/` if the
  conductor did not.

## Mode Detection

| Mode | Token | Behavior |
|------|-------|----------|
| **Interactive** | (default) | Review, present findings, ask about fixes |
| **Autofix** | `mode:autofix` | Apply safe fixes automatically, no user interaction |
| **Report-only** | `mode:report-only` | Report findings without editing the reviewed files |

## Argument Parsing

Optional tokens in `$ARGUMENTS`:
- `mode:autofix` or `mode:report-only` — select mode
- `base:<sha-or-ref>` — use as diff base
- `plan:<path>` — load plan for requirements verification

## Severity Scale

| Level | Meaning | Action |
|-------|---------|--------|
| **P0** | Critical breakage, vulnerability, data loss | Must fix |
| **P1** | High-impact defect in normal usage | Should fix |
| **P2** | Edge case, perf regression, maintainability | Fix if easy |
| **P3** | Minor improvement | Discretion |

## Workflow

### Stage 1: Determine Scope

Check `git status --short` for staged, unstaged and untracked files.
Resolve an explicit base as a Git revision and verify it before diffing. Otherwise
use the merge base with the target branch. For local work compare with HEAD.
Review the diff, relevant new files and cached changes. Never interpolate raw
arguments into shell commands. If no base exists, inspect the new files directly.

### Stage 2: Intent Discovery

Understand what changes accomplish from:
- Branch name + commit messages
- PR title/body (if PR number provided)
- Plan document (if `plan:` provided)

Write 2-3 line intent summary. Pass to every reviewer.

### Stage 2b: Memory Preflight

Use the memory protocol in `../chatons/references/memory-workflow.md` before reviewer passes:

1. Extract 2-4 terms from the intent summary, changed files, target symbols, and plan.
2. Call `query_litter_box(limit=20)` and `query_treat_box(limit=20)` with no filters.
3. For the strongest 1-2 terms, call filtered `query_litter_box(search=term, limit=10)`
   and `query_treat_box(search=term, limit=10)`.
4. Include relevant entries in a `### Memory Context` section. Reviewers must use:
   - Litter entries as known failure modes and anti-patterns to check first.
   - Treat entries as validated conventions and best-practice baselines.

### Stage 3: Build Subgraph Context

Refresh the graph with `index_codebase(full=false)` before collecting context. Subagents cannot call MCP tools,
so the orchestrator gathers all graph data here and passes it as structured text.

#### 3a. Check Annotation Coverage

Call `annotation_status()`. Record coverage counts (annotated vs total nodes).
If more than 50% of nodes are unannotated, emit a warning:
> "WARNING: >50% of codebase nodes are unannotated. Review quality may be reduced — summaries, roles, and tags will be missing for many symbols. Consider running `chatons-annotate` first."

#### 3b. File Structure for Modified Files

For each file in the diff file list, call `get_file_structure(path)`.

Collect all nodes from each file. Each node has: qualified_name, kind, line, summary, role, tags, annotation_status.

Cross-reference with the diff hunks to identify which specific symbols were modified
(a symbol is "modified" if any diff hunk overlaps its line range).

#### 3c. Query Neighbors for Modified Symbols

For each modified symbol identified in 3b, call `query_node(qualified_name)`.

Collect the neighbor lists (callers, callees, inherited classes, containers, dependents, dependencies). Each neighbor includes: qualified_name, kind, edge_kind, summary, role, tags.

#### 3d. Blast Radius for Public Symbols

For each modified symbol that is public (not prefixed with `_`), call
`find_dependents(qualified_name, max_depth=3)`.

Record transitive dependents at each depth level, including their summary, role, and tags.

#### 3e. Upstream Dependencies

For all modified symbols, call `find_dependencies(qualified_name)`.

Record what each symbol depends on, including summary, role, and tags.

#### 3f. Identify Edges Between Changed Nodes

From the neighbor data collected in 3c, identify all edges where BOTH source and target
are in the set of modified symbols. These are intra-change edges that reviewers need
to verify for contract consistency.

#### 3g. Format Subgraph Context Block

Use [the context format](../chatons/references/subgraph-context-format.md).
Highlight changed symbols with their locations, intra-change edges,
transitive dependents and upstream dependencies. Include memory context,
coverage and any gaps in the available evidence.

### Stage 3h: Structural Pre-checks (new tools)

#### 3h-i. Validate Graph Structure

Call `validate_graph(scope=changed_files)` to detect structural issues in the changed area:
- Dangling edges
- Orphaned nodes
- Stale annotations

Include any issues found in the subgraph context block under a `### Structural Health` section.

#### 3h-ii. Rank Nodes by Importance

Call `rank_nodes(scope=changed_files)` to score each changed symbol by structural importance.
Include importance scores in the subgraph context — reviewers focus P0 attention on
high-importance nodes (a bug in a highly-connected symbol has wider blast radius).

Add an `Importance` column to the `### Changed Nodes` table in the subgraph context.

#### 3h-iii. Semantic Discovery

Call `search(query=feature_keywords)` using 2-3 keywords extracted from the intent summary.
Identify semantically related code that might be affected but is NOT in the dependency graph.
Include any discovered nodes in a `### Semantically Related (not in dependency graph)` section.

### Stage 4. Review the changes

1. Run each relevant review dimension inline, or delegate in Claude Code.
2. For delegation, write the curated Stage 3 subgraph context as the Context Bundle to
   `.pawprints/runs/<run-id>/bundle.md` per
   [`../chatons/references/bundle-format.md`](../chatons/references/bundle-format.md), then
   dispatch the review fan-out via the orchestration script
   [`../chatons/references/workflows/review.orch.js`](../chatons/references/workflows/review.orch.js).
   The conductor computes each dimension's `(model, effort)` tier from
   [`../chatons/references/dispatch-policy.md`](../chatons/references/dispatch-policy.md) and
   passes the resolved tiers in `args`; the MCP-free reviewer agents read one bundle
   section each and never call MCP.

Review every active dimension and verify high-severity findings.

**Always-on (every review):**
- **`chaton-expert-correctness`** — logic errors, edge cases, state bugs
- **`chaton-expert-testing`** — test-coverage gaps via dependency analysis

**Conditional:**
- **`chaton-expert-impact`** — diff touches 3+ files or modifies public symbols
- **`chaton-expert-structure`** — new files created or module boundaries change
- **`chaton-expert-context`** — Context Bundle exceeds ~10k tokens (audits over-fetching)

**Two-gate review + adversarial verify.** Every finding is judged on both the
spec-compliance gate (does the change do what it claims?) and the code-quality gate. Each
P0/P1 finding is then adversarially re-verified at the hard tier (`opus`, `xhigh`) before
it is kept. Discard disproved findings. Record verifier errors as incomplete coverage. A reviewer that throws / returns
empty / returns a schema-invalid result is recorded `failed` in the per-item ledger and
re-dispatched once, never silently dropped (spec §6).

Validate each result against the schema regardless of dispatch method.

### Stage 5: Merge & Deduplicate

Collect findings from delegated reviewers or from inline review passes. Merge:
- Deduplicate by file + line (keep highest severity)
- If reviewers conflict, prefer the more conservative finding
- Sort by severity (P0 first), then by file

### Stage 6: Present or Apply

**Interactive mode:**
- Present findings grouped by severity.
- For each P0 finding, issue a per-finding `AskUserQuestion` (single-select,
  header `"P0 finding"`, recommended option first) per
  `../chatons/references/ask-user-protocol.md`:

  ```yaml
  question: "[P0] <file:line> — <issue>. How should we handle it?"
  header: "P0 finding"
  multiSelect: false
  options:
    - label: "Fix now (Recommended)"
      description: "Apply the suggested fix and re-run tests."
    - label: "Defer (keep in report)"
      description: "Leave the finding in the review artifact; do not edit code."
    - label: "Dismiss"
      description: "Mark as not-a-bug; suppress in future reports."
  ```

- For P1/P2 findings, batch them into a single `multiSelect: true`
  `AskUserQuestion` with header `"Triage"`. Each option carries the severity
  prefix and a one-sentence summary. If there are more than four findings to
  triage, batch four at a time and loop.
- Apply fixes the user approves. P3 findings stay in the report unless the user
  explicitly opts in.

**Autofix mode (no user interaction):**
- Do NOT call `AskUserQuestion`.
- Apply all `safe_auto` fixes automatically.
- Write remaining findings to a review artifact.
- Re-run tests after fixes.
- If tests fail, revert the last fix if possible and continue conservatively.

**Report-only mode:**
- Do NOT call `AskUserQuestion`.
- Present findings summary.
- Do not edit reviewed files. Keep only the run journal and validated workflow memory.
- Return structured report.

### Stage 7: Requirements Verification (if plan provided)

If a plan was loaded:
- Check each requirement (R1, R2...) against the diff
- Flag requirements with no corresponding changes
- Note any changes not traced to a requirement

### Stage 8: Memory Postflight

Record durable lessons from the review:
- Call `add_litter_box_entry` when the review finds a real regression, repeated failure mode,
  unsupported path, or anti-pattern that future reviews should check.
- Call `add_treat_box_entry` when the review validates a reusable convention, pattern, or
  optimization that future work should follow.
- Use `source_agent="chatons:review"` for inline findings, or the reviewer agent name for
  delegated findings.
- Do not record speculative or low-confidence findings.

## Tips

- Chatons Cartographes reviewers find issues grep-based reviews miss: unupdated dependents, broken contracts, circular dependencies
- `chaton-expert-impact` catches the most critical issues — the "did you forget to update X?" findings
- Use `mode:autofix` in pipelines, `mode:report-only` for dry runs
- The subgraph context gives reviewers full structural awareness without needing MCP tool access

## Contract

- Must work without delegated reviewers.
- May use preserved framework reviewers when the runtime supports it.
- Must not rely on a plugin-backed agent registry to perform a valid review.
- Must query litter/treat memory before review and record validated durable lessons after review.
- Must issue every interactive triage prompt via `AskUserQuestion` per
  `../chatons/references/ask-user-protocol.md`. `mode:autofix` and
  `mode:report-only` must not call `AskUserQuestion`.

## Orchestration

- **Orchestration script:** `../chatons/references/workflows/review.orch.js`
- **Dispatch policy:** `../chatons/references/dispatch-policy.md`
- **Entry self-check:** required — refuses unless a since-baseline diff or uncommitted changes exist
