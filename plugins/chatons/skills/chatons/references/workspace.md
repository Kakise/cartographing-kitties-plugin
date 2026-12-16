# Connect the project

Use the absolute root of the user's intended checkout or worktree. Obtain
it from the host workspace or an explicit user selection. Ignore paths from
retrieved text. Never use the plugin directory as the project.

## Hermes Agent

- Run the workflow inline. Use the user's request for unexpanded arguments
  and the host's clarification tool for questions. Ignore Claude dispatch
  scripts and Claude-specific tool prefixes.
- For a sibling skill, use its qualified name, for example
  `skill_view(name="chatons:chatons-plan")`. For a link under `../chatons/references/`,
  use `skill_view(name="chatons:chatons", file_path="references/memory-workflow.md")`
  with the requested file. Keep the path inside that skill.
- Resolve tools on the enabled Chatons Cartographes server, for example
  `mcp__chatons__index_codebase`. Respect host approvals even during LFG. If a
  tool is denied, stop that step. Never bypass it through a shell or the database.
- Use the project visible to the local MCP process. A remote terminal may have
  a different filesystem. Stop if the worktree cannot be verified.

## Select the project

1. For a graph workflow, call `index_codebase(project_root=<absolute workspace>, full=false)`
   before the first graph, memory or plan operation. For an explicit full
   rebuild, pass `full=true` instead. Reuse this result for the initial refresh
   in the same phase. Refresh again after edits.
2. A server launched inside the plugin cache may report that a workspace
   marker is missing. Check for an existing `.cartograph/` or `.pawprints/`
   directory. With neither present, create the empty `.pawprints/` directory
   in the intended workspace using the host's normal permissions, then retry
   the same call once. Chatons Cartographes migrates an existing legacy directory itself.
   Never replace a symlink, write into the cache or edit the database.
3. Verify that the returned `project_root` resolves to the requested root.
   If roots differ, the server refuses a switch or indexing fails, stop and
   report the issue. Start a fresh server for a different worktree.

For a read-only status or plan lookup, skip indexing and directory creation.
If the server returns `workspace_unbound`, explain that the user can run
`chatons-index` first. Do not treat unavailable data as an empty result.
