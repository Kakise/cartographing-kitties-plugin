"""Public MCP output schemas.

The SDK derives each outputSchema from the tool's return type. The same
dictionary can represent a result, a miss or an error. Optional fields avoid
filling in absent values and let compact replies stay compact. Nested graph
objects vary with the requested response shape.
"""

from __future__ import annotations

from typing import Any, TypedDict

from cartograph.planning.state import PlanStatus, UnitState


class Reply(TypedDict, total=False):
    error: str
    message: str


class Index(Reply, total=False):
    project_root: str
    files_parsed: int
    files_deleted: int
    nodes_created: int
    edges_created: int
    errors: list[str]
    diff_available: bool
    diff_summary: dict[str, int]
    cleanable: bool


class AnnotationStatus(Reply, total=False):
    pending: int
    annotated: int
    failed: int
    stale: int
    cleanable: bool


class Budgeted(Reply, total=False):
    truncated_items: int
    budget_used: int
    budget_remaining: int
    approximation_method: str
    actual_chars: int


class Page(Budgeted, total=False):
    next_cursor: str | None


class Symbol(Budgeted, total=False):
    found: bool
    node: dict[str, Any]
    neighbors: list[dict[str, Any]]


class Batch(Page, total=False):
    found: int
    not_found: list[str]
    nodes: list[dict[str, Any]]


class FileStructure(Page, total=False):
    found: bool
    file_path: str
    nodes: list[dict[str, Any]]


class ContextSummary(Page, total=False):
    total_nodes: int
    groups: dict[str, list[dict[str, Any]]]
    edges: list[dict[str, Any]]


class Search(Page, total=False):
    count: int
    results: list[dict[str, Any]]


class Traversal(Page, total=False):
    found: bool
    count: int
    source: dict[str, Any]
    target: dict[str, Any]
    dependencies: list[dict[str, Any]]
    dependents: list[dict[str, Any]]


class Ranking(Page, total=False):
    ranked: list[dict[str, Any]]


class AnnotationBatch(Reply, total=False):
    count: int
    batch: list[dict[str, Any]]
    taxonomy: list[str]


class Submission(Reply, total=False):
    written: int
    failed: int
    skipped: int


class Stale(Reply, total=False):
    count: int
    stale_nodes: list[dict[str, Any]]


class Quality(Reply, total=False):
    count: int
    low_quality_nodes: list[dict[str, Any]]


class Requeue(Reply, total=False):
    low_quality: int
    requeued: int
    failed: int
    dry_run: bool
    nodes: list[dict[str, Any]]


class Entry(Reply, total=False):
    id: int
    box: str
    exported_to: str


class Memory(Reply, total=False):
    count: int
    entries: list[dict[str, Any]]
    truncated: bool


class Handoff(Reply, total=False):
    run_id: str
    session_id: str
    agent_name: str
    role: str
    payload: dict[str, Any]
    created_at: int
    expires_at: int


class PlanUnit(TypedDict):
    id: int
    title: str
    state: UnitState
    implemented_in: str | None


class Plan(Reply, total=False):
    ok: bool
    path: str
    status: PlanStatus
    units: list[PlanUnit]
    errors: list[str]


class Diff(Reply, total=False):
    nodes_added: list[dict[str, Any]]
    nodes_removed: list[dict[str, Any]]
    nodes_modified: list[dict[str, Any]]
    edges_added: list[dict[str, Any]]
    edges_removed: list[dict[str, Any]]
    summary: dict[str, int]


class Validation(Reply, total=False):
    passed: bool
    summary: dict[str, int]
    issues: list[dict[str, Any]]
    cleanable: bool
