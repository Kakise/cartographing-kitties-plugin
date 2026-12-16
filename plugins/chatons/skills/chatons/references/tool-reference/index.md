# Index Tools

Generated from the MCPServer tool registry. Update the tool definitions,
then run `uv run python scripts/generate_tool_reference.py`.

## `annotation_status` — Check annotation progress

Read-only.

Check annotation progress. Returns counts of pending/annotated/failed nodes.

### Parameters

None.

### Input Schema

```json
{
  "properties": {},
  "title": "annotation_statusArguments",
  "type": "object"
}
```

### Output Schema for `annotation_status`

```json
{
  "properties": {
    "error": {
      "title": "Error",
      "type": "string"
    },
    "message": {
      "title": "Message",
      "type": "string"
    },
    "pending": {
      "title": "Pending",
      "type": "integer"
    },
    "annotated": {
      "title": "Annotated",
      "type": "integer"
    },
    "failed": {
      "title": "Failed",
      "type": "integer"
    },
    "stale": {
      "title": "Stale",
      "type": "integer"
    },
    "cleanable": {
      "title": "Cleanable",
      "type": "boolean"
    }
  },
  "title": "AnnotationStatus",
  "type": "object"
}
```

## `index_codebase` — Update the project graph

Can replace existing data.

Trigger structural indexing of the codebase.

Args:
    full: If True, re-index all files. If False (default), only index changed files.
    project_root: Absolute workspace path for hosts launched in the plugin cache.
        Use an existing .cartograph/ or create .pawprints/ there. A running server cannot switch roots.

Returns the bound project root and stats about files parsed, nodes created, edges created.

### Parameters

| Name | Required | Type | Default |
|---|---:|---|---|
| `full` | no | `boolean` | `False` |
| `project_root` | no | `string \| null` | `None` |

### Input Schema

```json
{
  "properties": {
    "full": {
      "default": false,
      "title": "Full",
      "type": "boolean"
    },
    "project_root": {
      "anyOf": [
        {
          "type": "string"
        },
        {
          "type": "null"
        }
      ],
      "default": null,
      "title": "Project Root"
    }
  },
  "title": "index_codebaseArguments",
  "type": "object"
}
```

### Output Schema for `index_codebase`

```json
{
  "properties": {
    "error": {
      "title": "Error",
      "type": "string"
    },
    "message": {
      "title": "Message",
      "type": "string"
    },
    "project_root": {
      "title": "Project Root",
      "type": "string"
    },
    "files_parsed": {
      "title": "Files Parsed",
      "type": "integer"
    },
    "files_deleted": {
      "title": "Files Deleted",
      "type": "integer"
    },
    "nodes_created": {
      "title": "Nodes Created",
      "type": "integer"
    },
    "edges_created": {
      "title": "Edges Created",
      "type": "integer"
    },
    "errors": {
      "items": {
        "type": "string"
      },
      "title": "Errors",
      "type": "array"
    },
    "diff_available": {
      "title": "Diff Available",
      "type": "boolean"
    },
    "diff_summary": {
      "additionalProperties": {
        "type": "integer"
      },
      "title": "Diff Summary",
      "type": "object"
    },
    "cleanable": {
      "title": "Cleanable",
      "type": "boolean"
    }
  },
  "title": "Index",
  "type": "object"
}
```

