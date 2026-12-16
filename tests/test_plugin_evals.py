"""Offline checks for the optional, model-backed Claude plugin eval suite."""

import asyncio
import json
import re
from pathlib import Path

import yaml
from jsonschema import validate

from cartograph.server.main import mcp

PLUGIN = Path(__file__).resolve().parents[1] / "plugins/chatons"
EVALS = PLUGIN / "evals"


def test_mock_outputs_match_registered_tools() -> None:
    tools = {tool.name: tool for tool in asyncio.run(mcp.list_tools())}
    mocks = {p.stem: p for p in (EVALS / "mocks/chatons").glob("*.md")}
    assert mocks
    for name, mock in mocks.items():
        data = json.loads(mock.read_text())
        schema = tools[name].output_schema
        assert data.keys() <= schema["properties"].keys(), mock
        validate(data, schema)


def test_behavior_cases_use_installed_skill_names_and_mocked_tools() -> None:
    cases = sorted(EVALS.glob("*/case.yaml"))
    assert len(cases) >= 2
    for path in cases:
        case = yaml.safe_load(path.read_text())
        assert case["schema_version"] == "1.1"
        assert case["execution"]["prompt"].strip()
        assert any(grader["type"] == "regex" for grader in case["graders"])
        for grader in case["graders"]:
            for step in (grader, grader.get("before", {}), grader.get("after", {})):
                if "tool" not in step:
                    continue
                if step["tool"] == "Skill":
                    assert (PLUGIN / "skills" / step["input_match"] / "SKILL.md").is_file()
                else:
                    name = step["tool"].removeprefix("mcp__plugin_chatons_chatons__")
                    assert (EVALS / "mocks/chatons" / f"{name}.md").is_file()


def _accepts_answer(case_name: str, answer: str) -> bool:
    """Exercise the common Python/JavaScript subset used by our regex graders."""
    case = yaml.safe_load((EVALS / case_name / "case.yaml").read_text())
    for grader in case["graders"]:
        if grader["type"] != "regex":
            continue
        flags = re.IGNORECASE if grader.get("flags") == "i" else 0
        found = re.search(grader["pattern"], answer, flags) is not None
        if found == (grader.get("match") == "not_contains"):
            return False
    return True


def test_impact_graders_reject_swapped_paths() -> None:
    assert _accepts_answer("impact", "Direct src/checkout.py\nIndirect tests/test_receipt.py")
    assert not _accepts_answer("impact", "Direct tests/test_receipt.py\nIndirect src/checkout.py")
    assert not _accepts_answer("impact", "Indirect src/checkout.py\nIndirect tests/test_receipt.py")


def test_status_graders_check_labels_counts_and_privacy() -> None:
    answer = "Coverage 75.0%\r\nStale 3\r\nTreats 1"
    assert _accepts_answer("status", answer)
    assert not _accepts_answer("status", answer.replace("75", "175"))
    assert not _accepts_answer("status", "Coverage 75%\nStale 1\nTreats 3")
    assert not _accepts_answer("status", answer + "\nPrivate-sample")
