from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any

import yaml


def _repo_root() -> Path:
    candidates = [Path.cwd(), Path(__file__).resolve().parents[1]]
    for candidate in candidates:
        if (candidate / "plugins" / "chatons").exists() and (candidate / "pyproject.toml").exists():
            return candidate
    return Path(__file__).resolve().parents[1]


REPO_ROOT = _repo_root()
SKILLS_ROOT = REPO_ROOT / "plugins" / "chatons" / "skills"
MAX_SKILL_LINES = 500
# Limits from https://platform.claude.com/docs/en/agents-and-tools/agent-skills/best-practices
MAX_DESCRIPTION_CHARS = 1024
MAX_WHEN_TO_USE_CHARS = 1024
# https://agentskills.io/specification — no leading, trailing or repeated hyphens.
NAME_PATTERN = re.compile(r"(?=.{1,64}$)[a-z0-9]+(?:-[a-z0-9]+)*")
# Plugin prefix Claude Code applies to MCP tools served by `plugins/chatons` for server `chatons`.
MCP_PREFIX = "mcp__plugin_chatons_chatons__"
CHATONS_MCP_TOOLS = frozenset(
    {
        "add_litter_box_entry",
        "add_treat_box_entry",
        "annotation_status",
        "batch_query_nodes",
        "find_dependencies",
        "find_dependents",
        "find_low_quality_annotations",
        "find_stale_annotations",
        "get_agent_handoff",
        "get_context_summary",
        "get_file_structure",
        "get_pending_annotations",
        "graph_diff",
        "index_codebase",
        "plan_audit",
        "plan_create",
        "plan_set_status",
        "plan_set_unit_state",
        "plan_status",
        "query_litter_box",
        "query_node",
        "query_treat_box",
        "rank_nodes",
        "requeue_low_quality_annotations",
        "search",
        "submit_annotations",
        "validate_graph",
    }
)
BUILTIN_TOOLS = frozenset({"Read", "Grep", "Glob", "Bash", "Task", "Write", "Edit", "MultiEdit"})
KNOWN_TOOLS: frozenset[str] = frozenset(
    {f"{MCP_PREFIX}{tool}" for tool in CHATONS_MCP_TOOLS} | BUILTIN_TOOLS
)

# Orchestration-script rules (spec §11). The args prologue every `*.orch.js` must carry, the
# LOC cap, and the entry self-check sentinel phase skills embed. The 7-agent roster is the
# exact set the regenerated manifest will declare once Unit 4 lands.
ORCH_ARGS_PROLOGUE = "typeof args === 'string' ? JSON.parse(args)"
MAX_ORCH_LINES = 200
ENTRY_SELF_CHECK_SENTINEL = "<!-- entry-self-check -->"
# Phase skills whose body must carry the entry self-check sentinel (spec §7, plan Unit 6).
# Keyed by skill directory name (== plugins/chatons/skills/<dir>/SKILL.md). chatons-lfg is absent
# by design (its work-gate is satisfied by its own plan phase, not a self-check); the chatons
# router is absent because the conductor enforces gates, it is not itself gated.
GATED_SELF_CHECK_SKILLS: frozenset[str] = frozenset(
    {"chatons-work", "chatons-review", "chatons-plan", "chatons-brainstorm"}
)
EXPECTED_AGENT_ROSTER: frozenset[str] = frozenset(
    {
        "chaton-libraire",
        "chaton-expert-correctness",
        "chaton-expert-testing",
        "chaton-expert-impact",
        "chaton-expert-structure",
        "chaton-expert-context",
        "chaton-cartographe",
    }
)
# Matches a `scriptPath:` or `name:` key used as a Workflow({...}) argument — i.e. appearing
# on its own object line as a key. A `name:` inside a `meta = {...}` object is FINE; this only
# fires on a `Workflow(` call argument or a top-level object key, so we scope the search to the
# region opened by `Workflow(`.
_WORKFLOW_CALL_RE = re.compile(r"Workflow\s*\(", re.MULTILINE)
_FORBIDDEN_WORKFLOW_KEY_RE = re.compile(r"(?m)^\s*(scriptPath|name)\s*:")


