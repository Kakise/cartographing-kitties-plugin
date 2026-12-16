# Chatons Cartographes

AST-powered codebase intelligence framework for AI coding agents.

## Architecture

| Layer | Location | Purpose |
|-------|----------|---------|
| Parsing | `src/cartograph/parsing/` | Tree-sitter AST extraction for Python, TypeScript, JavaScript, Rust, C++ |
| Indexing | `src/cartograph/indexing/` | File discovery, incremental change detection, cross-file resolution |
| Storage | `src/cartograph/storage/` | SQLite graph database with FTS5 search and recursive CTE traversal |
| Annotation | `src/cartograph/annotation/` | LLM-driven semantic enrichment (summaries, tags, roles) |
| Memory | `src/cartograph/memory/` | Litter-box (negative) and treat-box (positive) persistent memory |
| MCP Server | `src/cartograph/server/` | MCPServer (`mcp` 2.x) — structural query, annotation, memory, and workflow tools |
| Server Tools | `src/cartograph/server/tools/` | Tool implementations (index, query, analysis, annotate, memory, reactive) |
| Server Prompts | `src/cartograph/server/prompts/` | Prompt implementations (explore, refactor, annotate) |
| Web | `src/cartograph/web/` | Web-based graph viewer / browser UI |

## Conventions

- Qualified names use `::` separator: `module.path::ClassName::method_name`
- Edge kinds: `imports`, `calls`, `inherits`, `contains`, `depends_on`
- Node kinds: `module`, `class`, `function`, `method`, `variable`
- Graph stored at `.pawprints/graph.db` in project root by default
- Set `CHATONS_STORAGE_ROOT` to place per-project graph data under a centralized storage directory
- Indexing is incremental by default — only changed files are re-parsed
- `query_node`, `search`, `rank_nodes`, `get_context_summary`, and `get_file_structure`
  responses include a `centrality` field — a weighted-PageRank score in `[0, 1]` reflecting
  each node's structural importance. The cache is refreshed lazily on first read after the
  graph changes.
- Plans under `docs/plans/` carry machine-readable state (frontmatter `status` + per-unit
  `**State:**` lines). See `docs/architecture/plan-state-conventions.md`. The
  `/chatons:chatons-plans` slash command (or `uv run python scripts/plan_status.py report`) renders the
  cross-plan dashboard; `audit` runs in pre-commit.
- Skills ask the user via Claude Code's `AskUserQuestion` tool whenever 2-4
  enumerable options exist (handoff menus, triage decisions, clarifying
  questions). Pipeline modes (`chatons:lfg`, `mode:autofix`, `mode:report-only`,
  autonomous loops) skip prompts and pick the recommended option silently. See
  `plugins/chatons/skills/chatons/references/ask-user-protocol.md` for the full
  contract and worked examples.

## Plugin authoring

Keep the native and portable distributions in `plugins/chatons/` aligned.
The release targets Agent Plugins 1.0, Claude Code, Codex and Hermes Agent. Both marketplace
IDs are `chatons-cartographes` (renamed in 4.0.0, see `docs/migrations/chatons-cartographes.md`).

- Edit `plugins/chatons/_source/skills/*.yaml` and run `uv run python scripts/generate_skills.py`.
  Each skill name must match its directory, with 1–64 lowercase letters or digits
  and single internal hyphens. Keep descriptions short and put runtime requirements
  in `compatibility`. Use relative links and keep bodies under 500 lines. Run
  `uv run python scripts/validate_skills.py`.
- Use `/chatons:chatons-plan` in Claude Code and Hermes Agent or `$chatons:chatons-plan` in Codex.
  Hermes reads shared references via `skill_view` scoped to `chatons:chatons`.
  Keep its server policy in the portable manifest extension.
  Pair explicit invocation with Codex's `allow_implicit_invocation: false`. Use
  `allowed-tools` only for intentional preapprovals. The main conversation runs
  graph operations. Framework agents take a bundle and never call MCP.
