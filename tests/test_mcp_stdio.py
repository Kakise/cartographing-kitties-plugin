"""Exercise a fresh installed server outside the checkout, with a real MCP client."""

import asyncio
import sys
from pathlib import Path

import pytest
from mcp import Client, StdioServerParameters


@pytest.mark.parametrize("mode", ["auto", "legacy"])
def test_workspace_workflow_over_stdio(tmp_path: Path, mode: str) -> None:
    project = tmp_path / "consumer project"
    project.mkdir()
    (project / "example.py").write_text("def greet(name):\n    return 'Hi ' + name\n")
    cache = tmp_path / "plugin"
    cache.mkdir()
    portable = mode == "auto"
    env = {"CHATONS_PLUGIN_ROOT": str(cache)} if portable else {"CLAUDE_PROJECT_DIR": str(project)}
    transport = StdioServerParameters(
        command=sys.executable,
        args=["-c", "from cartograph import main; main()"],
        cwd=cache,
        env=env,
    )

    async def exercise() -> None:
        async with Client(transport, mode=mode, read_timeout_seconds=20) as client:
            tools = (await client.list_tools()).tools
            names = [tool.name for tool in tools]
            assert len(set(names)) == len(names) == 27
            assert len((await client.list_prompts()).prompts) == 3
            assert all(t.output_schema and t.annotations and t.title for t in tools)
            assert client.instructions and "index_codebase" in client.instructions
            path = "docs/plans/feature.md"
            plan = {
                "path": path,
                "type": "feat",
                "title": "Greet",
                "units": [{"id": 1, "title": "Test"}],
            }
            if portable:
                blocked = await client.call_tool("plan_create", plan)
                assert blocked.is_error
                assert blocked.structured_content["error"] == "workspace_unbound"
                for root in (None, ".", str(project)):
                    args = {"project_root": root} if root else {}
                    assert (await client.call_tool("index_codebase", args)).is_error
                (project / ".pawprints").mkdir()
            index = await client.call_tool(
                "index_codebase", {"project_root": str(project)} if portable else {}
            )
            assert not index.is_error, index.content
            assert index.structured_content["files_parsed"] == 1
            assert Path(index.structured_content["project_root"]) == project
            assert (
                await client.call_tool("index_codebase", {"project_root": str(tmp_path)})
            ).is_error
            symbol = await client.call_tool("query_node", {"name": "greet"})
            assert symbol.structured_content["node"]["file_path"] == "example.py"
            assert not (await client.call_tool("query_node", {"name": "missing"})).is_error
            bad = await client.call_tool("search", {"query": "greet", "cursor": "broken"})
            assert bad.is_error and bad.structured_content["error"] == "invalid_cursor"
            assert not (await client.call_tool("plan_create", plan)).is_error
            assert (await client.call_tool("plan_create", plan)).is_error
            approved = await client.call_tool("plan_set_status", {"path": path, "status": "ready"})
            assert approved.structured_content["status"] == "ready"
            for state in ("in_progress", "complete"):
                result = await client.call_tool(
                    "plan_set_unit_state",
                    {"path": path, "unit_id": 1, "state": state, "commit": "abc1234"},
                )
                assert result.structured_content["status"] == state
            assert (await client.call_tool("plan_audit")).structured_content["ok"]
            assert "status: complete" in (project / path).read_text()
            assert not list(cache.iterdir())

    asyncio.run(exercise())


def test_portable_binding_preserves_legacy_workspace(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from cartograph.server.main import bind_project, lifespan, mcp

    cache = tmp_path / "cache"
    cache.mkdir()
    monkeypatch.chdir(cache)
    monkeypatch.setenv("CHATONS_PLUGIN_ROOT", str(cache))
    monkeypatch.setenv("CHATONS_PROJECT_ROOT", str(cache))
    project = tmp_path / "consumer"
    legacy = project / ".cartograph"
    legacy.mkdir(parents=True)
    (legacy / "existing").write_text("keep")

    async def exercise() -> None:
        async with lifespan(mcp):
            assert bind_project(str(project)).root == project
            assert (project / ".pawprints/existing").read_text() == "keep"
            assert not legacy.exists()
            assert not list(cache.iterdir())

    asyncio.run(exercise())