def check_orch_prologue(path: Path) -> list[str]:
    """Error unless the orchestration script carries the args-prologue substring."""

    text = path.read_text(encoding="utf-8")
    if ORCH_ARGS_PROLOGUE not in text:
        return [
            f"{_display_path(path)}: orchestration script missing args prologue "
            f"`{ORCH_ARGS_PROLOGUE}`"
        ]
    return []


def check_no_scriptpath(path: Path) -> list[str]:
    """Error if the script passes `scriptPath:`/`name:` as a Workflow({...}) input.

    A `name:` key inside a `meta = {...}` object (the script's own metadata) is allowed —
    only `scriptPath:`/`name:` used as a `Workflow(` call argument is rejected. We scope the
    forbidden-key scan to the brace region opened by each `Workflow(` call.
    """

    text = path.read_text(encoding="utf-8")
    errors: list[str] = []
    for call in _WORKFLOW_CALL_RE.finditer(text):
        region = _balanced_paren_region(text, call.end() - 1)
        for forbidden in _FORBIDDEN_WORKFLOW_KEY_RE.finditer(region):
            errors.append(
                f"{_display_path(path)}: `{forbidden.group(1)}:` used as a Workflow() input "
                f"is forbidden (orchestration scripts run inline via `script`)"
            )
    return errors


def _balanced_paren_region(text: str, open_paren_index: int) -> str:
    """Return the substring inside the parentheses opened at `open_paren_index`.

    Falls back to the rest of the text if the parentheses never balance.
    """

    depth = 0
    for i in range(open_paren_index, len(text)):
        char = text[i]
        if char == "(":
            depth += 1
        elif char == ")":
            depth -= 1
            if depth == 0:
                return text[open_paren_index + 1 : i]
    return text[open_paren_index + 1 :]


def check_orch_loc(path: Path, limit: int = MAX_ORCH_LINES) -> list[str]:
    """Error if the orchestration script exceeds `limit` lines."""

    line_count = len(path.read_text(encoding="utf-8").splitlines())
    if line_count > limit:
        return [f"{_display_path(path)}: {line_count} lines exceeds orchestration cap {limit}"]
    return []


def check_entry_self_check(skill_body: str, required: bool) -> list[str]:
    """Error if a self-check is required but the body lacks the sentinel marker."""

    if required and ENTRY_SELF_CHECK_SENTINEL not in skill_body:
        return [f"missing entry self-check sentinel `{ENTRY_SELF_CHECK_SENTINEL}`"]
    return []


def check_exact_roster(manifest_agent_names: list[str], expected: set[str]) -> list[str]:
    """Error unless the manifest's agent-name set exactly equals `expected`."""

    actual = set(manifest_agent_names)
    if actual == expected:
        return []
    missing = sorted(expected - actual)
    unexpected = sorted(actual - expected)
    parts: list[str] = []
    if missing:
        parts.append(f"missing {', '.join(missing)}")
    if unexpected:
        parts.append(f"unexpected {', '.join(unexpected)}")
    return [f"agent roster mismatch: {'; '.join(parts)}"]


def _parse_frontmatter(path: Path) -> tuple[dict[str, Any], str, list[str]]:
    text = path.read_text(encoding="utf-8")
    lines = text.splitlines()
    if not text.startswith("---\n"):
        raise ValueError("missing YAML frontmatter")
    end = text.find("\n---\n", 4)
    if end == -1:
        raise ValueError("frontmatter is not closed")
    data = yaml.safe_load(text[4:end]) or {}
    if not isinstance(data, dict):
        raise ValueError("frontmatter must be a mapping")
    return data, text[end + len("\n---\n") :], lines


