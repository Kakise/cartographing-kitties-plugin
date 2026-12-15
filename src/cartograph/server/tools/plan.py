"""Plan-state MCP tools.

Thin ``@mcp.tool()`` wrappers over :mod:`cartograph.planning.state`. They let
an agent inspect and mutate plan documents under ``docs/plans/`` without
shelling out to the CLI. Mutating tools follow the read-hash -> parse ->
mutate -> :func:`write_plan_atomic` pattern so a concurrent edit aborts with a
:class:`PlanConflictError` instead of clobbering the file.
"""

from __future__ import annotations

import hashlib
from collections.abc import Awaitable, Callable
from datetime import date
from functools import wraps
from pathlib import Path
from typing import Any

import yaml

from cartograph.compat import is_plugin_directory, resolve_project_root
from cartograph.planning.state import (
    Plan,
    PlanConflictError,
    PlanStatus,
    Unit,
    UnitState,
    compute_rollup,
    parse_plan,
    set_plan_status,
    set_unit_state,
    validate,
    write_plan_atomic,
)
from cartograph.server import replies
from cartograph.server.main import APPEND, READ, SET_STATE, get_context, mcp


def _plan_errors[**P](
    handler: Callable[P, Awaitable[replies.Plan]],
) -> Callable[P, Awaitable[replies.Plan]]:
    """Make expected path, document and transition failures actionable to the caller."""

    @wraps(handler)
    async def guarded(*args: P.args, **kwargs: P.kwargs) -> replies.Plan:
        try:
            return await handler(*args, **kwargs)
        except (ValueError, OSError, yaml.YAMLError) as exc:
            return {"ok": False, "error": "invalid_plan", "message": str(exc)}

    return guarded


def _plan_path(path: str | Path | None = None) -> Path:
    """Constrain MCP requests, including resolved links, to the project's plan directory."""
    context = get_context()
    if context is None:
        if is_plugin_directory(resolve_project_root()):
            raise ValueError("Select the workspace with index_codebase(project_root=...) first.")
        # Direct Python calls outside an MCP lifespan retain their original file API.
        return Path(path) if path is not None else Path("docs/plans")
    base = context.root / "docs" / "plans"
    if path is None:
        if base.resolve() != base:
            raise ValueError("The plan directory must be inside the workspace.")
        return base
    target = (context.root / path).resolve()
    if target.parent != base or target.suffix != ".md":
        raise ValueError("Use a Markdown file directly under docs/plans/ in this workspace.")
    return target


