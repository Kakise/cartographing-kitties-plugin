# Reactive Tools

Generated from the MCPServer tool registry. Update the tool definitions,
then run `uv run python scripts/generate_tool_reference.py`.

## `graph_diff` — Inspect the most recent index changes

Read-only.

Return what structurally changed in the last indexing run.

Args:
    file_paths: If provided, filter diff to only these files.
    include_edges: If True (default), include edge-level diff.

Returns a dict with nodes_added, nodes_removed, nodes_modified,
edges_added, edges_removed, and a summary.

### Parameters

| Name | Required | Type | Default |
|---|---:|---|---|
| `file_paths` | no | `array \| null` | `None` |
| `include_edges` | no | `boolean` | `True` |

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
    "include_edges": {
      "default": true,
      "title": "Include Edges",
      "type": "boolean"
    }
  },
  "title": "graph_diffArguments",
  "type": "object"
}
```

### Output Schema for `graph_diff`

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
    "nodes_added": {
      "items": {
        "additionalProperties": true,
        "type": "object"
      },
      "title": "Nodes Added",
      "type": "array"
    },
    "nodes_removed": {
      "items": {
        "additionalProperties": true,
        "type": "object"
      },
      "title": "Nodes Removed",
      "type": "array"
    },
    "nodes_modified": {
      "items": {
        "additionalProperties": true,
        "type": "object"
      },
      "title": "Nodes Modified",
      "type": "array"
    },
    "edges_added": {
      "items": {
        "additionalProperties": true,
        "type": "object"
      },
      "title": "Edges Added",
      "type": "array"
    },
    "edges_removed": {
      "items": {
        "additionalProperties": true,
        "type": "object"
      },
      "title": "Edges Removed",
      "type": "array"
    },
    "summary": {
      "additionalProperties": {
        "type": "integer"
      },
      "title": "Summary",
      "type": "object"
    }
  },
  "title": "Diff",
  "type": "object"
}
```

## `validate_graph` — Check graph consistency

Read-only.

Validate graph integrity and detect stale data.

Args:
    scope: Qualified names or file paths to check. None = all
           (or last diff's changed nodes if available).
    checks: Subset of "dangling_edges", "orphan_nodes",
            "stale_annotations". None = all three.

Returns a dict with ``passed``, ``issues``, and ``summary``.

### Parameters

| Name | Required | Type | Default |
|---|---:|---|---|
| `scope` | no | `array \| null` | `None` |
| `checks` | no | `array \| null` | `None` |

### Input Schema

```json
{
  "properties": {
    "scope": {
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
      "title": "Scope"
    },
    "checks": {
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
      "title": "Checks"
    }
  },
  "title": "validate_graphArguments",
  "type": "object"
}
```

### Output Schema for `validate_graph`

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
    "passed": {
      "title": "Passed",
      "type": "boolean"
    },
    "summary": {
      "additionalProperties": {
        "type": "integer"
      },
      "title": "Summary",
      "type": "object"
    },
    "issues": {
      "items": {
        "additionalProperties": true,
        "type": "object"
      },
      "title": "Issues",
      "type": "array"
    },
    "cleanable": {
      "title": "Cleanable",
      "type": "boolean"
    }
  },
  "title": "Validation",
  "type": "object"
}
```

