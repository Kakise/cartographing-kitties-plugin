---
name: chatons-bump-version
description: Cut a SemVer release for a project with Git-derived versions when the user explicitly requests
  a tag or release.
argument-hint: '[major|minor|patch|vX.Y.Z] [--no-push] [--no-release]'
disable-model-invocation: true
allowed-tools: Read Grep
metadata:
  short-description: Prepare a tag-based release.
---

> **Hermes Agent** Run only on explicit user request.
> Use the user's input for unexpanded arguments.

Prepare a release for the current repository. Parse only the documented
version and flag values. Never interpolate unchecked input into commands.
Create tags, push or publish only within the user's explicit authorization.
For a version recommendation alone, stop after proposing a version.

## Preconditions

Before doing anything, verify these and bail with an explanation if any fail:

1. The working tree is clean (`git status --porcelain` empty).
2. The current branch is the release branch (look at `pyproject.toml` /
   `CONTRIBUTING.md` / `CLAUDE.md`; default to `main` if unspecified). Reject
   other branches unless the user passes an explicit override.
3. Local branch is up to date with `origin/<branch>` (`git fetch` then compare
   `git rev-parse HEAD` to `git rev-parse @{u}`).
4. The project uses VCS-derived versioning. Confirm one of:
   - `pyproject.toml` declares `dynamic = ["version"]` AND has either
     `[tool.uv-dynamic-versioning]`, `[tool.hatch.version] source = "vcs"`,
     or a `setuptools-scm` config.
   - `package.json` has a release-please / changesets setup.
   If none of these exist, surface that to the user and stop — this skill
   does not edit a hardcoded `version = "x.y.z"` field.

## Pick the next version

1. Read the most recent semver tag: `git tag -l "v[0-9]*" --sort=-v:refname | head -1`.
2. If `$ARGUMENTS` is `major|minor|patch`, bump from that tag using SemVer.
   If `$ARGUMENTS` is `vX.Y.Z`, use that exact version.
   Otherwise, propose a bump level based on the commits since the tag (look
   at the subjects of `git log <last-tag>..HEAD --format=%s`):
   - Any `feat!:`, `BREAKING CHANGE:`, MCP-tool removal, schema change → MAJOR
   - Any `feat:`, new language, new skill, new migration → MINOR
   - Only `fix:`, `chore:`, `docs:`, dependency bumps → PATCH
   Confirm any undecided release version with the user before tagging.

## Tag and push

```bash
git tag -a vX.Y.Z -m "vX.Y.Z — <one-line summary>"
git push origin vX.Y.Z
```

Skip the `git push` when `--no-push` is passed.

## Trigger publish (optional)

If `.github/workflows/publish.yml` (or similar) is wired to
`on: release: types: [published]`, create a GitHub release so the workflow
fires:

```bash
gh release create vX.Y.Z \
  --title "vX.Y.Z" \
  --notes "$(git log <previous-tag>..vX.Y.Z --format='- %s')"
```

Skip this step when `--no-release` or `--no-push` is passed, when publishing
is outside the request, or when `gh` is unavailable.

## Report

Print the tag, the publish-workflow URL (if any), and the resolved version
string. For uv-dynamic-versioning, also run
`uv run python -c "import importlib.metadata as m; print(m.version('<pkg>'))"`
after the tag is created so the user can verify the version resolves
correctly.

## Notes

- Never amend or move an existing release tag — cut a new patch instead.
- Force-pushing the release branch (or moving a tag with `-f`) is destructive;
  refuse unless the user explicitly asks.