def _file_hash(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _units_payload(plan: Plan) -> list[replies.PlanUnit]:
    return [
        {
            "id": unit.id,
            "title": unit.title,
            "state": unit.state,
            "implemented_in": unit.implemented_in,
        }
        for unit in plan.units
    ]


def _conflict(exc: PlanConflictError) -> replies.Plan:
    return {"ok": False, "error": "conflict", "message": str(exc)}


def _validation_failure(errors: list[str]) -> replies.Plan:
    return {"ok": False, "error": "validation", "errors": errors}


@mcp.tool(title="Create a project plan", annotations=APPEND)
@_plan_errors
async def plan_create(
    path: str, title: str, type: str, units: list[dict[str, Any]]
) -> replies.Plan:
    """Create a new plan document at *path* with *title*, *type*, and *units*.

    Use a Markdown file directly under docs/plans/ relative to the project root.
    ``units`` is a list of dicts; each needs at least an ``id`` and ``title``
    and may set ``state`` (defaults to ``pending``). Refuses to overwrite an
    existing file. Returns ``{"ok": True, "path": ..., "units": [...]}``.
    """
    target = _plan_path(path)
    if target.exists():
        return {"ok": False, "error": "exists", "message": f"{target} already exists"}

    parsed_units: list[Unit] = []
    for entry in units:
        if "id" not in entry:
            return {"ok": False, "error": "bad_unit", "message": "each unit needs an 'id'"}
        parsed_units.append(
            Unit(
                id=int(entry["id"]),
                title=str(entry.get("title", "")),
                state=entry.get("state", "pending"),
                implemented_in=entry.get("implemented_in"),
                skipped_reason=entry.get("skipped_reason"),
            )
        )

    body_lines = [f"# {title}", ""]
    for unit in parsed_units:
        body_lines.append(f"### Unit {unit.id} — {unit.title}")
        body_lines.append("")
        body_lines.append(f"**State:** {unit.state}")
        body_lines.append("")
    body = "\n".join(body_lines)

    plan = Plan(
        path=target,
        title=title,
        type=type,
        status="active",
        date=date.today().isoformat(),
        units=parsed_units,
        body=body,
    )
    if plan.units:
        plan.status = compute_rollup(plan.units)

    errors = [str(err) for err in validate(plan)]
    if errors:
        return _validation_failure(errors)

    target.parent.mkdir(parents=True, exist_ok=True)
    try:
        write_plan_atomic(target, plan, create_only=True)
    except FileExistsError:
        return {"ok": False, "error": "exists", "message": f"{target} already exists"}
    return {"ok": True, "path": str(target), "status": plan.status, "units": _units_payload(plan)}


@mcp.tool(title="Read plan progress", annotations=READ)
@_plan_errors
async def plan_status(path: str) -> replies.Plan:
    """Return the rollup status and per-unit states for the plan at *path*.

    Shape: ``{"status": <rollup>, "units": [{"id", "title", "state",
    "implemented_in"}, ...]}``.
    """
    plan = parse_plan(_plan_path(path))
    return {"status": plan.status, "units": _units_payload(plan)}


@mcp.tool(title="Update a plan unit", annotations=SET_STATE)
@_plan_errors
async def plan_set_unit_state(
    path: str,
    unit_id: int,
    state: UnitState,
    commit: str | None = None,
    reason: str | None = None,
) -> replies.Plan:
    """Set *unit_id*'s ``state`` in the plan at *path* (atomic, conflict-guarded).

    ``commit`` records ``implemented_in`` (for ``state=complete``); ``reason``
    records the skipped reason (for ``state=skipped``). Returns ``{"ok": True,
    "status": <rollup>, "units": [...]}`` or an error dict on validation
    failure / concurrent change.
    """
    target = _plan_path(path)
    expected_hash = _file_hash(target)
    plan = parse_plan(target)
    set_unit_state(plan, unit_id, state, implemented_in=commit, skipped_reason=reason)
    errors = [str(err) for err in validate(plan)]
    if errors:
        return _validation_failure(errors)
    try:
        write_plan_atomic(target, plan, expected_hash=expected_hash)
    except PlanConflictError as exc:
        return _conflict(exc)
    return {"ok": True, "status": plan.status, "units": _units_payload(plan)}


@mcp.tool(title="Update plan status", annotations=SET_STATE)
@_plan_errors
async def plan_set_status(
    path: str,
    status: PlanStatus,
    implemented_in: str | None = None,
    superseded_by: str | None = None,
    abandoned_reason: str | None = None,
) -> replies.Plan:
    """Set the plan-level ``status`` for the plan at *path* (atomic, guarded).

    Set ``ready`` to approve a pending plan before work begins.
    Pass ``implemented_in`` for ``status=complete``, ``superseded_by`` for
    ``status=superseded``, or ``abandoned_reason`` for ``status=abandoned``.
    Returns ``{"ok": True, "status": ..., "units": [...]}`` or an error dict.
    """
    target = _plan_path(path)
    expected_hash = _file_hash(target)
    plan = parse_plan(target)
    set_plan_status(
        plan,
        status,
        implemented_in=implemented_in,
        superseded_by=superseded_by,
        abandoned_reason=abandoned_reason,
    )
    errors = [str(err) for err in validate(plan)]
    if errors:
        return _validation_failure(errors)
    try:
        write_plan_atomic(target, plan, expected_hash=expected_hash)
    except PlanConflictError as exc:
        return _conflict(exc)
    return {"ok": True, "status": plan.status, "units": _units_payload(plan)}


@mcp.tool(title="Check plan consistency", annotations=READ)
@_plan_errors
async def plan_audit(path: str | None = None) -> replies.Plan:
    """Validate one plan (when *path* is given) or every plan under ``docs/plans/``.

    Returns ``{"ok": bool, "errors": [...]}`` where each error is a rendered
    ``"<path>: <message>"`` string.
    """
    if path is not None:
        plan_paths = [_plan_path(path)]
    else:
        plans_dir = _plan_path().resolve()
        plan_paths = sorted(plans_dir.glob("*.md"))

    errors: list[str] = []
    for plan_path in plan_paths:
        plan = parse_plan(_plan_path(plan_path))
        errors.extend(str(err) for err in validate(plan))
    return {"ok": not errors, "errors": errors}
