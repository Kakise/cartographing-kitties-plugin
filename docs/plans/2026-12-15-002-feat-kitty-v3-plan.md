---
title: Kitty V3 portable distribution and graph workflows
type: feat
status: complete
date: 2026-12-15
implemented_in: worktree/feat/kitty-v3
units:
  - id: 1
    title: Approve and resume plans in the project workspace
    state: complete
    implemented_in: worktree/feat/kitty-v3
  - id: 2
    title: Publish portable and native plugin layouts from one source
    state: complete
    implemented_in: worktree/feat/kitty-v3
  - id: 3
    title: Make all entry points discoverable skills and validate agent metadata
    state: complete
    implemented_in: worktree/feat/kitty-v3
  - id: 4
    title: Expose predictable MCP results and tool behavior
    state: complete
    implemented_in: worktree/feat/kitty-v3
  - id: 5
    title: Exercise the installed workflow and document V3 migration
    state: complete
    implemented_in: worktree/feat/kitty-v3
---
# Kitty V3 portable distribution and graph workflows

## Overview and problem

V2 exposes two marketplace entries, a duplicate explorer command, an implicit server
contract and a workflow that requests a plan state the parser rejects. V3 keeps the
graph and public tool names, and makes installation and plan execution testable
from a clean consumer project. The earlier V3 attempt is excluded by starting at 94d53df.

### Memory Context

No litter or treat entries for plugin or MCP were returned at preflight. Use the
existing generated sources, check mode, async handlers and real fixtures as the baseline.

## Research and decisions

- [Agent Plugins 1.0](https://agent-plugins.org/specification) and
  [OpenAI packaging](https://developers.openai.com/plugins/build/plugins) define root
  manifests, fixed paths and explicit transports. Preserve native marketplace IDs.
- [Claude plugins](https://code.claude.com/docs/en/plugins-reference),
  [skills](https://code.claude.com/docs/en/skills) and
  [agents](https://code.claude.com/docs/en/sub-agents) provide host extensions.
  Keep explicit actions opt-in and use [Agent Skills](https://agentskills.io/specification)
  names and descriptions.
- [MCP tools](https://modelcontextprotocol.io/specification/latest/server/tools)
  and the [Python SDK](https://py.sdk.modelcontextprotocol.io/whats-new/) inform
  deterministic discovery, predictable schemas and error reporting.
- Apply composable phases from [Superpowers](https://github.com/obra/superpowers),
  distribution across hosts from [Compound Engineering](https://github.com/EveryInc/compound-engineering-plugin)
  and reproducible workflow checks inspired by [gstack](https://github.com/garrytan/gstack).
  Keep checks local. No paid inference, unsolicited hooks, account changes or publishing.

## Requirements and implementation

R1–R5 map one to one to the following units. Units 2–4 can proceed independently
once the plan is approved. Unit 5 integrates all four.

### Unit 1 — Approve and resume plans in the project workspace

**State:** complete — implemented in worktree/feat/kitty-v3

- [x] Support ready in src/cartograph/planning/state.py and test the transition through tests/server/test_plan_tools.py. Resolve plan paths from the project root and reject escaping writes. Exercise approval, resume, completion and invalid transitions.

### Unit 2 — Publish portable and native plugin layouts from one source

**State:** complete — implemented in worktree/feat/kitty-v3

- [x] Generate root and compatibility manifests, stdio configuration and marketplace entries via scripts/generate_manifests.py and plugins/kitty/_source. Verify version 3.0.0, paths, clean package discovery, single server per client, and drift in tests/test_plugin_packaging.py and CI.

### Unit 3 — Make all entry points discoverable skills and validate agent metadata

**State:** complete — implemented in worktree/feat/kitty-v3

- [x] Use plugins/kitty/_source/skills and agents to migrate command-only entry points, remove shadowing, update tool use and model settings, and check names, triggers and explicit invocation with scripts/validate_skills.py and tests/test_skill_validator.py. Check generated output and an invalid fixture.

### Unit 4 — Expose predictable MCP results and tool behavior

**State:** complete — implemented in worktree/feat/kitty-v3

- [x] Improve src/cartograph/server/main.py and server/tools contracts. Verify tool hints, schemas, success, failure and structured details through SDK calls, tests/test_tool_contracts.py and regenerated references. Keep direct Python calls compatible.

### Unit 5 — Exercise the installed workflow and document V3 migration

**State:** complete — implemented in worktree/feat/kitty-v3

- [x] Document installation and migration in README.md and docs/migrations/v3.md. Run a real stdio client against a sample project, strict native validation where available, all generators, plan audit, pytest, and lint. Check wire errors and durable plan state.


## Impact, risks and open questions

The SDK must preserve SQLite thread affinity. Avoid a dependency on files outside
the installed package. The version of the wheel follows Git tags, so test the
local build before any release. Verify native and portable precedence with the
installed clients. No migration of existing graph data is planned.
