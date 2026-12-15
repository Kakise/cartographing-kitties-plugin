from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import yaml

REPO_ROOT = Path(__file__).resolve().parents[1]
PLUGIN_ROOT = REPO_ROOT / "plugins" / "kitty"
SKILLS_ROOT = PLUGIN_ROOT / "skills"


def test_marketplaces_install_the_same_kitty_plugin() -> None:
    codex_market = json.loads((REPO_ROOT / ".agents/plugins/marketplace.json").read_text())
    claude_market = json.loads((REPO_ROOT / ".claude-plugin/marketplace.json").read_text())
    assert codex_market["name"] == "cartographing-kittens"
    assert claude_market["name"] == "cartographing-kitties"

    codex_entry = next(p for p in codex_market["plugins"] if p["name"] == "kitty")
    claude_entry = next(p for p in claude_market["plugins"] if p["name"] == "kitty")
    assert codex_entry["policy"]["installation"] == "AVAILABLE"
    assert codex_entry["source"] == {"source": "local", "path": "./plugins/kitty"}
    assert claude_entry["source"] == codex_entry["source"]["path"]

    codex = json.loads((PLUGIN_ROOT / ".codex-plugin/plugin.json").read_text())
    claude = json.loads((PLUGIN_ROOT / ".claude-plugin/plugin.json").read_text())
    assert codex["name"] == claude["name"] == "kitty"
    assert codex["version"] == claude["version"]
    assert PLUGIN_ROOT / codex["skills"] == SKILLS_ROOT
    assert (PLUGIN_ROOT / claude["commands"]).is_dir()
    mcp = json.loads((PLUGIN_ROOT / codex["mcpServers"]).read_text())
    assert "kitty" in mcp["mcpServers"]
    assert mcp["mcpServers"] == claude["mcpServers"]


def test_agent_manifest_declares_all_framework_agents() -> None:
    agents_dir = REPO_ROOT / "plugins" / "kitty" / "agents"
    manifest_path = agents_dir / "manifest.json"
    manifest = json.loads(manifest_path.read_text())

    declared_paths = {entry["path"] for entry in manifest["agents"]}
    declared_names = {entry["name"] for entry in manifest["agents"]}
    actual_agent_files = {
        f"./{path.name}" for path in agents_dir.glob("*.md") if path.name != "README.md"
    }
    actual_agent_names = {path.stem for path in agents_dir.glob("*.md") if path.name != "README.md"}

    assert declared_paths == actual_agent_files
    assert declared_names == actual_agent_names


def test_agent_manifest_declares_all_generated_sources() -> None:
    agents_dir = REPO_ROOT / "plugins" / "kitty" / "agents"
    source_dir = REPO_ROOT / "plugins" / "kitty" / "_source" / "agents"
    manifest = json.loads((agents_dir / "manifest.json").read_text())

    declared_names = {entry["name"] for entry in manifest["agents"]}
    source_names = {path.stem for path in source_dir.glob("*.yaml")}

    assert declared_names == source_names


def test_agent_manifest_marks_claude_runtime() -> None:
    manifest_path = REPO_ROOT / "plugins" / "kitty" / "agents" / "manifest.json"
    manifest = json.loads(manifest_path.read_text())

    for entry in manifest["agents"]:
        runtimes = entry["runtimes"]
        assert runtimes["claude_code"] == "directory-discovered"
        assert "codex" not in runtimes


def test_workflow_contract_docs_exist() -> None:
    assert (REPO_ROOT / "docs" / "architecture" / "orchestration-model.md").exists()
    assert (REPO_ROOT / "docs" / "architecture" / "repo-boundaries.md").exists()


def test_generated_harness_artifacts_are_current() -> None:
    checks = [
        ["scripts/generate_agents.py", "--check"],
        ["scripts/generate_skills.py", "--check"],
        ["scripts/generate_commands.py", "--check"],
        ["scripts/generate_manifests.py", "--check"],
        ["scripts/generate_tool_reference.py", "--check"],
        ["scripts/validate_skills.py"],
    ]

    for command in checks:
        result = subprocess.run(
            [sys.executable, *command],
            cwd=REPO_ROOT,
            text=True,
            capture_output=True,
            check=False,
        )
        assert result.returncode == 0, result.stderr


