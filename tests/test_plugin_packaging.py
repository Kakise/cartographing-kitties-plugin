from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import yaml

REPO_ROOT = Path(__file__).resolve().parents[1]
PLUGIN_ROOT = REPO_ROOT / "plugins" / "chatons"
SKILLS_ROOT = PLUGIN_ROOT / "skills"


def test_marketplaces_install_the_same_chatons_plugin() -> None:
    codex_market = json.loads((REPO_ROOT / ".agents/plugins/marketplace.json").read_text())
    claude_market = json.loads((REPO_ROOT / ".claude-plugin/marketplace.json").read_text())
    assert codex_market["name"] == "chatons-cartographes"
    assert claude_market["name"] == "chatons-cartographes"

    codex_entry = next(p for p in codex_market["plugins"] if p["name"] == "chatons")
    claude_entry = next(p for p in claude_market["plugins"] if p["name"] == "chatons")
    assert codex_entry["policy"]["installation"] == "AVAILABLE"
    assert codex_entry["source"] == {"source": "local", "path": "./plugins/chatons"}
    assert claude_entry["source"] == codex_entry["source"]["path"]

    portable = json.loads((PLUGIN_ROOT / "plugin.json").read_text())
    codex = json.loads((PLUGIN_ROOT / ".codex-plugin/plugin.json").read_text())
    claude = json.loads((PLUGIN_ROOT / ".claude-plugin/plugin.json").read_text())
    assert portable["name"] == codex["name"] == claude["name"] == "chatons"
    assert portable["version"] == codex["version"] == claude["version"] == "4.0.0"
    assert {"pypi.org", "files.pythonhosted.org", "huggingface.co"} <= set(claude["network"]["hosts"])
    assert "network" not in portable and "network" not in codex
    assert claude_entry["description"] == portable["description"]
    assert claude_market["metadata"]["version"] == portable["version"]
    assert codex_entry["category"] == codex["interface"]["category"]
    assert PLUGIN_ROOT / codex["skills"] == SKILLS_ROOT

    # Codex reads the extension in preference to the entire compatibility overlay.
    openai = portable["extensions"]["com.openai"]
    assert openai["interface"] == codex["interface"]
    assert openai["onboardingSkill"] == codex["onboardingSkill"] == "./skills/chatons-index/SKILL.md"
    assert codex["interface"]["displayName"] == claude["displayName"]
    assert codex["interface"]["logo"] == codex["interface"]["composerIcon"] == claude["icon"]
    for path in (openai["onboardingSkill"], claude["icon"]):
        assert path.startswith("./")
        target = (PLUGIN_ROOT / path).resolve()
        assert target.is_relative_to(PLUGIN_ROOT)
        assert target.is_file()


def test_portable_and_native_discovery_use_one_stdio_server() -> None:
    schema = "https://agent-plugins.org/schemas/1.0.0"
    portable = json.loads((PLUGIN_ROOT / "plugin.json").read_text())
    assert portable["$schema"] == f"{schema}/plugin.schema.json"
    assert set(portable) <= {
        "$schema",
        "name",
        "version",
        "description",
        "author",
        "homepage",
        "repository",
        "license",
        "keywords",
        "extensions",
    }
    assert "mcpServers" not in portable["extensions"]["com.openai"]
    codex = json.loads((PLUGIN_ROOT / ".codex-plugin/plugin.json").read_text())
    claude = json.loads((PLUGIN_ROOT / ".claude-plugin/plugin.json").read_text())
    assert codex["mcpServers"] == "./.mcp.json"
    # Claude discovers .mcp.json and skills/ automatically.
    assert not {"mcpServers", "commands", "skills"}.intersection(claude)
    assert not (PLUGIN_ROOT / "commands").exists()

    native = json.loads((PLUGIN_ROOT / ".mcp.json").read_text())
    config = json.loads((PLUGIN_ROOT / "mcp.json").read_text())
    assert set(config) == {"$schema", "mcpServers"}
    assert config["$schema"] == f"{schema}/mcp.schema.json"
    assert set(native["mcpServers"]) == set(config["mcpServers"]) == {"chatons"}
    server = native["mcpServers"]["chatons"]
    assert server == {
        "type": "stdio",
        "command": "uvx",
        "args": ["--from", "chatons-cartographes>=4,<5", "chatons-cartographes"],
    }
    assert config["mcpServers"]["chatons"] == {
        **server,
        "env": {"CHATONS_PLUGIN_ROOT": "${PLUGIN_ROOT}"},
    }


def test_hermes_loads_the_portable_plugin_with_a_matching_local_policy() -> None:
    # Native manifests take precedence over portable discovery in Hermes.
    assert not any((PLUGIN_ROOT / name).exists() for name in ("plugin.yaml", "plugin.yml"))
    plugin = json.loads((PLUGIN_ROOT / "plugin.json").read_text())
    servers = json.loads((PLUGIN_ROOT / "mcp.json").read_text())["mcpServers"]
    policies = plugin["extensions"]["com.nousresearch.hermes"]["servers"]
    assert policies.keys() == servers.keys()
    assert policies["chatons"] == {"trust": "untrusted", "timeout": 300}
    assert servers["chatons"]["type"] == "stdio"
    assert servers["chatons"]["env"]["CHATONS_PLUGIN_ROOT"] == "${PLUGIN_ROOT}"


