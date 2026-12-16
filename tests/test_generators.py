from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import pytest
import yaml

REPO_ROOT = Path(__file__).resolve().parents[1]
SOURCE_DIR = REPO_ROOT / "plugins" / "chatons" / "_source" / "agents"
ANNOTATOR_NAMES = {"chaton-cartographe"}
MCP_PREFIX = "mcp__plugin_chatons_chatons__"
RESEARCH_REVIEW_BUILTIN_TOOL_BUDGET = {"Read", "Grep", "Glob"}
ANNOTATOR_BUILTIN_TOOL_BUDGET = {"Read"}


def _run_script(*args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, *args],
        cwd=REPO_ROOT,
        text=True,
        capture_output=True,
        check=False,
    )


def test_agent_generator_check_is_clean() -> None:
    result = _run_script("scripts/generate_agents.py", "--check")

    assert result.returncode == 0, result.stderr


def test_manifest_generator_check_is_clean() -> None:
    result = _run_script("scripts/generate_manifests.py", "--check")

    assert result.returncode == 0, result.stderr


def test_skill_generator_check_is_clean() -> None:
    result = _run_script("scripts/generate_skills.py", "--check")

    assert result.returncode == 0, result.stderr


def test_agent_sources_drive_manifest_outputs() -> None:
    source_dir = REPO_ROOT / "plugins" / "chatons" / "_source" / "agents"
    source_names = {path.stem for path in source_dir.glob("*.yaml")}
    manifest = json.loads(
        (REPO_ROOT / "plugins" / "chatons" / "agents" / "manifest.json").read_text()
    )
    manifest_names = {entry["name"] for entry in manifest["agents"]}

    assert source_names == manifest_names


def test_agent_source_schema_has_required_contract_fields() -> None:
    source_dir = REPO_ROOT / "plugins" / "chatons" / "_source" / "agents"

    for path in source_dir.glob("*.yaml"):
        data = yaml.safe_load(path.read_text())
        assert data["name"] == path.stem
        assert data["role"] in {"annotation", "research", "review"}
        assert data["claude_model"]
        assert "model" not in data
        assert data["tools"]
        # `mcp_tools` was a custom field Claude Code ignored; MCP tools now live in
        # `tools:` with the `mcp__plugin_chatons_chatons__` prefix per spec.
        assert "mcp_tools" not in data
        assert data["developer_instructions"].startswith("# ")


def test_skill_sources_drive_skill_outputs() -> None:
    source_dir = REPO_ROOT / "plugins" / "chatons" / "_source" / "skills"
    output_dir = REPO_ROOT / "plugins" / "chatons" / "skills"
    source_dirs = {
        yaml.safe_load(path.read_text())["directory"] for path in source_dir.glob("*.yaml")
    }
    output_dirs = {path.parent.name for path in output_dir.glob("*/SKILL.md")}

    assert source_dirs == output_dirs


def test_all_legacy_commands_are_discoverable_as_skills() -> None:
    plugin = REPO_ROOT / "plugins" / "chatons"
    assert not (plugin / "commands").exists()
    assert not (plugin / "_source/commands").exists()
    for name in ("chatons-index", "chatons-status", "chatons-plans", "chatons-explore"):
        skill = plugin / "skills" / name / "SKILL.md"
        metadata = yaml.safe_load(skill.read_text().split("---", 2)[1])
        assert metadata["name"] == name
        assert isinstance(metadata["allowed-tools"], str)
        assert "Bash" not in metadata["allowed-tools"]
        assert "scripts/" not in skill.read_text()


def test_explicit_workflow_entry_points_and_plan_gate() -> None:
    skills = REPO_ROOT / "plugins" / "chatons" / "skills"
    for name in ("chatons-index", "chatons-annotate", "chatons-lfg", "chatons-work", "chatons-bump-version"):
        _, frontmatter, _ = (skills / name / "SKILL.md").read_text().split("---", 2)
        assert yaml.safe_load(frontmatter)["disable-model-invocation"] is True
    lfg = (skills / "chatons-lfg" / "SKILL.md").read_text()
    assert lfg.index('plan_set_status(path, "ready")') < lfg.index("../chatons-work/SKILL.md")
    work = (skills / "chatons-work" / "SKILL.md").read_text()
    assert "plan_status(path)" in work and "`ready`" in work and "`in_progress`" in work
    assert "`approved`" not in work


def test_generated_manifest_json_parses() -> None:
    manifest_paths = [
        REPO_ROOT / "plugins" / "chatons" / ".claude-plugin" / "plugin.json",
        REPO_ROOT / "plugins" / "chatons" / ".mcp.json",
        REPO_ROOT / "plugins" / "chatons" / "agents" / "manifest.json",
    ]

    for path in manifest_paths:
        assert json.loads(path.read_text())


def test_every_claude_agent_uses_sonnet_by_default() -> None:
    for path in sorted(SOURCE_DIR.glob("*.yaml")):
        if path.name.startswith("_"):
            continue
        data = yaml.safe_load(path.read_text(encoding="utf-8"))
        assert data["claude_model"] == "sonnet"
        agent_path = SOURCE_DIR.parent.parent / "agents" / f"{path.stem}.md"
        metadata = yaml.safe_load(agent_path.read_text().split("---", 2)[1])
        assert metadata["model"] == data["claude_model"]
        assert metadata["effort"] == data["effort"] == "medium"
        assert set(metadata) <= {"model", "effort", "tools", "name", "description", "color"}


