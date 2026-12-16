from __future__ import annotations

import subprocess
import sys
from pathlib import Path

import pytest

import scripts.validate_skills as validate_skills

REPO_ROOT = Path(__file__).resolve().parents[1]


def _write_skill(directory: Path, frontmatter: str, body: str = "Body.\n") -> Path:
    directory.mkdir(parents=True, exist_ok=True)
    skill_path = directory / "SKILL.md"
    skill_path.write_text(f"---\n{frontmatter.strip()}\n---\n\n{body}", encoding="utf-8")
    return skill_path


def test_skill_validator_script_is_clean() -> None:
    result = subprocess.run(
        [sys.executable, "scripts/validate_skills.py"],
        cwd=REPO_ROOT,
        text=True,
        capture_output=True,
        check=False,
    )

    assert result.returncode == 0, result.stderr


def test_all_skill_spines_fit_line_budget() -> None:
    for skill_path in sorted((REPO_ROOT / "plugins" / "chatons" / "skills").glob("*/SKILL.md")):
        line_count = len(skill_path.read_text().splitlines())
        assert line_count <= validate_skills.MAX_SKILL_LINES, skill_path


def test_validates_name_format_rejects_colon(tmp_path: Path) -> None:
    skill_path = _write_skill(
        tmp_path / "chatons-plan",
        "name: chatons:plan\ndescription: example\n",
    )
    errors = validate_skills.validate_skill(skill_path)
    assert any("must match" in err for err in errors), errors


def test_validates_name_format_accepts_lowercase_hyphens(tmp_path: Path) -> None:
    skill_path = _write_skill(
        tmp_path / "chatons-plan",
        "name: chatons-plan\ndescription: example\n",
    )
    errors = validate_skills.validate_skill(skill_path)
    assert not any("must match" in err for err in errors), errors


def test_validates_description_length(tmp_path: Path) -> None:
    long_description = "x" * (validate_skills.MAX_DESCRIPTION_CHARS + 10)
    skill_path = _write_skill(
        tmp_path / "chatons-plan",
        f"name: chatons-plan\ndescription: {long_description}\n",
    )
    errors = validate_skills.validate_skill(skill_path)
    assert any("description length" in err for err in errors), errors


def test_validates_when_to_use_length(tmp_path: Path) -> None:
    long_text = "y" * (validate_skills.MAX_WHEN_TO_USE_CHARS + 10)
    skill_path = _write_skill(
        tmp_path / "chatons-plan",
        f"name: chatons-plan\ndescription: ok\nwhen_to_use: {long_text}\n",
    )
    errors = validate_skills.validate_skill(skill_path)
    assert any("when_to_use length" in err for err in errors), errors


def test_validates_mcp_prefix_rejects_wrong_prefix(tmp_path: Path) -> None:
    skill_path = _write_skill(
        tmp_path / "chatons-plan",
        "name: chatons-plan\ndescription: ok\nallowed-tools:\n- mcp__chatons__query_node\n",
    )
    errors = validate_skills.validate_skill(skill_path)
    assert any("must use prefix" in err for err in errors), errors


def test_validates_mcp_prefix_accepts_correct_prefix(tmp_path: Path) -> None:
    skill_path = _write_skill(
        tmp_path / "chatons-plan",
        (
            "name: chatons-plan\ndescription: ok\nallowed-tools:\n"
            "- mcp__plugin_chatons_chatons__query_node\n"
        ),
    )
    errors = validate_skills.validate_skill(skill_path)
    assert not any("must use prefix" in err for err in errors), errors


def test_validates_description_empty_string_rejected(tmp_path: Path) -> None:
    skill_path = _write_skill(
        tmp_path / "chatons-plan",
        "name: chatons-plan\ndescription: ''\n",
    )
    errors = validate_skills.validate_skill(skill_path)
    assert any("missing or empty `description`" in err for err in errors), errors


def test_validates_description_trailing_newline_stripped(tmp_path: Path) -> None:
    """Descriptions written with `|` literal blocks get a trailing newline from PyYAML.
    The length check must compare payload, not serialization, so a description of
    exactly MAX_DESCRIPTION_CHARS bytes followed by a newline must still pass.
    """
    payload = "x" * validate_skills.MAX_DESCRIPTION_CHARS
    skill_path = _write_skill(
        tmp_path / "chatons-plan",
        f"name: chatons-plan\ndescription: |\n  {payload}\n",
    )
    errors = validate_skills.validate_skill(skill_path)
    assert not any("description length" in err for err in errors), errors


@pytest.mark.parametrize("name", ["-bad", "bad-", "a--b", "Bad", "a" * 65, "wrong-name"])
def test_skill_name_must_match_directory_and_spec(tmp_path: Path, name: str) -> None:
    directory = "right-name" if name == "wrong-name" else name
    skill = _write_skill(tmp_path / directory, f"name: {name}\ndescription: Check code")
    assert any("must match" in error for error in validate_skills.validate_skill(skill))


def test_portable_frontmatter(tmp_path: Path) -> None:
    name = "a" * 64
    skill = _write_skill(
        tmp_path / name,
        f"name: {name}\ndescription: Check code\ncompatibility: {'x' * 500}\n"
        "metadata: {version: '3'}\nallowed-tools: Read Grep mcp__plugin_chatons_chatons__search",
    )
    assert validate_skills.validate_skill(skill) == []


@pytest.mark.parametrize(
    ("field", "issue"),
    [
        ("compatibility: " + "x" * 501, "compatibility"),
        ("metadata: {version: 3}", "metadata"),
        ("disable-model-invocation: true", "allow_implicit_invocation"),
        ("allowed-tools: query_node", "must use prefix"),
        ("allowed-tools: {Read: true}", "allowed-tools"),
        ("description: [", "while parsing"),
    ],
)
def test_invalid_metadata_reports_errors(tmp_path: Path, field: str, issue: str) -> None:
    skill = _write_skill(tmp_path / "example", f"name: example\ndescription: Check code\n{field}")
    assert any(issue in error for error in validate_skills.validate_skill(skill))


def test_local_links_resolve_from_installed_skill(tmp_path: Path) -> None:
    skill = _write_skill(
        tmp_path / "skills/one",
        "name: one\ndescription: Check code",
        "[two](../two/SKILL.md) [missing](../two/references/task.js) [outside](../../secret.md)",
    )
    _write_skill(tmp_path / "skills/two", "name: two\ndescription: Another skill")
    (tmp_path / "secret.md").touch()
    errors = validate_skills.validate_skill(skill)
    assert len(errors) == 2
    assert any("task.js" in error for error in errors)
    assert any("secret.md" in error for error in errors)