def _normalise_allowed_tools(value: Any) -> list[str]:
    if value is None:
        return []
    if isinstance(value, str):
        return value.replace(",", " ").split()
    if isinstance(value, list) and all(isinstance(item, str) for item in value):
        return value
    raise ValueError("allowed-tools must be a space-separated string or list")


def _references(body: str) -> set[str]:
    """Collect local Markdown links and code spans pointing to bundled references."""
    paths = set(re.findall(r"\[[^\]]+\]\(([^):#\s]+)\)", body))
    paths.update(re.findall(r"`([^`\s]*references/[^\s`]+\.(?:md|js))`", body))
    return paths


def _display_path(path: Path) -> Path | str:
    try:
        return path.relative_to(REPO_ROOT)
    except ValueError:
        return path


def validate_skill(path: Path) -> list[str]:
    errors: list[str] = []
    try:
        frontmatter, body, lines = _parse_frontmatter(path)
    except (ValueError, yaml.YAMLError) as exc:
        return [f"{_display_path(path)}: {exc}"]

    display = _display_path(path)
    if len(lines) > MAX_SKILL_LINES:
        errors.append(f"{display}: {len(lines)} lines exceeds {MAX_SKILL_LINES}")

    for key in ("name", "description"):
        value = frontmatter.get(key)
        if not (isinstance(value, str) and value.strip()):
            # Catches both missing-key and empty-string ("must be non-empty" per spec).
            errors.append(f"{display}: frontmatter missing or empty `{key}`")

    name = frontmatter.get("name")
    if isinstance(name, str) and name and not NAME_PATTERN.fullmatch(name):
        errors.append(
            f"{display}: name `{name}` must match {NAME_PATTERN.pattern} "
            f"(lowercase letters, numbers, hyphens; the plugin namespace prefix is "
            f"added automatically by Claude Code)"
        )

    if name != path.parent.name:
        errors.append(f"{display}: skill name must match directory `{path.parent.name}`")
    if not body.strip():
        errors.append(f"{display}: empty skill body")

    if "compatibility" in frontmatter:
        value = frontmatter["compatibility"]
        if not isinstance(value, str) or not value.strip() or len(value.rstrip()) > 500:
            errors.append(f"{display}: compatibility must be 1–500 characters")
    metadata = frontmatter.get("metadata", {})
    if not isinstance(metadata, dict) or not all(
        isinstance(k, str) and isinstance(v, str) for k, v in metadata.items()
    ):
        errors.append(f"{display}: metadata must map strings to strings")

    # Strip YAML literal-block trailing newlines before length-checking so we measure
    # payload, not YAML serialization (a `description: |\n  …\n` block always carries
    # a trailing newline).
    description = frontmatter.get("description", "")
    if isinstance(description, str):
        payload = description.rstrip()
        if len(payload) > MAX_DESCRIPTION_CHARS:
            errors.append(
                f"{display}: description length {len(payload)} exceeds {MAX_DESCRIPTION_CHARS}"
            )

    when_to_use = frontmatter.get("when_to_use", "")
    if isinstance(when_to_use, str):
        payload = when_to_use.rstrip()
        if len(payload) > MAX_WHEN_TO_USE_CHARS:
            errors.append(
                f"{display}: when_to_use length {len(payload)} exceeds {MAX_WHEN_TO_USE_CHARS}"
            )

    if "$ARGUMENTS" in body and "argument-hint" not in frontmatter:
        errors.append(f"{display}: references $ARGUMENTS but lacks `argument-hint`")

    try:
        tools = _normalise_allowed_tools(frontmatter.get("allowed-tools"))
    except ValueError as exc:
        errors.append(f"{display}: {exc}")
        tools = []
    for tool in tools:
        if tool in CHATONS_MCP_TOOLS or (
            tool.startswith("mcp__") and not tool.startswith(MCP_PREFIX)
        ):
            errors.append(
                f"{display}: MCP tool `{tool}` must use prefix `{MCP_PREFIX}` "
                f"(plugin `chatons`, server `chatons`)"
            )
        elif tool not in KNOWN_TOOLS:
            errors.append(f"{display}: unknown allowed-tool `{tool}`")

    for reference in sorted(_references(body)):
        target = (path.parent / reference).resolve()
        if not target.is_relative_to(path.parent.parent.resolve()) or not target.exists():
            errors.append(f"{display}: missing or external reference `{reference}`")

    if not isinstance(frontmatter.get("disable-model-invocation", False), bool):
        errors.append(f"{display}: disable-model-invocation must be a boolean")
    if frontmatter.get("disable-model-invocation") is True:
        policy_file = path.parent / "agents/openai.yaml"
        try:
            policy = yaml.safe_load(policy_file.read_text(encoding="utf-8"))
            if policy["policy"]["allow_implicit_invocation"] is not False:
                raise ValueError
        except (OSError, KeyError, TypeError, ValueError, yaml.YAMLError):
            errors.append(f"{display}: require allow_implicit_invocation: false in {policy_file}")

    if path.parent.name in GATED_SELF_CHECK_SKILLS:
        errors.extend(f"{display}: {err}" for err in check_entry_self_check(body, required=True))

    return errors


