# Cartographing Kittens

AST-powered codebase intelligence for AI coding agents.

Cartographing Kittens parses your code with [tree-sitter](https://tree-sitter.github.io/tree-sitter/), builds a structural graph in SQLite, and exposes it as an [MCP](https://modelcontextprotocol.io/) server. It answers questions that grep can't: *what depends on this function?*, *what breaks if I change this class?*, *show me all the auth-related code*.

## Install the Kitty plugin

You can install `kitty` in **Codex**, **Claude Code**, or both. Each client loads the same
[skills](./plugins/kitty/skills) and starts the MCP server with `uvx cartographing-kittens`.
Install [uv](https://docs.astral.sh/uv/getting-started/installation/) and make sure `uvx` is on
your `PATH`. The plugin handles MCP registration.

Run the commands below in your terminal. **For a local checkout**, run them from the repository
root and replace `Kakise/cartographing-kitties-plugin` with `./` in each `marketplace add` command.
Keep the marketplace names as shown. Codex uses `cartographing-kittens` and Claude Code uses
`cartographing-kitties`.

### Codex CLI

```bash
codex plugin marketplace add Kakise/cartographing-kitties-plugin
codex plugin add kitty@cartographing-kittens
```

You can also select **Cartographing Kittens** in `/plugins` after adding the marketplace.
Start a new Codex session in the project you want to explore and try
`$kitty:kitty-explore Map the main modules in this project.`
Codex runs the workflow steps inline. Use the `$` picker to explicitly start
`kitty-annotate`, `kitty-work`, or `kitty-lfg`.

### Claude Code

```bash
claude plugin marketplace add Kakise/cartographing-kitties-plugin
claude plugin install kitty@cartographing-kitties
```

Start a new Claude Code session in your project and run `/kitty:kitty-index`.
Claude Code also loads the [slash commands](./plugins/kitty/commands) and
[framework agents](./plugins/kitty/agents) for delegated workflows.

## Generated Plugin Assets

Agents, skills, and command prompts are generated from YAML sources:

| Surface | Source | Generated output |
|---|---|---|
| Agents | `plugins/kitty/_source/agents/*.yaml` | Claude markdown in `plugins/kitty/agents/` |
| Skills | `plugins/kitty/_source/skills/*.yaml` | `plugins/kitty/skills/*/SKILL.md` |
| Commands | `plugins/kitty/_source/commands/*.yaml` | Claude command markdown in `plugins/kitty/commands/` |
| Plugin manifests | `plugins/kitty/_source/manifests/plugin.yaml` | [Codex](./plugins/kitty/.codex-plugin/plugin.json), [Claude Code](./plugins/kitty/.claude-plugin/plugin.json), and [MCP](./plugins/kitty/.mcp.json) manifests |

Regenerate after editing sources:

```bash
uv run python scripts/generate_agents.py
uv run python scripts/generate_skills.py
uv run python scripts/generate_commands.py
uv run python scripts/generate_manifests.py
```

## Install from PyPI (MCP server + utility CLIs)

If you only want the MCP server without the plugin framework:

```bash
pip install cartographing-kittens
# or
uvx cartographing-kittens
```

To also get the bundled utility CLIs (the same scripts the kitty utility
skills call into) on your `PATH`, install as a uv tool:

```bash
uv tool install cartographing-kittens
```

Once installed this way, the following entry points are available globally
and the `kitty:bump-version` and `kitty:validate-skills` utility skills will
prefer them over the in-repo fallbacks:

| Command | Purpose |
|---|---|
| `cartographing-kittens` / `kitty-graph` | Run the MCP server over stdio |
| `kitty-validate-skills` | Lint SKILL.md frontmatter against the Claude Code spec |
| `kitty-plan-status` | Inspect / mutate plan documents under `docs/plans/` |
| `kitty-generate-agents` | Regenerate `agents/` from `_source/agents/*.yaml` |
| `kitty-generate-skills` | Regenerate `skills/*/SKILL.md` from `_source/skills/*.yaml` |
| `kitty-generate-commands` | Regenerate Claude commands from `_source/commands/*.yaml` |
| `kitty-generate-manifests` | Regenerate plugin and MCP manifests |
| `kitty-generate-tool-reference` | Regenerate the MCP tool reference docs |

The generators are project-internal (they assume the kitty `_source/`
layout); the validation and plan-status commands work on any project that
follows the same conventions.

Then add to your MCP client config (`.mcp.json`):

```json
{
  "mcpServers": {
    "kitty": {
      "command": "uvx",
      "args": ["cartographing-kittens"],
      "env": {
        "KITTY_PROJECT_ROOT": "/path/to/your/project"
      }
    }
  }
}
```

To centralize graph storage outside the repo, add `KITTY_STORAGE_ROOT` to the same `env` block:

```json
{
  "mcpServers": {
    "kitty": {
      "command": "uvx",
      "args": ["cartographing-kittens"],
      "env": {
        "KITTY_PROJECT_ROOT": "/path/to/your/project",
        "KITTY_STORAGE_ROOT": "/path/to/kitty-storage"
      }
    }
  }
}
```

This keeps one isolated Cartograph data directory per project under the shared storage root.

## Supported Languages

| Language   | Extensions                                                       |
| ---------- | ---------------------------------------------------------------- |
| Python     | `.py`                                                            |
| TypeScript | `.ts`, `.tsx`                                                    |
| JavaScript | `.js`, `.jsx`                                                    |
| Rust       | `.rs`                                                            |
| C++        | `.cpp`, `.cc`, `.cxx`, `.c++`, `.hpp`, `.hh`, `.hxx`, `.h++`, `.h` |

Notes:

- `.h` files are routed to the C++ grammar. Pure-C headers still parse without
  errors (C is accepted as a syntactic subset of C++), but C-only constructs
  may surface fewer definitions than they would under a dedicated C grammar.
- Rust support resolves `use crate::…`, `use self::…`, and `use super::…` to
  files within the same crate (one `Cargo.toml`). Cargo workspaces are not
  resolved; external crates (`std::`, `serde::…`) are recorded as leaf imports.
- C++ `#include "foo.h"` resolves relative to the source file and to a sibling
  `include/` directory. Angle-bracket includes (`<vector>`) are leaves. Macro
  expansion and template instantiation are not tracked.

## Skills

### Tool Skills — Direct Codebase Intelligence

Use these skills when you need specific structural information from the codebase.

| Skill | Trigger | What it does |
|-------|---------|--------------|
| `kitty` | Any structural/relational question about code | Routes to the right sub-skill based on your question |
| `kitty:explore` | "What's in this file?", "How is this organized?" | Browse definitions, imports, relationships through graph traversal |
| `kitty:impact` | "What depends on X?", "What breaks if I change Y?" | Blast radius analysis with transitive dependency walking |
| `kitty:annotate` | "Enable semantic search", "Annotate the codebase" | Enrich graph nodes with summaries and domain tags |

### Workflow Skills — Engineering Pipeline

Use these skills to go from idea to shipped code with Cartographing Kittens-powered workflow orchestration.
The framework subagents are part of the repository, and Claude Code uses the `agents/` layout directly.
The product vs integration boundary is documented in [`docs/architecture/repo-boundaries.md`](./docs/architecture/repo-boundaries.md).

| Skill | Trigger | What it does |
|-------|---------|--------------|
| `kitty:brainstorm` | "Let's brainstorm", "What should we build?" | Requirements gathering from graph-backed research, inline first with optional delegation |
| `kitty:plan` | "Plan this", "How should we build this?" | Technical planning from graph-backed research, inline first with optional delegation. Audits the plan against `plan_status.py` after writing it. |
| `kitty:work` | "Build this", "Implement the plan" | Execute plans with Cartographing Kittens-first workflow steps and optional delegation. Updates per-unit `**State:**` and plan-level `status:` via `kitty-plan-status set-unit`/`set-status` on every transition. |
| `kitty:review` | "Review this", "Check my code" | Structural code review, inline first with optional reviewer delegation |
| `kitty:lfg` | Full autonomous mode | Chains plan, work, and review without interaction |

### Utility Skills — Reusable Across Projects

These wrap reusable patterns the framework accumulated as utility scripts.
They work on any project that follows the same conventions, not just kitty's.
Each prefers a globally-installed console script (see "Install from PyPI"
above) and falls back to inline agent work when the binary isn't on `PATH`.

| Skill | Trigger | What it does |
|-------|---------|--------------|
| `kitty:bump-version` | "Cut a release", "bump version", "tag vX.Y.Z" | Pick the next SemVer level from commit history, create the annotated tag, push it, and optionally drive a `release: published` GitHub Actions workflow. Procedure-only — no script dependency. |
| `kitty:validate-skills` | "Validate skills", "lint SKILL.md" | Validate Claude Code SKILL.md frontmatter against the official spec (name regex, length caps, allowed-tools naming, body line limit, referenced-file existence) |

## How to Use the Framework

### Quick start — Explore a codebase

Just ask a structural question. The `kitty` router skill picks the right approach:

```
You: What depends on the UserService class?
→ Cartographing Kittens uses find_dependents to show all callers, importers, and subclasses

You: How is the API module organized?
→ Cartographing Kittens uses get_file_structure to show all definitions and relationships

You: Find all authentication-related code
→ Cartographing Kittens uses search (after annotation) for semantic discovery
```

### Build a feature — Full pipeline

The examples below use Claude Code slash commands. In Codex, select the matching
skill with `$`, for example `$kitty:kitty-plan Add rate limiting to the API`.

**Step 1: Brainstorm** (optional but recommended for ambiguous features)
```
/kitty:kitty-brainstorm Add rate limiting to the API
```
Builds structural context for the target area, then uses the framework research workflow to refine requirements. Produces a requirements document.

**Step 2: Plan**
```
/kitty:kitty-plan Add rate limiting to the API
```
Produces an implementation plan with ordered units, test scenarios, and file paths. When the
runtime supports delegation cleanly, the framework may use the generated research subagents;
otherwise the orchestrator runs inline from the same workflow contract.

**Step 3: Work**
```
/kitty:kitty-work
```
Executes the plan with Cartographing Kittens-first workflow steps. The inline-first path:
1. Calls `get_file_structure` and `query_node` on target files
2. Reads existing patterns
3. Implements following codebase conventions
4. Writes tests and verifies

Delegation remains framework-supported, but it is runtime-specific rather than guaranteed.

**Step 4: Review**
```
/kitty:kitty-review
```
Builds structural review context and applies the review workflow. The generated reviewer subagents
remain part of the framework, but the orchestrator must still make sense in an inline execution path.

### Full autonomous mode

Skip all interaction and let Cartographing Kittens handle everything:

```
/kitty:kitty-lfg Add rate limiting to the API
```

This chains plan, work, and review from the same workflow contract. Runtime-specific delegation
may be used where available, but it is not the only execution path.

### Best Practices

1. **Index first** — Run `index_codebase` at the start of a conversation if you're unsure about graph freshness. All workflow skills do this automatically.

2. **Annotate for semantic search** — `search` works on node names by default. Run `kitty:annotate` to add summaries and tags for domain queries like "find auth code"; the workflow honors model-tier hints and can requeue low-quality annotations before the next pass.

3. **Use impact analysis before changes** — Before modifying shared code, run `kitty:impact` or ask "what depends on X?" to understand the blast radius.

4. **Prefer the workflow contract over runtime assumptions** — delegation is useful when available, but skills must still work inline.

5. **Review with structure** — `kitty:review` finds issues that text-based reviews miss: unupdated dependents, broken contracts, circular dependencies, test coverage gaps.

## Agents

The files under [`plugins/kitty/agents`](./plugins/kitty/agents) are generated first-class
framework components. The runtime-neutral declaration lives in
[`plugins/kitty/agents/manifest.json`](./plugins/kitty/agents/manifest.json).

### Research Agents

Used by the framework for codebase understanding. Runtime-specific delegation is optional.

| Agent | Cat Role | Purpose |
|-------|----------|---------|
| `librarian-kitten-researcher` | Librarian Kitten | General codebase exploration — architecture, stack, modules, relationships |
| `librarian-kitten-pattern` | Librarian Kitten | Find existing patterns and conventions to follow |
| `librarian-kitten-impact` | Librarian Kitten | Blast radius and dependency chain analysis |
| `librarian-kitten-flow` | Librarian Kitten | Trace call chains and data flow through the graph |

### Review Agents (Expert Kittens)

Used by the framework for structural code review. Runtime-specific delegation is optional.

| Agent | When | Purpose |
|-------|------|---------|
| `expert-kitten-correctness` | Always | Logic errors, edge cases, state bugs |
| `expert-kitten-testing` | Always | Test coverage gaps via dependency graph |
| `expert-kitten-impact` | 3+ files changed | Blast radius — unreviewed downstream effects |
| `expert-kitten-structure` | New files created | Naming, architecture, import hygiene |

### Cartographing Kitten

| Agent | Purpose |
|-------|---------|
| `cartographing-kitten` | Batch annotation specialist — processes nodes with summaries, tags, and roles |

## MCP Tools

### Indexing

| Tool | Description |
|------|-------------|
| `index_codebase` | Parse code and build/update the graph. `full=true` for complete reindex, `full=false` for incremental. |
| `annotation_status` | Returns counts of pending, annotated, and failed nodes. |

### Search & Exploration

| Tool | Description |
|------|-------------|
| `query_node` | Look up a symbol by name. Returns the node with immediate neighbors. |
| `search` | Full-text search across names and summaries. Filter by `kind`. |
| `get_file_structure` | List all definitions in a file with relationships. |

### Dependency Analysis

| Tool | Description |
|------|-------------|
| `find_dependencies` | What does X depend on? Transitive traversal up to `max_depth` hops. |
| `find_dependents` | What depends on X? Impact analysis for change planning. |

### Annotation

| Tool | Description |
|------|-------------|
| `get_pending_annotations` | Get nodes needing annotation, with source code context and model-tier hints. |
| `submit_annotations` | Write summaries, tags, and roles back to the graph. |
| `find_low_quality_annotations` | Audit annotated nodes for placeholder summaries and generic fallback roles. |
| `requeue_low_quality_annotations` | Re-flag low-quality annotations as pending; dry-run by default. |

### Memory (Litter-Box & Treat-Box)

| Tool | Description |
|------|-------------|
| `add_litter_box_entry` | Record a failure, anti-pattern, or thing to avoid. Auto-exports to `.pawprints/litter-box.md`. |
| `query_litter_box` | Query negative knowledge. Filter by category, search in descriptions. |
| `add_treat_box_entry` | Record a best practice, validated pattern, or thing to always do. Auto-exports to `.pawprints/treat-box.md`. |
| `query_treat_box` | Query positive knowledge. Filter by category, search in descriptions. |

## MCP Prompts

Guided workflows that MCP clients can invoke directly:

| Prompt | Purpose |
|--------|---------|
| `explore_codebase(focus?)` | Step-by-step codebase exploration |
| `plan_refactor(target)` | Guided refactoring with blast radius analysis |
| `annotate_batch(batch_size?)` | Batch annotation workflow |

## How It Works

Cartographing Kittens builds a knowledge graph in three phases:

**Phase 1 — Parse.** Each source file is parsed with tree-sitter. The extractor walks the AST and emits `Definition`, `Import`, and `CallSite` objects.

**Phase 2 — Resolve imports.** Import statements are resolved to target files and definitions. Python module paths are converted to file paths; TypeScript/JS relative imports are resolved with extension fallback.

**Phase 3 — Resolve calls.** Call sites are matched to definitions using four strategies: `self.method()`, `imported_name()`, `qualifier.method()`, and `local_function()`.

### Graph conventions

- **Qualified names** use `::` separator: `module.path::ClassName::method_name`
- **Edge kinds**: `imports`, `calls`, `inherits`, `contains`, `depends_on`
- **Node kinds**: `module`, `class`, `function`, `method`, `variable`
- By default the graph is stored at `.pawprints/graph.db` in the project root
- If `KITTY_STORAGE_ROOT` is set, the graph and memory exports live in a per-project directory under that storage root

## Development

```bash
git clone https://github.com/Kakise/cartographing-kitties-plugin.git
cd cartographing-kitties-plugin
uv sync
```

```bash
uv run pytest              # Tests
uv run ruff check .        # Lint
uv run ruff format --check # Format check
uv run basedpyright        # Type check
uv run codespell src tests # Spell check
```

## License

MIT