def test_memory_workflow_reference_exists() -> None:
    memory_reference = (
        REPO_ROOT / "plugins" / "kitty" / "skills" / "kitty" / "references" / "memory-workflow.md"
    )

    assert memory_reference.exists()
    text = memory_reference.read_text()
    assert "query_litter_box" in text
    assert "query_treat_box" in text
    assert "add_litter_box_entry" in text
    assert "add_treat_box_entry" in text


def test_workflow_skills_require_memory_preflight() -> None:
    skill_names = [
        "kitty-brainstorm",
        "kitty-plan",
        "kitty-work",
        "kitty-review",
        "kitty-lfg",
    ]

    for skill_name in skill_names:
        text = (REPO_ROOT / "plugins" / "kitty" / "skills" / skill_name / "SKILL.md").read_text()
        assert "query_litter_box" in text, skill_name
        assert "query_treat_box" in text, skill_name


def test_mutating_workflow_skills_require_memory_postflight() -> None:
    for skill_name in ["kitty-work", "kitty-review", "kitty-lfg"]:
        text = (REPO_ROOT / "plugins" / "kitty" / "skills" / skill_name / "SKILL.md").read_text()
        assert "add_litter_box_entry" in text, skill_name
        assert "add_treat_box_entry" in text, skill_name


def test_framework_agents_accept_memory_context() -> None:
    # Agents read the bundle's "Memory lessons (litter/treat)" section (the annotator
    # receives a `memory_context` batch field). Either token proves the agent body
    # acknowledges the memory the orchestrator hands it.
    agents_dir = REPO_ROOT / "plugins" / "kitty" / "agents"
    memory_tokens = ("Memory lessons", "Memory Context", "memory_context")
    for agent_path in agents_dir.glob("*.md"):
        text = agent_path.read_text()
        assert any(token in text for token in memory_tokens), agent_path.name


def test_skills_are_vendored_into_plugin() -> None:
    assert SKILLS_ROOT.exists(), (
        "plugins/kitty/skills is missing — run `uv run python scripts/generate_skills.py`"
    )
    skill_files = list(SKILLS_ROOT.glob("*/SKILL.md"))
    assert len(skill_files) >= 10, (
        f"expected at least 10 SKILL.md files under {SKILLS_ROOT}, found {len(skill_files)}"
    )


def _parse_skill_frontmatter(path: Path) -> dict[str, object]:
    text = path.read_text(encoding="utf-8")
    assert text.startswith("---\n"), f"{path}: missing frontmatter"
    end = text.find("\n---\n", 4)
    assert end != -1, f"{path}: frontmatter is not closed"
    data = yaml.safe_load(text[4:end]) or {}
    assert isinstance(data, dict), f"{path}: frontmatter must be a mapping"
    return data


def test_explicit_only_skills_require_explicit_invocation_in_codex() -> None:
    for path in SKILLS_ROOT.glob("*/SKILL.md"):
        if _parse_skill_frontmatter(path).get("disable-model-invocation"):
            metadata = yaml.safe_load((path.parent / "agents/openai.yaml").read_text())
            assert metadata["policy"]["allow_implicit_invocation"] is False, path


_UTILITY_SKILLS_WITHOUT_MCP_REQUIREMENT = frozenset(
    {
        "kitty-bump-version",
        "kitty-validate-skills",
    }
)


def test_skill_frontmatter_declares_kitty_mcp_requirement() -> None:
    skill_files = sorted(SKILLS_ROOT.glob("*/SKILL.md"))
    assert skill_files, "no SKILL.md files found — run `uv run python scripts/generate_skills.py`"

    for path in skill_files:
        if path.parent.name in _UTILITY_SKILLS_WITHOUT_MCP_REQUIREMENT:
            continue
        frontmatter = _parse_skill_frontmatter(path)

        description = frontmatter.get("description")
        assert isinstance(description, str), f"{path}: description must be a string"
        assert "Cartographing Kittens MCP server" in description, (
            f"{path}: description must mention `Cartographing Kittens MCP server`"
        )

        requires = frontmatter.get("requires")
        assert isinstance(requires, dict), f"{path}: requires must be a mapping"
        mcp_servers = requires.get("mcp_servers")
        assert isinstance(mcp_servers, list) and "kitty" in mcp_servers, (
            f"{path}: requires.mcp_servers must include `kitty`"
        )