def _validate_chatons_router_spawn_map() -> list[str]:
    """Enforce: every agent in agents/manifest.json appears in chatons/SKILL.md spawn map."""

    router_path = SKILLS_ROOT / "chatons" / "SKILL.md"
    manifest_path = REPO_ROOT / "plugins" / "chatons" / "agents" / "manifest.json"
    if not router_path.exists() or not manifest_path.exists():
        return []

    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    declared_names = {entry["name"] for entry in manifest["agents"]}
    body = router_path.read_text(encoding="utf-8")
    if "## Agent Spawn Map" not in body:
        return [f"{router_path.relative_to(REPO_ROOT)}: missing `## Agent Spawn Map` section"]

    missing = sorted(name for name in declared_names if f"`{name}`" not in body)
    if missing:
        return [
            f"{router_path.relative_to(REPO_ROOT)}: spawn map does not reference "
            f"{', '.join(missing)} (declared in agents/manifest.json)"
        ]
    return []


def _validate_orchestration_scripts() -> list[str]:
    """Run the safe-now orchestration-script checks against every shipped `*.orch.js`.

    Skips scripts whose basename starts with `_` (e.g. `_probe.orch.js`) — those are
    one-off probes, not production orchestration scripts.
    """

    errors: list[str] = []
    for orch_path in sorted(SKILLS_ROOT.glob("*/references/workflows/*.orch.js")):
        if orch_path.name.startswith("_"):
            continue
        errors.extend(check_orch_prologue(orch_path))
        errors.extend(check_no_scriptpath(orch_path))
        errors.extend(check_orch_loc(orch_path))
    return errors


def _manifest_agent_names() -> list[str]:
    """Return the agent names declared in agents/manifest.json (empty if absent)."""

    manifest_path = REPO_ROOT / "plugins" / "chatons" / "agents" / "manifest.json"
    if not manifest_path.exists():
        return []
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    return [entry["name"] for entry in manifest["agents"]]


def validate_all() -> list[str]:
    errors: list[str] = []
    for skill_path in sorted(SKILLS_ROOT.glob("*/SKILL.md")):
        errors.extend(validate_skill(skill_path))
    errors.extend(_validate_chatons_router_spawn_map())
    errors.extend(_validate_orchestration_scripts())
    errors.extend(check_exact_roster(_manifest_agent_names(), set(EXPECTED_AGENT_ROSTER)))
    # check_entry_self_check is wired per-skill in validate_skill() for the
    # GATED_SELF_CHECK_SKILLS set (spec §7 / plan Unit 6).
    return errors


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.parse_args(argv)

    errors = validate_all()
    if errors:
        for error in errors:
            print(error, file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
