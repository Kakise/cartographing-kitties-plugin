# Cartographing Kittens

Kitty builds a local SQLite graph of your code with [tree-sitter](https://tree-sitter.github.io/tree-sitter/).
Ask which tests depend on a function, trace calls across files, or use the graph
to plan and review a change.

**V3** ships 14 skills, 27 [MCP tools](#mcp-tools) and three prompts.
See [migration and local testing](docs/migrations/v3.md) for the new approval
step, project binding and error handling. The marketplace launcher requires a
published 3.x server. Use the local build instructions before release.

## Install the Kitty plugin

You can install `kitty` in **Codex**, **Claude Code** or **Hermes Agent**. Each client loads the same
[skills](./plugins/kitty/skills) and starts the server with
`uvx --from "cartographing-kittens>=3,<4" cartographing-kittens`.
Install [uv](https://docs.astral.sh/uv/getting-started/installation/) and make sure `uvx` is on
your `PATH`. The plugin handles MCP registration.

On first use, uv can download Python from GitHub and packages from PyPI.
Hybrid search can download a Model2Vec model from Hugging Face. Embeddings
are computed locally. For a disconnected setup, preinstall the server and
set `KITTY_EMBED_MODEL_PATH` to an existing local model directory.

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
Start a session in the project, run `$kitty:kitty-index` and confirm the project
path. Then try `$kitty:kitty-explore Map the main modules in this project.`
Codex runs the workflows inline.

### Claude Code

```bash
claude plugin marketplace add Kakise/cartographing-kitties-plugin
claude plugin install kitty@cartographing-kitties
```

Start a new Claude Code session in your project and run `/kitty:kitty-index`.
Claude Code can delegate research and review to the [framework agents](./plugins/kitty/agents).

### Hermes Agent

Install the plugin subdirectory with [Hermes Agent](https://github.com/NousResearch/hermes-agent/releases/tag/v1.0.4)
(tested with 1.0.4). These commands use the default branch once V3 is merged
and the 3.x server is on PyPI. For a local build, see the
[Hermes preview instructions](docs/migrations/v3.md#test-hermes-before-release).

```bash
hermes plugins install Kakise/cartographing-kitties-plugin/plugins/kitty --no-enable
hermes plugins enable kitty
hermes plugins show kitty
```

Start a new interactive Hermes session in the project. Run `/kitty:kitty-index`,
verify the returned project path, then try `/kitty:kitty-status`. Hermes loads
the skills and local MCP server together. A manual `mcp_servers.kitty` entry
in your profile takes precedence. Remove duplicate registrations to use the
packaged server.

Kitty requests approval for MCP calls, including reads. Hermes can remember a
grant for the session. An unattended call without a grant can fail. The
five-minute tool timeout allows for an initial index of a large project.
Workflows run inline and keep Claude-specific delegation disabled.

### Portable clients

Load [plugins/kitty](./plugins/kitty) as an [Agent Plugins 1.0](https://agent-plugins.org/specification)
directory. Clients discover the root [manifest](plugins/kitty/plugin.json),
[stdio configuration](plugins/kitty/mcp.json) and `skills/`. If the server starts
inside the plugin cache, run the index skill once per process to bind your
workspace. See [workspace selection](docs/migrations/v3.md#select-the-workspace).

## Generated Plugin Assets

Edit the YAML in `plugins/kitty/_source/` and regenerate the affected files.
Each generator supports `--check` for detecting drift.

| Source | Script in `scripts/` | Output |
|---|---|---|
| `agents/*.yaml` | `generate_agents.py` | Claude agents and roster |
| `skills/*.yaml` | `generate_skills.py` | Installed skills and Codex invocation policies |
| `manifests/plugin.yaml` | `generate_manifests.py` | Portable and host manifests, MCP launchers and both marketplaces |
| Registered Python tools | `generate_tool_reference.py` | [Tool reference](plugins/kitty/skills/kitty/references/tool-reference) |

Run each script with `uv run python scripts/<script>`. Check the generated
skills with `uv run python scripts/validate_skills.py`.

## Install from PyPI (MCP server + utility CLIs)

If you only want the MCP server without the plugin framework:

```bash
pip install "cartographing-kittens>=3,<4"
# or
uvx --from "cartographing-kittens>=3,<4" cartographing-kittens
```

To also get the bundled utility CLIs (the same scripts the kitty utility
skills call into) on your `PATH`, install as a uv tool:

```bash
uv tool install "cartographing-kittens>=3,<4"
```

The installed package provides these commands.

| Command | Purpose |
|---|---|
| `cartographing-kittens` | Run the MCP server over stdio |
| `kitty-graph` | Open the local graph viewer |
| `kitty-validate-skills` | Lint SKILL.md frontmatter against the Claude Code spec |
| `kitty-plan-status` | Inspect / mutate plan documents under `docs/plans/` |
| `kitty-generate-agents` | Regenerate `agents/` from `_source/agents/*.yaml` |
| `kitty-generate-skills` | Regenerate `skills/*/SKILL.md` from `_source/skills/*.yaml` |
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
      "args": ["--from", "cartographing-kittens>=3,<4", "cartographing-kittens"],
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
      "args": ["--from", "cartographing-kittens>=3,<4", "cartographing-kittens"],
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

Use the skill name after `/kitty:` in Claude Code or Hermes Agent, or `$kitty:` in Codex.
For example, ask `$kitty:kitty-impact What calls calculate_tax?` Explicit
entries require a direct request. Other skills can also trigger from a question.

| Skill | When to use it |
|---|---|
| `kitty` | Choose a graph query or workflow |
| `kitty-index` (explicit) | Bind a workspace, refresh the index or request a full rebuild |
| `kitty-status` | Check coverage and recent memory counts without refreshing |
| `kitty-explore` | Understand a file, module or symbol |
| `kitty-impact` | Trace dependencies and callers before a refactor |
| `kitty-annotate` (explicit) | Add summaries and tags for search |
| `kitty-brainstorm` | Clarify requirements |
| `kitty-plan` | Create or refine a plan and offer it for approval |
| `kitty-plans` | View progress across plans or audit them |
| `kitty-work` (explicit) | Execute an approved plan or resume one in progress |
| `kitty-review` | Inspect a diff and check it against the plan |
| `kitty-lfg` (explicit) | Plan, implement, test, review and apply safe fixes |
| `kitty-validate-skills` | Check skill metadata, invocation policies and links |
| `kitty-bump-version` (explicit) | Prepare a versioned release |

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

The examples below use Claude Code and Hermes Agent slash commands. In Codex, select the matching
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
Approve the plan when prompted. Use the returned path in the next step.

**Step 3 — Work**

```
/kitty:kitty-work docs/plans/your-plan.md
```

Kitty verifies each unit, updates its state and checks the graph after edits.

**Step 4 — Review**

```
/kitty:kitty-review
```

### Full autonomous mode

```
/kitty:kitty-lfg Add rate limiting to the API
```

This runs approval, implementation, tests, report-only review and safe fixes.
Git changes stay local unless you authorize committing or publishing.

### Best Practices

1. **Index first** — Run `index_codebase` at the start of a conversation if you're unsure about graph freshness. Read-only status and plan lookups skip indexing.

2. **Annotate for semantic search** — `search` works on node names by default. Run `kitty-annotate` to add summaries and tags for domain queries like "find auth code"; the workflow honors model-tier hints and can requeue low-quality annotations before the next pass.

3. **Use impact analysis before changes** — Before modifying shared code, run `kitty-impact` or ask "what depends on X?" to understand the blast radius.

4. **Prefer the workflow contract over runtime assumptions** — delegation is useful when available, but skills must still work inline.

5. **Review with structure** — `kitty-review` finds issues that text-based reviews miss: unupdated dependents, broken contracts, circular dependencies, test coverage gaps.

## Agents

The files under [`plugins/kitty/agents`](./plugins/kitty/agents) are generated first-class
framework components. The runtime-neutral declaration lives in
[`plugins/kitty/agents/manifest.json`](./plugins/kitty/agents/manifest.json).

### Research

`librarian-kitten` examines a focused context bundle through one of four
lenses covering architecture, recurring patterns, impact or call flow.

### Review Agents (Expert Kittens)

Used by the framework for structural code review. Runtime-specific delegation is optional.

| Agent | When | Purpose |
|-------|------|---------|
| `expert-kitten-correctness` | Always | Logic errors, edge cases, state bugs |
| `expert-kitten-testing` | Always | Test coverage gaps via dependency graph |
| `expert-kitten-impact` | 3+ files changed | Blast radius — unreviewed downstream effects |
| `expert-kitten-structure` | New files created | Naming, architecture, import hygiene |
| `expert-kitten-context` | Large context bundles | Check for excess or missing context |

### Cartographing Kitten

| Agent | Purpose |
|-------|---------|
| `cartographing-kitten` | Batch annotation specialist — processes nodes with summaries, tags, and roles |

## MCP Tools

Inspect [generated tool schemas](plugins/kitty/skills/kitty/references/tool-reference)
for exact inputs, behavior hints and response fields. Check `isError` before
using a result. Empty search results and missing symbols are normal responses.

| Group | Tools |
|---|---|
| Index | `index_codebase`, `annotation_status` |
| Explore | `query_node`, `batch_query_nodes`, `get_file_structure`, `get_context_summary`, `search` |
| Analyze | `find_dependencies`, `find_dependents`, `rank_nodes` |
| Annotate | `get_pending_annotations`, `submit_annotations`, `find_stale_annotations`, `find_low_quality_annotations`, `requeue_low_quality_annotations` |
| Memory | `query_litter_box`, `add_litter_box_entry`, `query_treat_box`, `add_treat_box_entry`, `get_agent_handoff` |
| Plans | `plan_create`, `plan_status`, `plan_set_status`, `plan_set_unit_state`, `plan_audit` |
| Verify | `graph_diff`, `validate_graph` |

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