- Edit `_source/agents/*.yaml` and run `uv run python scripts/generate_agents.py`.
  Use supported model aliases and effort. Keep tool budgets narrow.
- Edit `_source/manifests/plugin.yaml` and run `uv run python scripts/generate_manifests.py`
  for both marketplaces, portable files and native manifests. Use a single stdio
  registration per host. For tool changes regenerate the reference via
  `uv run python scripts/generate_tool_reference.py`. Each generator supports `--check`.
- See [migration and testing](docs/migrations/v3.md) for workspace selection,
  exact launcher checks, real stdio tests and optional model evaluations.

## Workflow Pipeline

```
chatons:brainstorm → chatons:plan → chatons:work → chatons:review
```

Or use `chatons:lfg` for full autonomous execution (plan → work → review).

### When to use each skill

| Situation | Skill |
|-----------|-------|
| Exploring code structure | `chatons:explore` |
| Understanding change impact | `chatons:impact` |
| Enabling semantic search | `chatons:annotate` |
| Gathering requirements for a feature | `chatons:brainstorm` |
| Planning implementation | `chatons:plan` |
| Building features | `chatons:work` |
| Reviewing code changes | `chatons:review` |
| Full autonomous pipeline | `chatons:lfg` |

### Utility skills (reusable across projects)

These wrap reusable patterns the framework has accumulated; they work on any
project that follows the same conventions, not just on this repo.

| Situation | Skill | Backing entry point |
|-----------|-------|---------------------|
| Cut a SemVer release for a VCS-versioned project | `chatons:bump-version` | (procedure only — no script needed) |
| Validate SKILL.md frontmatter against the Claude Code spec | `chatons:validate-skills` | `chatons-validate-skills` |

## MCP Tool Surface

### Annotation

| Tool | Purpose |
|------|---------|
| `get_pending_annotations` | Fetch pending nodes with source, neighbor context, seed taxonomy, `recommended_model_tier`, and `requeue_reason` when present. |
| `submit_annotations` | Persist generated summaries, tags, and roles, or mark ambiguous nodes failed. |
| `find_low_quality_annotations` | Audit annotated nodes for placeholder summaries, too-short summaries, missing name references, and generic fallback roles. |
| `requeue_low_quality_annotations` | Move low-quality annotations back to pending; dry-run by default and caps repeat requeues by marking failed. |

### Planning (plan-state)

Plan-state ships in the package (`cartograph.planning`) and is exposed as MCP tools — the
**sole durable resume authority** (the run journal under `.pawprints/runs/` is disposable).

| Tool | Purpose |
|------|---------|
| `plan_create` | Create a plan file + register its units (frontmatter + per-unit state). |
| `plan_status` | Read a plan's rollup status and per-unit states. |
| `plan_set_unit_state` | Flip one unit's state (`in_progress`/`complete`/`skipped`), recording the commit. |
| `plan_set_status` | Set the plan's status. Use `ready` for approval and `in_progress` for resume. |
| `plan_audit` | Validate a plan against the plan-state conventions. |

The `chatons` conductor owns the run journal at `.pawprints/runs/<run-id>/` (`bundle.md`,
`args.json`, journal) and treats any non-success `plan_*` result as a hard failure.

### Workflow Contract

The `chatons` conductor is the **sole MCP client**: it fetches graph context, writes one
Context Bundle, and dispatches an MCP-free agent fan-out per run boundary. Framework
subagents are discovered from `plugins/chatons/agents/` and never call MCP themselves.

Canonical reference: `docs/architecture/orchestration-model.md`.
Repository boundary reference: `docs/architecture/repo-boundaries.md`.

The consolidated `chaton-libraire` runs under one lens per dispatch
(`architecture`/`pattern`/`flow`/`impact`); the conductor dispatches as follows:

**chatons:brainstorm** — `chaton-libraire` lenses: architecture, pattern.

**chatons:plan** — `chaton-libraire` lenses: architecture, pattern, flow, impact.

