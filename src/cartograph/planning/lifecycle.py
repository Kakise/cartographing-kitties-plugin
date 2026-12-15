"""Plan states, approval checks and transitions shared by the CLI and MCP tools."""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Literal, get_args

PlanStatus = Literal[
    "draft",
    "active",
    "ready",
    "in_progress",
    "complete",
    "superseded",
    "abandoned",
]
UnitState = Literal["pending", "in_progress", "complete", "skipped"]

PLAN_STATUSES: tuple[PlanStatus, ...] = get_args(PlanStatus)
UNIT_STATES: tuple[UnitState, ...] = get_args(UnitState)


@dataclass
class Unit:
    id: int
    title: str
    state: UnitState = "pending"
    implemented_in: str | None = None
    skipped_reason: str | None = None


@dataclass
class Plan:
    path: Path
    title: str
    type: str
    status: PlanStatus
    date: str
    origin: str | None = None
    parent: str | None = None
    implemented_in: str | None = None
    superseded_by: str | None = None
    abandoned_reason: str | None = None
    verifies: list[str] = field(default_factory=list)
    aggregates: list[str] = field(default_factory=list)
    supersedes: str | None = None
    plans: list[str] = field(default_factory=list)
    units: list[Unit] = field(default_factory=list)
    extra_frontmatter: dict[str, Any] = field(default_factory=dict)
    body: str = ""


@dataclass
class ValidationError:
    path: Path
    message: str

    def __str__(self) -> str:
        return f"{self.path}: {self.message}"


def compute_rollup(units: list[Unit]) -> PlanStatus:
    if not units:
        return "active"
    states = [u.state for u in units]
    if all(s in ("complete", "skipped") for s in states) and any(s == "complete" for s in states):
        return "complete"
    if all(s == "skipped" for s in states):
        return "complete"
    if any(s in ("in_progress", "complete") for s in states):
        return "in_progress"
    return "active"


def validate(plan: Plan) -> list[ValidationError]:
    errors: list[ValidationError] = []
    if plan.status not in PLAN_STATUSES:
        errors.append(ValidationError(plan.path, f"invalid plan status: {plan.status!r}"))

    if plan.status == "complete" and not plan.implemented_in:
        errors.append(ValidationError(plan.path, "status=complete requires implemented_in"))
    if plan.status == "superseded" and not plan.superseded_by:
        errors.append(ValidationError(plan.path, "status=superseded requires superseded_by"))
    if plan.status == "abandoned" and not plan.abandoned_reason:
        errors.append(ValidationError(plan.path, "status=abandoned requires abandoned_reason"))

    seen_ids: set[int] = set()
    for unit in plan.units:
        if unit.state not in UNIT_STATES:
            errors.append(
                ValidationError(plan.path, f"unit {unit.id}: invalid state {unit.state!r}")
            )
        if unit.id in seen_ids:
            errors.append(ValidationError(plan.path, f"duplicate unit id: {unit.id}"))
        seen_ids.add(unit.id)
        if unit.state == "skipped" and not unit.skipped_reason:
            errors.append(
                ValidationError(plan.path, f"unit {unit.id}: state=skipped requires a reason")
            )

    rollup = compute_rollup(plan.units)
    if plan.status == "ready":
        if not plan.units or rollup != "active":
            errors.append(ValidationError(plan.path, "ready requires a nonempty, pending plan"))
    elif plan.status not in ("superseded", "abandoned", "draft"):
        if plan.units and plan.status != rollup:
            errors.append(
                ValidationError(
                    plan.path,
                    f"plan status={plan.status} disagrees with rollup={rollup}",
                )
            )
    return errors


def set_unit_state(
    plan: Plan,
    unit_id: int,
    state: UnitState,
    *,
    implemented_in: str | None = None,
    commit: str | None = None,
    skipped_reason: str | None = None,
) -> None:
    # ``commit`` is an alias for ``implemented_in`` matching the CLI/MCP surface
    # (``--commit`` flag / ``commit`` tool arg). ``implemented_in`` wins if both
    # are supplied so existing callers keep their behavior.
    if implemented_in is None:
        implemented_in = commit
    if state not in UNIT_STATES:
        raise ValueError(f"invalid unit state: {state!r}")
    target: Unit | None = None
    for unit in plan.units:
        if unit.id == unit_id:
            target = unit
            break
    if target is None:
        raise ValueError(f"unit {unit_id} not found in plan {plan.path}")

    target.state = state
    if state == "complete":
        if implemented_in is not None:
            target.implemented_in = implemented_in
    elif state != "skipped":
        target.implemented_in = None

    if state == "skipped":
        if skipped_reason is not None:
            target.skipped_reason = skipped_reason
    else:
        target.skipped_reason = None

    if plan.status not in ("superseded", "abandoned", "draft"):
        rollup = compute_rollup(plan.units)
        if rollup == "active" and plan.status in ("ready", "in_progress"):
            # A retry or skipping the first unit preserves approval.
            rollup = "ready"
        plan.status = rollup
        if rollup != "complete":
            plan.implemented_in = None
        elif state == "complete":
            # Never attribute the last unit to another unit's implementation.
            plan.implemented_in = target.implemented_in
        elif state == "skipped":
            plan.implemented_in = implemented_in or next(
                (
                    u.implemented_in
                    for u in reversed(plan.units)
                    if u.state == "complete" and u.implemented_in
                ),
                None,
            )


def set_plan_status(
    plan: Plan,
    status: PlanStatus,
    *,
    implemented_in: str | None = None,
    superseded_by: str | None = None,
    abandoned_reason: str | None = None,
) -> None:
    if status not in PLAN_STATUSES:
        raise ValueError(f"invalid plan status: {status!r}")
    plan.status = status
    if status == "complete":
        if implemented_in is not None:
            plan.implemented_in = implemented_in
        for unit in plan.units:
            if unit.state in ("pending", "in_progress"):
                unit.state = "complete"
                if implemented_in is not None and not unit.implemented_in:
                    unit.implemented_in = implemented_in
    else:
        plan.implemented_in = None

    if status == "superseded":
        if superseded_by is not None:
            plan.superseded_by = superseded_by
    else:
        plan.superseded_by = None

    if status == "abandoned":
        if abandoned_reason is not None:
            plan.abandoned_reason = abandoned_reason
    else:
        plan.abandoned_reason = None
