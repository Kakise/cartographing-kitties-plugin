# Annotate Tools

Generated from the MCPServer tool registry. Update the tool definitions,
then run `uv run python scripts/generate_tool_reference.py`.

## `find_low_quality_annotations` — Check annotation quality

Read-only.

Find annotated nodes with placeholder or generic annotation quality.

Args:
    limit: Maximum number of annotated nodes to inspect (default 100).

Returns:
    Dict with count and low-quality node summaries including reasons.

### Parameters

| Name | Required | Type | Default |
|---|---:|---|---|
| `limit` | no | `integer` | `100` |

### Input Schema

```json
{
  "properties": {
    "limit": {
      "default": 100,
      "title": "Limit",
      "type": "integer"
    }
  },
  "title": "find_low_quality_annotationsArguments",
  "type": "object"
}
```

### Output Schema for `find_low_quality_annotations`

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
    "count": {
      "title": "Count",
      "type": "integer"
    },
    "low_quality_nodes": {
      "items": {
        "additionalProperties": true,
        "type": "object"
      },
      "title": "Low Quality Nodes",
      "type": "array"
    }
  },
  "title": "Quality",
  "type": "object"
}
```

## `find_stale_annotations` — Find outdated annotations

Read-only.

Find nodes whose code changed since they were annotated.

A node is stale when its content_hash (set by the indexer) differs from
its annotated_content_hash (set when annotations were written). Pre-migration
annotated nodes with no annotated_content_hash are also considered stale.

Args:
    file_paths: Optional list of file paths to restrict the search to.
    limit: Maximum number of stale nodes to return (default 50).

Returns:
    Dict with count and list of stale node summaries.

### Parameters

| Name | Required | Type | Default |
|---|---:|---|---|
| `file_paths` | no | `array \| null` | `None` |
| `limit` | no | `integer` | `50` |

### Input Schema

```json
{
  "properties": {
    "file_paths": {
      "anyOf": [
        {
          "items": {
            "type": "string"
          },
          "type": "array"
        },
        {
          "type": "null"
        }
      ],
      "default": null,
      "title": "File Paths"
    },
    "limit": {
      "default": 50,
      "title": "Limit",
      "type": "integer"
    }
  },
  "title": "find_stale_annotationsArguments",
  "type": "object"
}
```

### Output Schema for `find_stale_annotations`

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
    "count": {
      "title": "Count",
      "type": "integer"
    },
    "stale_nodes": {
      "items": {
        "additionalProperties": true,
        "type": "object"
      },
      "title": "Stale Nodes",
      "type": "array"
    }
  },
  "title": "Stale",
  "type": "object"
}
```

## `get_pending_annotations` — Read source awaiting annotation

Read-only.

Get pending nodes with full context for annotation.

Returns a batch of nodes with their source code, metadata, and neighbor
context so the host agent can generate summaries and tags.

Args:
    batch_size: Maximum number of nodes to return (default 10, max 100).
    retry_failed: If True, also include nodes with annotation_status='failed'.

Returns:
    Dict with batch of node contexts, the seed taxonomy, and count.

### Parameters

| Name | Required | Type | Default |
|---|---:|---|---|
| `batch_size` | no | `integer` | `10` |
| `retry_failed` | no | `boolean` | `False` |

### Input Schema

```json
{
  "properties": {
    "batch_size": {
      "default": 10,
      "title": "Batch Size",
      "type": "integer"
    },
    "retry_failed": {
      "default": false,
      "title": "Retry Failed",
      "type": "boolean"
    }
  },
  "title": "get_pending_annotationsArguments",
  "type": "object"
}
```

### Output Schema for `get_pending_annotations`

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
    "count": {
      "title": "Count",
      "type": "integer"
    },
    "batch": {
      "items": {
        "additionalProperties": true,
        "type": "object"
      },
      "title": "Batch",
      "type": "array"
    },
    "taxonomy": {
      "items": {
        "type": "string"
      },
      "title": "Taxonomy",
      "type": "array"
    }
  },
  "title": "AnnotationBatch",
  "type": "object"
}
```

## `requeue_low_quality_annotations` — Requeue weak annotations

Can replace existing data.

Requeue low-quality annotations so the next annotation pass rewrites them.

Args:
    dry_run: If True, report what would be requeued without mutating the DB.
    limit: Maximum number of annotated nodes to inspect (default 100).

Returns:
    Dict with low-quality, requeued, failed, and dry-run counts.

### Parameters

| Name | Required | Type | Default |
|---|---:|---|---|
| `dry_run` | no | `boolean` | `True` |
| `limit` | no | `integer` | `100` |

### Input Schema

```json
{
  "properties": {
    "dry_run": {
      "default": true,
      "title": "Dry Run",
      "type": "boolean"
    },
    "limit": {
      "default": 100,
      "title": "Limit",
      "type": "integer"
    }
  },
  "title": "requeue_low_quality_annotationsArguments",
  "type": "object"
}
```

### Output Schema for `requeue_low_quality_annotations`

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
    "low_quality": {
      "title": "Low Quality",
      "type": "integer"
    },
    "requeued": {
      "title": "Requeued",
      "type": "integer"
    },
    "failed": {
      "title": "Failed",
      "type": "integer"
    },
    "dry_run": {
      "title": "Dry Run",
      "type": "boolean"
    },
    "nodes": {
      "items": {
        "additionalProperties": true,
        "type": "object"
      },
      "title": "Nodes",
      "type": "array"
    }
  },
  "title": "Requeue",
  "type": "object"
}
```

## `submit_annotations` — Save annotations

Can replace existing data.

Submit annotation results for pending nodes.

Each annotation dict should have:
    - qualified_name (str): identifies the node
    - summary (str): one-sentence summary
    - tags (list[str]): suggested tags
    - role (str): short role description
    - failed (bool, optional): set True to mark as failed

Args:
    annotations: List of annotation result dicts.

Returns:
    Dict with written, failed, and skipped counts.

### Parameters

| Name | Required | Type | Default |
|---|---:|---|---|
| `annotations` | yes | `array` | `None` |

### Input Schema

```json
{
  "properties": {
    "annotations": {
      "items": {},
      "title": "Annotations",
      "type": "array"
    }
  },
  "required": [
    "annotations"
  ],
  "title": "submit_annotationsArguments",
  "type": "object"
}
```

### Output Schema for `submit_annotations`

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
    "written": {
      "title": "Written",
      "type": "integer"
    },
    "failed": {
      "title": "Failed",
      "type": "integer"
    },
    "skipped": {
      "title": "Skipped",
      "type": "integer"
    }
  },
  "title": "Submission",
  "type": "object"
}
```

