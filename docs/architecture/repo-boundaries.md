# Repository Boundaries

Chatons Cartographes intentionally separates product code from workflow packaging.

## Product

`src/cartograph/` is the product.

It owns:

- parsing
- indexing
- storage
- annotation
- memory
- MCP server prompts and tools

Changes here should improve the reusable code-intelligence system itself.

## Integration

`plugins/chatons/` is the integration layer.

It owns:

- Portable Agent Plugins manifests with Codex and Hermes extensions, native compatibility files and MCP configuration
- optional mocked behavior evaluations
- framework subagent prompts (sourced from `_source/agents/*.yaml`)
- skill content (sourced from `_source/skills/*.yaml`)
- workflow conventions

Hermes Agent installs this directory directly and reads `plugin.json` and
`mcp.json`. Its approval settings and timeout live under
`extensions.com.nousresearch.hermes`. A native `plugin.yaml` here would
override portable discovery. Keep the authoring YAML under `_source/`.

Both marketplaces point to this directory. The Codex catalog is
[`.agents/plugins/marketplace.json`](../../.agents/plugins/marketplace.json) and the Claude Code
catalog is [`.claude-plugin/marketplace.json`](../../.claude-plugin/marketplace.json).
Edit `_source/manifests/plugin.yaml` and run `uv run python scripts/generate_manifests.py`
to update both catalogs, portable `plugin.json` and `mcp.json`, and the native compatibility files.

## Skills

`plugins/chatons/skills/` is vendored in this repository and generated from
`plugins/chatons/_source/skills/*.yaml`.

The generated skill markdown is committed so plugin consumers can install a single repository
without extra checkout steps.

It owns:

- per-skill `SKILL.md` content, frontmatter, and reference docs
- the `compatibility` field and local validator that enforce each skill's runtime requirements

Rules:

- Edit `plugins/chatons/_source/skills/*.yaml`, then run
  `uv run python scripts/generate_skills.py`.
- Do not hand-edit generated `plugins/chatons/skills/*/SKILL.md` files unless you are using
  `scripts/generate_skills.py --bootstrap-from-current` as a migration helper.
- Keep generated skills and source YAML in sync with
  `uv run python scripts/generate_skills.py --check`.

## Rule of Thumb

- If a change adds or changes a reusable AST/MCP capability, it belongs in `src/cartograph/`.
- If a change alters how Codex, Claude Code or Hermes Agent invokes that capability, it belongs in
  `plugins/chatons/` or the plugin docs.
- If a change touches skill content or the skills catalog convention, edit
  `plugins/chatons/_source/skills/*.yaml` and regenerate.
- If documentation mixes the layers, prefer describing `src/cartograph/` first,
  `plugins/chatons/` second, and generated plugin artifacts third.
