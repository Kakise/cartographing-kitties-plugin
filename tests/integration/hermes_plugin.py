"""Load Chatons Cartographes with the real Hermes portable loader in CI, without a model or user profile."""

import json
from pathlib import Path
from tempfile import TemporaryDirectory


def main() -> None:
    # Keep Hermes optional during the project's pytest doctest collection.
    from hermes_cli.agent_plugins import load_agent_plugin
    from tools.mcp.schema import mcp_prefixed_tool_name

    root = Path(__file__).resolve().parents[2] / "plugins" / "chatons"
    with TemporaryDirectory() as data:
        package = load_agent_plugin(root, Path(data))
        assert not package.diagnostics, package.diagnostics
        assert package.name == "chatons"
        expected = set((root / "skills").glob("*/SKILL.md"))
        assert len(expected) == 14
        assert {skill.skill_md for skill in package.skills} == expected
        skills = {f"{package.name}:{skill.name}": skill for skill in package.skills}
        shared_file = "references/workspace.md"
        assert (skills["chatons:chatons"].root / shared_file).is_file()
        assert shared_file in skills["chatons:chatons-index"].skill_md.read_text()
        assert set(package.mcp_servers) == {"chatons"}
        server = package.mcp_servers["chatons"]
        launch = json.loads((root / "mcp.json").read_text())["mcpServers"]["chatons"]
        assert server["command"] == "uvx" and server["args"] == launch["args"]
        assert server["trust"] == "untrusted" and server["timeout"] == 300
        assert server["cwd"] == server["env"]["CHATONS_PLUGIN_ROOT"] == str(root)
        assert mcp_prefixed_tool_name("chatons", "index_codebase") == "mcp__chatons__index_codebase"
        print(
            f"Hermes loaded {package.name} {package.version} with {len(skills)} skills and one MCP server"
        )


if __name__ == "__main__":
    main()