def test_hermes_direct_entries_use_scoped_references_and_explicit_consent() -> None:
    for path in SKILLS_ROOT.glob("*/SKILL.md"):
        frontmatter = _parse_skill_frontmatter(path)
        body = path.read_text().split("---\n", 2)[2]
        if "compatibility" in frontmatter:
            assert 'skill_view(name="chatons:chatons", file_path="references/workspace.md")' in body, path
        if frontmatter.get("disable-model-invocation"):
            assert "explicit user request" in body, path
    workspace = (SKILLS_ROOT / "chatons/references/workspace.md").read_text()
    assert "mcp__chatons__index_codebase" in workspace
    assert 'skill_view(name="chatons:chatons-plan")' in workspace


def test_manifest_check_rejects_marketplace_drift() -> None:
    from scripts.generate_manifests import check_outputs, render_outputs

    outputs = render_outputs()
    for path in (".claude-plugin/marketplace.json", ".agents/plugins/marketplace.json"):
        assert REPO_ROOT / path in outputs
    assert check_outputs({REPO_ROOT / ".agents/plugins/marketplace.json": "{}"}) == 1


def test_agent_manifest_declares_all_framework_agents() -> None:
    agents_dir = REPO_ROOT / "plugins" / "chatons" / "agents"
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
    agents_dir = REPO_ROOT / "plugins" / "chatons" / "agents"
    source_dir = REPO_ROOT / "plugins" / "chatons" / "_source" / "agents"
    manifest = json.loads((agents_dir / "manifest.json").read_text())

    declared_names = {entry["name"] for entry in manifest["agents"]}
    source_names = {path.stem for path in source_dir.glob("*.yaml")}

    assert declared_names == source_names


def test_agent_manifest_marks_claude_runtime() -> None:
    manifest_path = REPO_ROOT / "plugins" / "chatons" / "agents" / "manifest.json"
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
        REPO_ROOT / "plugins" / "chatons" / "skills" / "chatons" / "references" / "memory-workflow.md"
    )

    assert memory_reference.exists()
    text = memory_reference.read_text()
    assert "query_litter_box" in text
    assert "query_treat_box" in text
    assert "add_litter_box_entry" in text
    assert "add_treat_box_entry" in text


def test_workflow_skills_require_memory_preflight() -> None:
    skill_names = [
        "chatons-brainstorm",
        "chatons-plan",
        "chatons-work",
        "chatons-review",
        "chatons-lfg",
    ]

    for skill_name in skill_names:
        text = (REPO_ROOT / "plugins" / "chatons" / "skills" / skill_name / "SKILL.md").read_text()
        assert "query_litter_box" in text, skill_name
        assert "query_treat_box" in text, skill_name


def test_mutating_workflow_skills_require_memory_postflight() -> None:
    for skill_name in ["chatons-work", "chatons-review", "chatons-lfg"]:
        text = (REPO_ROOT / "plugins" / "chatons" / "skills" / skill_name / "SKILL.md").read_text()
        assert "add_litter_box_entry" in text, skill_name
        assert "add_treat_box_entry" in text, skill_name


def test_framework_agents_accept_memory_context() -> None:
    # Agents read the bundle's "Memory lessons (litter/treat)" section (the annotator
    # receives a `memory_context` batch field). Either token proves the agent body
    # acknowledges the memory the orchestrator hands it.
    agents_dir = REPO_ROOT / "plugins" / "chatons" / "agents"
    memory_tokens = ("Memory lessons", "Memory Context", "memory_context")
    for agent_path in agents_dir.glob("*.md"):
        text = agent_path.read_text()
        assert any(token in text for token in memory_tokens), agent_path.name


def test_skills_are_vendored_into_plugin() -> None:
    assert SKILLS_ROOT.exists(), (
        "plugins/chatons/skills is missing — run `uv run python scripts/generate_skills.py`"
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
        "chatons-bump-version",
        "chatons-validate-skills",
    }
)


def test_skill_frontmatter_declares_chatons_mcp_requirement() -> None:
    skill_files = sorted(SKILLS_ROOT.glob("*/SKILL.md"))
    assert skill_files, "no SKILL.md files found — run `uv run python scripts/generate_skills.py`"

    for path in skill_files:
        if path.parent.name in _UTILITY_SKILLS_WITHOUT_MCP_REQUIREMENT:
            continue
        frontmatter = _parse_skill_frontmatter(path)

        description = frontmatter.get("description")
        assert isinstance(description, str), f"{path}: description must be a string"
        compatibility = frontmatter.get("compatibility")
        assert isinstance(compatibility, str), path
        assert "Chatons Cartographes MCP server" in compatibility, path


def test_each_graph_workflow_covers_direct_workspace_startup() -> None:
    for path in SKILLS_ROOT.glob("*/SKILL.md"):
        if path.parent.name in _UTILITY_SKILLS_WITHOUT_MCP_REQUIREMENT:
            continue
        body = path.read_text().split("---\n", 2)[2]
        assert "references/workspace.md" in body, path
        if path.parent.name in {"chatons-status", "chatons-plans"}:
            assert "read-only" in body and "unbound" in body, path