**chatons:work** — per-unit fan-out: implement → two-gate self-review. The post-write
re-index / `graph_diff` / `validate_graph`, plan-state update, and any authorized commit are main-loop
run boundaries, not in the dispatched script.

**chatons:review** — always-on `chaton-expert-correctness` + `chaton-expert-testing`;
conditional `chaton-expert-impact` (3+ files / public API), `chaton-expert-structure`
(new files / module boundary), `chaton-expert-context` (Context Bundle ≥10k tokens).

## Agent Output Contracts

Use the [shared output envelope](plugins/chatons/skills/chatons/references/agent-output-contract.md).
Check `status`, `agent` and `role` before using `findings_or_observations`.
Keep the source references and summary. A failed or malformed review needs
resolution before reporting that the review passed.

## Chatons Cartographes-First Principle

The main-loop orchestrator (the `chatons` conductor) is the **sole MCP client** — it uses
Chatons Cartographes MCP tools as the primary codebase intelligence and distills the results
into a Context Bundle for MCP-free agents. The orchestrator and skills use:

| Need | Tool | NOT |
|------|------|----|
| Understand a file's structure | `get_file_structure` | Reading entire file |
| Find what depends on X | `find_dependents` | Grep for import statements |
| Understand a symbol | `query_node` | Grep for the name |
| Find code by domain | `search` (after annotation) | Grep for keywords |
| Assess change impact | `find_dependents` + `find_dependencies` | Manual file reading |

Fall back to grep/glob only for text-literal searches (error messages, string constants, TODOs).

## Development

```bash
uv sync --all-extras          # Install dependencies
uv run pytest                 # Run tests
uv run ruff check src/        # Lint
uv run ruff format --check src/  # Format check
uv run basedpyright --level error  # Type check
uv run codespell src          # Spell check
uv run pre-commit install     # Install git hooks (one-time)
uv run pre-commit run --all-files  # Run hooks against all files
```

## MCP Server (local dev)

```bash
uv run python -m cartograph.server.main   # Start server via stdio
```

## Testing

Tests live in `tests/`. Fixtures in `tests/fixtures/` are sample projects — not test modules.
Run with `uv run pytest`. CI matrix tests Python 3.13-3.14.

## Releasing (version bump)

The package version is **derived from git tags** via
[`uv-dynamic-versioning`](https://github.com/ninoseki/uv-dynamic-versioning/)
(`[tool.uv-dynamic-versioning]` in `pyproject.toml`, `style = "pep440"`,
`bump = true`). There is no hard-coded `version =` field — `pyproject.toml`
declares `dynamic = ["version"]` and `hatchling` resolves it at build time
from `git describe`.

To cut a release:

1. Land all changes on `main` (this is the only branch tags should be cut
   from). Confirm `git describe --tags` returns the previous release tag
   plus the new commits.
2. Pick the next version using [SemVer](https://semver.org/):
   - **MAJOR** (`v2.0.0`): breaking changes to the MCP tool surface, the
     graph schema, or public Python APIs.
   - **MINOR** (`v1.2.0`): new languages, new tools, new skills/agents, new
     migrations that are backwards-compatible.
   - **PATCH** (`v1.1.2`): bug fixes, doc-only changes, dependency bumps.
3. Tag the release commit and push the tag:

   ```bash
   git tag -a v1.2.0 -m "v1.2.0 — <one-line summary>"
   git push origin v1.2.0
   ```

4. Create a GitHub release from the tag — that triggers
   `.github/workflows/publish.yml`, which runs the test matrix, builds the
   wheel with the resolved version, and publishes to PyPI via OIDC trusted
   publishing. The first 4.x publish needs the `chatons-cartographes` PyPI
   project with a pending trusted publisher for this repository and
   `publish.yml`; publishers do not follow the rename from
   `cartographing-kittens`.

Between tags, builds report a development version (e.g.
`1.1.1.post9.dev0+g257883c`), which is expected.
