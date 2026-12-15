"""Indexing and annotation status tools."""

from __future__ import annotations

from cartograph.server import replies
from cartograph.server.main import READ, UPDATE, bind_project, get_store, mcp, set_last_diff


@mcp.tool(title="Update the project graph", annotations=UPDATE)
async def index_codebase(full: bool = False, project_root: str | None = None) -> replies.Index:
    """Trigger structural indexing of the codebase.

    Args:
        full: If True, re-index all files. If False (default), only index changed files.
        project_root: Absolute workspace path for hosts launched in the plugin cache.
            Use an existing .cartograph/ or create .pawprints/ there. A running server cannot switch roots.

    Returns the bound project root and stats about files parsed, nodes created, edges created.
    """
    try:
        context = bind_project(project_root)
    except ValueError as exc:
        return {"error": str(exc)}
    store = context.store
    root = context.root

    from cartograph.indexing import Indexer

    # Snapshot nodes and edges BEFORE indexing for diff computation.
    # For full re-index, snapshot everything; for incremental, also snapshot
    # everything (since we don't know which files will change until after).
    before_nodes = store.snapshot_nodes()
    before_edges = store.snapshot_edges()

    indexer = Indexer(root, store)
    stats = indexer.index_all() if full else indexer.index_changed()

    # Snapshot AFTER indexing and compute diff.
    after_nodes = store.snapshot_nodes()
    after_edges = store.snapshot_edges()
    diff = store.compute_diff(before_nodes, after_nodes, before_edges, after_edges)

    # Store diff for graph_diff tool to retrieve.
    set_last_diff(diff)

    return {
        "project_root": str(root),
        "files_parsed": stats.files_parsed,
        "nodes_created": stats.nodes_created,
        "edges_created": stats.edges_created,
        "files_deleted": stats.files_deleted,
        "errors": stats.errors,
        "diff_available": True,
        "cleanable": True,
        "diff_summary": {
            "nodes_added": diff["summary"]["nodes_added"],
            "nodes_removed": diff["summary"]["nodes_removed"],
            "nodes_modified": diff["summary"]["nodes_modified"],
        },
    }


@mcp.tool(title="Check annotation progress", annotations=READ)
async def annotation_status() -> replies.AnnotationStatus:
    """Check annotation progress. Returns counts of pending/annotated/failed nodes."""
    store = get_store()
    if store is None:
        return {"error": "Server not initialised"}

    counts = store.annotation_status_counts()

    return {
        "pending": counts.get("pending", 0),
        "annotated": counts.get("annotated", 0),
        "failed": counts.get("failed", 0),
        "stale": counts.get("stale", 0),
        "cleanable": True,
    }