def test_tool_budgets_are_minimum_viable_per_role() -> None:
    """Framework agents only read bundle inputs and verify targeted source lines."""

    for path in sorted(SOURCE_DIR.glob("*.yaml")):
        if path.name.startswith("_"):
            continue
        data = yaml.safe_load(path.read_text(encoding="utf-8"))
        builtin_tools = {t for t in data["tools"] if not t.startswith("mcp__")}
        if data["name"] in ANNOTATOR_NAMES:
            assert builtin_tools <= ANNOTATOR_BUILTIN_TOOL_BUDGET, (
                f"{path.name}: built-in tools {builtin_tools} "
                f"exceed annotator budget {ANNOTATOR_BUILTIN_TOOL_BUDGET}"
            )
        else:
            assert builtin_tools <= RESEARCH_REVIEW_BUILTIN_TOOL_BUDGET, (
                f"{path.name}: research/review agents must not include Bash; "
                f"got built-in tools {builtin_tools}"
            )


def test_all_agents_are_mcp_free() -> None:
    """Every framework agent is MCP-free — it reads a Context Bundle, never the graph.

    The orchestrator gathers all structural intelligence via MCP and distills it into
    the bundle; agents only `Read` that bundle (plus targeted source lines). No agent —
    researcher, reviewer, or annotator — may list an `mcp__` tool.
    """

    for path in sorted(SOURCE_DIR.glob("*.yaml")):
        if path.name.startswith("_"):
            continue
        data = yaml.safe_load(path.read_text(encoding="utf-8"))
        mcp_tools = {t for t in data["tools"] if t.startswith(MCP_PREFIX)}
        assert mcp_tools == set(), (
            f"{path.name}: agents are MCP-free; remove {sorted(mcp_tools)} from tools"
        )


def test_research_and_review_agents_embed_scaling_rules() -> None:
    for path in sorted(SOURCE_DIR.glob("*.yaml")):
        if path.name.startswith("_"):
            continue
        data = yaml.safe_load(path.read_text(encoding="utf-8"))
        if data["role"] in {"research", "review"}:
            assert "## Scaling" in data["developer_instructions"], (
                f"{path.name}: research/review agent prompt must contain a `## Scaling` section"
            )
            assert data["scaling_rules"], (
                f"{path.name}: research/review agent must populate scaling_rules metadata"
            )


def test_all_agents_declare_unified_output_contract() -> None:
    for path in sorted(SOURCE_DIR.glob("*.yaml")):
        if path.name.startswith("_"):
            continue
        data = yaml.safe_load(path.read_text(encoding="utf-8"))
        contract = data["output_contract"]
        assert isinstance(contract, dict), f"{path.name}: output_contract must be a mapping"
        assert "schema" in contract, f"{path.name}: output_contract missing `schema`"
        assert "reference" in contract, f"{path.name}: output_contract missing `reference`"
        assert "agent-output-contract.md" in contract["reference"], (
            f"{path.name}: output_contract.reference must point to agent-output-contract.md"
        )


def test_all_generated_agents_use_the_workflow_envelope() -> None:
    for path in (SOURCE_DIR.parent.parent / "agents").glob("*.md"):
        prompt = path.read_text()
        assert "bundle_unreadable" in prompt
        assert "findings_or_observations" in prompt
        assert '"findings":' not in prompt


def test_agent_source_requires_claude_model_in_process(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    """Direct in-process check that agent source names Claude-only model metadata."""

    fake_source = tmp_path / "agents"
    fake_source.mkdir()
    bad_agent = {
        "name": "bad-agent",
        "description": "fixture",
        "role": "research",
        "tools": ["Read"],
        "mcp_tools": [],
        "developer_instructions": "# Bad Agent\n",
    }
    (fake_source / "bad-agent.yaml").write_text(
        yaml.safe_dump(bad_agent, sort_keys=False), encoding="utf-8"
    )

    sys.path.insert(0, str(REPO_ROOT))
    try:
        import scripts.generate_agents as gen

        monkeypatch.setattr(gen, "SOURCE_DIR", fake_source)
        with pytest.raises(ValueError, match="claude_model"):
            gen._load_agent_sources()
    finally:
        sys.path.pop(0)


def test_all_agent_colors_match_claude_code_spec() -> None:
    sys.path.insert(0, str(REPO_ROOT))
    try:
        import scripts.generate_agents as gen
    finally:
        sys.path.pop(0)

    for path in sorted(SOURCE_DIR.glob("*.yaml")):
        if path.name.startswith("_"):
            continue
        data = yaml.safe_load(path.read_text(encoding="utf-8"))
        color = data.get("color")
        if color is None:
            continue
        assert color in gen.VALID_AGENT_COLORS, (
            f"{path.name}: color `{color}` is not in the Claude Code spec set "
            f"{sorted(gen.VALID_AGENT_COLORS)}"
        )


def test_agent_color_validator_rejects_unsupported_color(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    fake_source = tmp_path / "agents"
    fake_source.mkdir()
    bad_agent = {
        "name": "bad-agent",
        "description": "fixture",
        "role": "research",
        "claude_model": "sonnet",
        "tools": ["Read"],
        "color": "magenta",
        "developer_instructions": "# Bad Agent\n",
    }
    (fake_source / "bad-agent.yaml").write_text(
        yaml.safe_dump(bad_agent, sort_keys=False), encoding="utf-8"
    )

    sys.path.insert(0, str(REPO_ROOT))
    try:
        import scripts.generate_agents as gen

        monkeypatch.setattr(gen, "SOURCE_DIR", fake_source)
        with pytest.raises(ValueError, match="color `magenta`"):
            gen._load_agent_sources()
    finally:
        sys.path.pop(0)
