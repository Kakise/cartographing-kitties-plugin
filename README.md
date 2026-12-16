# Chatons Cartographes

Chatons Cartographes builds a local SQLite graph of your code with [tree-sitter](https://tree-sitter.github.io/tree-sitter/).
Ask which tests depend on a function, trace calls across files, or use the graph
to plan and review a change.

**4.0** ships 14 skills, 27 [MCP tools](#mcp-tools) and three prompts under a new name:
formerly Cartographing Kittens, now Chatons Cartographes. The [rebrand migration](docs/migrations/chatons-cartographes.md)
lists the renamed install IDs, commands and environment variables.
See [migration and local testing](docs/migrations/v3.md) for the approval
step, project binding and error handling. The marketplace launcher requires a
published 4.x server. Use the local build instructions before release.

## Install the Chatons Cartographes plugin

You can install `chatons` in **Codex**, **Claude Code** or **Hermes Agent**. Each client loads the same
[skills](./plugins/chatons/skills) and starts the server with
`uvx --from "chatons-cartographes>=4,<5" chatons-cartographes`.
Install [uv](https://docs.astral.sh/uv/getting-started/installation/) and make sure `uvx` is on
your `PATH`. The plugin handles MCP registration.

On first use, uv can download Python from GitHub and packages from PyPI.
Hybrid search can download a Model2Vec model from Hugging Face. Embeddings
are computed locally. For a disconnected setup, preinstall the server and
set `CHATONS_EMBED_MODEL_PATH` to an existing local model directory.

Run the commands below in your terminal. **For a local checkout**, run them from the repository
root and replace `Kakise/chatons-cartographes-plugin` with `./` in each `marketplace add` command.
Both marketplaces are named `chatons-cartographes`.

### Codex CLI

```bash
codex plugin marketplace add Kakise/chatons-cartographes-plugin
codex plugin add chatons@chatons-cartographes
```

You can also select **Chatons Cartographes** in `/plugins` after adding the marketplace.
Start a session in the project, run `$chatons:chatons-index` and confirm the project
path. Then try `$chatons:chatons-explore Map the main modules in this project.`
Codex runs the workflows inline.

### Claude Code

```bash
claude plugin marketplace add Kakise/chatons-cartographes-plugin
claude plugin install chatons@chatons-cartographes
```

Start a new Claude Code session in your project and run `/chatons:chatons-index`.
Claude Code can delegate research and review to the [framework agents](./plugins/chatons/agents).

### Hermes Agent

Install the plugin subdirectory with [Hermes Agent](https://github.com/NousResearch/hermes-agent/releases/tag/v1.0.4)
(tested with 1.0.4). These commands use the default branch once the 4.x server
is on PyPI. For a local build, see the
[Hermes preview instructions](docs/migrations/v3.md#test-hermes-before-release).

```bash
hermes plugins install Kakise/chatons-cartographes-plugin/plugins/chatons --no-enable
hermes plugins enable chatons
hermes plugins show chatons
```

Start a new interactive Hermes session in the project. Run `/chatons:chatons-index`,
verify the returned project path, then try `/chatons:chatons-status`. Hermes loads
the skills and local MCP server together. A manual `mcp_servers.chatons` entry
in your profile takes precedence. Remove duplicate registrations to use the
packaged server.

Chatons Cartographes requests approval for MCP calls, including reads. Hermes can remember a
grant for the session. An unattended call without a grant can fail. The
five-minute tool timeout allows for an initial index of a large project.
Workflows run inline and keep Claude-specific delegation disabled.

### Portable clients

Load [plugins/chatons](./plugins/chatons) as an [Agent Plugins 1.0](https://agent-plugins.org/specification)
directory. Clients discover the root [manifest](plugins/chatons/plugin.json),
[stdio configuration](plugins/chatons/mcp.json) and `skills/`. If the server starts
inside the plugin cache, run the index skill once per process to bind your
workspace. See [workspace selection](docs/migrations/v3.md#select-the-workspace).

## Generated Plugin Assets

Edit the YAML in `plugins/chatons/_source/` and regenerate the affected files.
Each generator supports `--check` for detecting drift.

| Source | Script in `scripts/` | Output |
|---|---|---|
| `agents/*.yaml` | `generate_agents.py` | Claude agents and roster |
| `skills/*.yaml` | `generate_skills.py` | Installed skills and Codex invocation policies |
| `manifests/plugin.yaml` | `generate_manifests.py` | Portable and host manifests, MCP launchers and both marketplaces |
| Registered Python tools | `generate_tool_reference.py` | [Tool reference](plugins/chatons/skills/chatons/references/tool-reference) |

Run each script with `uv run python scripts/<script>`. Check the generated
skills with `uv run python scripts/validate_skills.py`.

## Install from PyPI (MCP server + utility CLIs)

If you only want the MCP server without the plugin framework:

```bash
pip install "chatons-cartographes>=4,<5"
# or
uvx --from "chatons-cartographes>=4,<5" chatons-cartographes
```

To also get the bundled utility CLIs (the same scripts the chatons utility
skills call into) on your `PATH`, install as a uv tool:

```bash
uv tool install "chatons-cartographes>=4,<5"
```

The installed package provides these commands.

| Command | Purpose |
|---|---|
| `chatons-cartographes` | Run the MCP server over stdio |
| `chatons-graph` | Open the local graph viewer |
| `chatons-validate-skills` | Lint SKILL.md frontmatter against the Claude Code spec |
| `chatons-plan-status` | Inspect / mutate plan documents under `docs/plans/` |
| `chatons-generate-agents` | Regenerate `agents/` from `_source/agents/*.yaml` |
| `chatons-generate-skills` | Regenerate `skills/*/SKILL.md` from `_source/skills/*.yaml` |
| `chatons-generate-manifests` | Regenerate plugin and MCP manifests |
| `chatons-generate-tool-reference` | Regenerate the MCP tool reference docs |

The generators are project-internal (they assume the chatons `_source/`
layout); the validation and plan-status commands work on any project that
follows the same conventions.

Then add to your MCP client config (`.mcp.json`):

```json
{
  "mcpServers": {
    "chatons": {
      "command": "uvx",
      "args": ["--from", "chatons-cartographes>=4,<5", "chatons-cartographes"],
      "env": {
        "CHATONS_PROJECT_ROOT": "/path/to/your/project"
      }
    }
  }
}
```

To centralize graph storage outside the repo, add `CHATONS_STORAGE_ROOT` to the same `env` block:

```json
{
  "mcpServers": {
    "chatons": {
      "command": "uvx",
      "args": ["--from", "chatons-cartographes>=4,<5", "chatons-cartographes"],
      "env": {
        "CHATONS_PROJECT_ROOT": "/path/to/your/project",
        "CHATONS_STORAGE_ROOT": "/path/to/chatons-storage"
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

Use the skill name after `/chatons:` in Claude Code or Hermes Agent, or `$chatons:` in Codex.
For example, ask `$chatons:chatons-impact What calls calculate_tax?` Explicit
entries require a direct request. Other skills can also trigger from a question.

| Skill | When to use it |
|---|---|
| `chatons` | Choose a graph query or workflow |
| `chatons-index` (explicit) | Bind a workspace, refresh the index or request a full rebuild |
| `chatons-status` | Check coverage and recent memory counts without refreshing |
| `chatons-explore` | Understand a file, module or symbol |
| `chatons-impact` | Trace dependencies and callers before a refactor |
| `chatons-annotate` (explicit) | Add summaries and tags for search |
| `chatons-brainstorm` | Clarify requirements |
| `chatons-plan` | Create or refine a plan and offer it for approval |
| `chatons-plans` | View progress across plans or audit them |
| `chatons-work` (explicit) | Execute an approved plan or resume one in progress |
| `chatons-review` | Inspect a diff and check it against the plan |
| `chatons-lfg` (explicit) | Plan, implement, test, review and apply safe fixes |
| `chatons-validate-skills` | Check skill metadata, invocation policies and links |
| `chatons-bump-version` (explicit) | Prepare a versioned release |

## How to Use the Framework

### Quick start — Explore a codebase

Just ask a structural question. The `chatons` router skill picks the right approach:

```
You: What depends on the UserService class?
→ Chatons Cartographes uses find_dependents to show all callers, importers, and subclasses

You: How is the API module organized?
→ Chatons Cartographes uses get_file_structure to show all definitions and relationships

You: Find all authentication-related code
→ Chatons Cartographes uses search (after annotation) for semantic discovery
```

### Build a feature — Full pipeline

The examples below use Claude Code and Hermes Agent slash commands. In Codex, select the matching
skill with `$`, for example `$chatons:chatons-plan Add rate limiting to the API`.

**Step 1: Brainstorm** (optional but recommended for ambiguous features)
```
/chatons:chatons-brainstorm Add rate limiting to the API
```
Builds structural context for the target area, then uses the framework research workflow to refine requirements. Produces a requirements document.

**Step 2: Plan**
```
/chatons:chatons-plan Add rate limiting to the API
```
Approve the plan when prompted. Use the returned path in the next step.

**Step 3 — Work**

```
/chatons:chatons-work docs/plans/your-plan.md
```

Chatons Cartographes verifies each unit, updates its state and checks the graph after edits.

**Step 4 — Review**

```
/chatons:chatons-review
```

### Full autonomous mode

```
/chatons:chatons-lfg Add rate limiting to the API
```

This runs approval, implementation, tests, report-only review and safe fixes.
Git changes stay local unless you authorize committing or publishing.

### Best Practices

1. **Index first** — Run `index_codebase` at the start of a conversation if you're unsure about graph freshness. Read-only status and plan lookups skip indexing.

2. **Annotate for semantic search** — `search` works on node names by default. Run `chatons-annotate` to add summaries and tags for domain queries like "find auth code"; the workflow honors model-tier hints and can requeue low-quality annotations before the next pass.

3. **Use impact analysis before changes** — Before modifying shared code, run `chatons-impact` or ask "what depends on X?" to understand the blast radius.

4. **Prefer the workflow contract over runtime assumptions** — delegation is useful when available, but skills must still work inline.

5. **Review with structure** — `chatons-review` finds issues that text-based reviews miss: unupdated dependents, broken contracts, circular dependencies, test coverage gaps.

## Agents

The files under [`plugins/chatons/agents`](./plugins/chatons/agents) are generated first-class
framework components. The runtime-neutral declaration lives in
[`plugins/chatons/agents/manifest.json`](./plugins/chatons/agents/manifest.json).

### Research

`chaton-libraire` examines a focused context bundle through one of four
lenses covering architecture, recurring patterns, impact or call flow.

### Review Agents (Chatons Experts)

Used by the framework for structural code review. Runtime-specific delegation is optional.

| Agent | When | Purpose |
|-------|------|---------|
| `chaton-expert-correctness` | Always | Logic errors, edge cases, state bugs |
| `chaton-expert-testing` | Always | Test coverage gaps via dependency graph |
| `chaton-expert-impact` | 3+ files changed | Blast radius — unreviewed downstream effects |
| `chaton-expert-structure` | New files created | Naming, architecture, import hygiene |
| `chaton-expert-context` | Large context bundles | Check for excess or missing context |

### Chaton Cartographe

| Agent | Purpose |
|-------|---------|
| `chaton-cartographe` | Batch annotation specialist — processes nodes with summaries, tags, and roles |

## MCP Tools

Inspect [generated tool schemas](plugins/chatons/skills/chatons/references/tool-reference)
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

Chatons Cartographes builds a knowledge graph in three phases:

**Phase 1 — Parse.** Each source file is parsed with tree-sitter. The extractor walks the AST and emits `Definition`, `Import`, and `CallSite` objects.

**Phase 2 — Resolve imports.** Import statements are resolved to target files and definitions. Python module paths are converted to file paths; TypeScript/JS relative imports are resolved with extension fallback.

**Phase 3 — Resolve calls.** Call sites are matched to definitions using four strategies: `self.method()`, `imported_name()`, `qualifier.method()`, and `local_function()`.

### Graph conventions

- **Qualified names** use `::` separator: `module.path::ClassName::method_name`
- **Edge kinds**: `imports`, `calls`, `inherits`, `contains`, `depends_on`
- **Node kinds**: `module`, `class`, `function`, `method`, `variable`
- By default the graph is stored at `.pawprints/graph.db` in the project root
- If `CHATONS_STORAGE_ROOT` is set, the graph and memory exports live in a per-project directory under that storage root

## Development

```bash
git clone https://github.com/Kakise/chatons-cartographes-plugin.git
cd chatons-cartographes-plugin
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
