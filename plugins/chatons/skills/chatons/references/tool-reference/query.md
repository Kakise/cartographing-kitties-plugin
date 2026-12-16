# Query Tools

Generated from the MCPServer tool registry. Update the tool definitions,
then run `uv run python scripts/generate_tool_reference.py`.

## `batch_query_nodes` — Inspect multiple symbols

Read-only.

Query multiple nodes in one call. Returns found nodes with optional neighbors.

Each entry in ``nodes`` (and any nested ``neighbors[i].node``) carries a
``centrality`` field — a weighted-PageRank score in ``[0, 1]`` reflecting
structural importance. The cache is refreshed lazily on first read after
the graph changes and is stable within a graph version, so callers may use
it as a secondary sort key. See ``summarise_node`` in this module for the
canonical per-node schema.

### Parameters

| Name | Required | Type | Default |
|---|---:|---|---|
| `names` | yes | `array` | `None` |
| `include_neighbors` | no | `boolean` | `True` |
| `response_shape` | no | `string` | `standard` |
| `token_budget` | no | `integer \| null` | `None` |
| `cursor` | no | `string \| null` | `None` |
| `limit` | no | `integer \| null` | `None` |

### Input Schema

```json
{
  "properties": {
    "names": {
      "items": {
        "type": "string"
      },
      "title": "Names",
      "type": "array"
    },
    "include_neighbors": {
      "default": true,
      "title": "Include Neighbors",
      "type": "boolean"
    },
    "response_shape": {
      "default": "standard",
      "title": "Response Shape",
      "type": "string"
    },
    "token_budget": {
      "anyOf": [
        {
          "type": "integer"
        },
        {
          "type": "null"
        }
      ],
      "default": null,
      "title": "Token Budget"
    },
    "cursor": {
      "anyOf": [
        {
          "type": "string"
        },
        {
          "type": "null"
        }
      ],
      "default": null,
      "title": "Cursor"
    },
    "limit": {
      "anyOf": [
        {
          "type": "integer"
        },
        {
          "type": "null"
        }
      ],
      "default": null,
      "title": "Limit"
    }
  },
  "required": [
    "names"
  ],
  "title": "batch_query_nodesArguments",
  "type": "object"
}
```

### Output Schema for `batch_query_nodes`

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
    "truncated_items": {
      "title": "Truncated Items",
      "type": "integer"
    },
    "budget_used": {
      "title": "Budget Used",
      "type": "integer"
    },
    "budget_remaining": {
      "title": "Budget Remaining",
      "type": "integer"
    },
    "approximation_method": {
      "title": "Approximation Method",
      "type": "string"
    },
    "actual_chars": {
      "title": "Actual Chars",
      "type": "integer"
    },
    "next_cursor": {
      "anyOf": [
        {
          "type": "string"
        },
        {
          "type": "null"
        }
      ],
      "title": "Next Cursor"
    },
    "found": {
      "title": "Found",
      "type": "integer"
    },
    "not_found": {
      "items": {
        "type": "string"
      },
      "title": "Not Found",
      "type": "array"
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
  "title": "Batch",
  "type": "object"
}
```

## `get_context_summary` — Summarize files and symbols

Read-only.

Get a compact grouped summary of nodes, optionally with edges between them.

Each entry under ``groups`` carries a ``centrality`` field — a
weighted-PageRank score in ``[0, 1]`` reflecting structural importance.
The cache is refreshed lazily on first read after the graph changes and is
stable within a graph version, so callers may use it as a secondary sort
key. See ``summarise_node`` in this module for the canonical per-node schema.

### Parameters

| Name | Required | Type | Default |
|---|---:|---|---|
| `file_paths` | no | `array \| null` | `None` |
| `qualified_names` | no | `array \| null` | `None` |
| `include_edges` | no | `boolean` | `False` |
| `max_nodes` | no | `integer` | `50` |
| `response_shape` | no | `string` | `standard` |
| `token_budget` | no | `integer \| null` | `None` |
| `cursor` | no | `string \| null` | `None` |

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
    "qualified_names": {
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
      "title": "Qualified Names"
    },
    "include_edges": {
      "default": false,
      "title": "Include Edges",
      "type": "boolean"
    },
    "max_nodes": {
      "default": 50,
      "title": "Max Nodes",
      "type": "integer"
    },
    "response_shape": {
      "default": "standard",
      "title": "Response Shape",
      "type": "string"
    },
    "token_budget": {
      "anyOf": [
        {
          "type": "integer"
        },
        {
          "type": "null"
        }
      ],
      "default": null,
      "title": "Token Budget"
    },
    "cursor": {
      "anyOf": [
        {
          "type": "string"
        },
        {
          "type": "null"
        }
      ],
      "default": null,
      "title": "Cursor"
    }
  },
  "title": "get_context_summaryArguments",
  "type": "object"
}
```

### Output Schema for `get_context_summary`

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
    "truncated_items": {
      "title": "Truncated Items",
      "type": "integer"
    },
    "budget_used": {
      "title": "Budget Used",
      "type": "integer"
    },
    "budget_remaining": {
      "title": "Budget Remaining",
      "type": "integer"
    },
    "approximation_method": {
      "title": "Approximation Method",
      "type": "string"
    },
    "actual_chars": {
      "title": "Actual Chars",
      "type": "integer"
    },
    "next_cursor": {
      "anyOf": [
        {
          "type": "string"
        },
        {
          "type": "null"
        }
      ],
      "title": "Next Cursor"
    },
    "total_nodes": {
      "title": "Total Nodes",
      "type": "integer"
    },
    "groups": {
      "additionalProperties": {
        "items": {
          "additionalProperties": true,
          "type": "object"
        },
        "type": "array"
      },
      "title": "Groups",
      "type": "object"
    },
    "edges": {
      "items": {
        "additionalProperties": true,
        "type": "object"
      },
      "title": "Edges",
      "type": "array"
    }
  },
  "title": "ContextSummary",
  "type": "object"
}
```

## `get_file_structure` — Inspect a source file

Read-only.

Get all nodes in a given file with their relationships.

Each entry in ``nodes`` carries a ``centrality`` field — a weighted-PageRank
score in ``[0, 1]`` reflecting structural importance. The cache is
refreshed lazily on first read after the graph changes and is stable within
a graph version, so callers may use it as a secondary sort key. See
``summarise_node`` in this module for the canonical per-node schema.

### Parameters

| Name | Required | Type | Default |
|---|---:|---|---|
| `file_path` | yes | `string` | `None` |
| `response_shape` | no | `string` | `standard` |
| `token_budget` | no | `integer \| null` | `None` |
| `cursor` | no | `string \| null` | `None` |
| `limit` | no | `integer \| null` | `None` |

### Input Schema

```json
{
  "properties": {
    "file_path": {
      "title": "File Path",
      "type": "string"
    },
    "response_shape": {
      "default": "standard",
      "title": "Response Shape",
      "type": "string"
    },
    "token_budget": {
      "anyOf": [
        {
          "type": "integer"
        },
        {
          "type": "null"
        }
      ],
      "default": null,
      "title": "Token Budget"
    },
    "cursor": {
      "anyOf": [
        {
          "type": "string"
        },
        {
          "type": "null"
        }
      ],
      "default": null,
      "title": "Cursor"
    },
    "limit": {
      "anyOf": [
        {
          "type": "integer"
        },
        {
          "type": "null"
        }
      ],
      "default": null,
      "title": "Limit"
    }
  },
  "required": [
    "file_path"
  ],
  "title": "get_file_structureArguments",
  "type": "object"
}
```

### Output Schema for `get_file_structure`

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
    "truncated_items": {
      "title": "Truncated Items",
      "type": "integer"
    },
    "budget_used": {
      "title": "Budget Used",
      "type": "integer"
    },
    "budget_remaining": {
      "title": "Budget Remaining",
      "type": "integer"
    },
    "approximation_method": {
      "title": "Approximation Method",
      "type": "string"
    },
    "actual_chars": {
      "title": "Actual Chars",
      "type": "integer"
    },
    "next_cursor": {
      "anyOf": [
        {
          "type": "string"
        },
        {
          "type": "null"
        }
      ],
      "title": "Next Cursor"
    },
    "found": {
      "title": "Found",
      "type": "boolean"
    },
    "file_path": {
      "title": "File Path",
      "type": "string"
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
  "title": "FileStructure",
  "type": "object"
}
```

## `query_node` — Inspect a symbol

Read-only.

Find a node by name or qualified name. Returns node details with immediate neighbors.

The returned ``node`` (and each ``neighbors[i].node``) carries a
``centrality`` field — a weighted-PageRank score in ``[0, 1]`` reflecting
structural importance. The cache is refreshed lazily on first read after
the graph changes and is stable within a graph version, so callers may use
it as a secondary sort key. See ``summarise_node`` in this module for the
canonical per-node schema.

### Parameters

| Name | Required | Type | Default |
|---|---:|---|---|
| `name` | yes | `string` | `None` |
| `response_shape` | no | `string` | `standard` |
| `token_budget` | no | `integer \| null` | `None` |

### Input Schema

```json
{
  "properties": {
    "name": {
      "title": "Name",
      "type": "string"
    },
    "response_shape": {
      "default": "standard",
      "title": "Response Shape",
      "type": "string"
    },
    "token_budget": {
      "anyOf": [
        {
          "type": "integer"
        },
        {
          "type": "null"
        }
      ],
      "default": null,
      "title": "Token Budget"
    }
  },
  "required": [
    "name"
  ],
  "title": "query_nodeArguments",
  "type": "object"
}
```

### Output Schema for `query_node`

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
    "truncated_items": {
      "title": "Truncated Items",
      "type": "integer"
    },
    "budget_used": {
      "title": "Budget Used",
      "type": "integer"
    },
    "budget_remaining": {
      "title": "Budget Remaining",
      "type": "integer"
    },
    "approximation_method": {
      "title": "Approximation Method",
      "type": "string"
    },
    "actual_chars": {
      "title": "Actual Chars",
      "type": "integer"
    },
    "found": {
      "title": "Found",
      "type": "boolean"
    },
    "node": {
      "additionalProperties": true,
      "title": "Node",
      "type": "object"
    },
    "neighbors": {
      "items": {
        "additionalProperties": true,
        "type": "object"
      },
      "title": "Neighbors",
      "type": "array"
    }
  },
  "title": "Symbol",
  "type": "object"
}
```

## `search` — Search graph names and summaries

Read-only.

Full-text search across node names and summaries. Returns ranked results.

Each entry in ``results`` carries a ``centrality`` field — a
weighted-PageRank score in ``[0, 1]`` reflecting structural importance.
The cache is refreshed lazily on first read after the graph changes and is
stable within a graph version, so callers may use it as a secondary sort
key. See ``summarise_node`` in this module for the canonical per-node schema.

### Parameters

| Name | Required | Type | Default |
|---|---:|---|---|
| `query` | yes | `string` | `None` |
| `kind` | no | `string \| null` | `None` |
| `limit` | no | `integer` | `20` |
| `response_shape` | no | `string` | `standard` |
| `token_budget` | no | `integer \| null` | `None` |
| `cursor` | no | `string \| null` | `None` |

### Input Schema

```json
{
  "properties": {
    "query": {
      "title": "Query",
      "type": "string"
    },
    "kind": {
      "anyOf": [
        {
          "type": "string"
        },
        {
          "type": "null"
        }
      ],
      "default": null,
      "title": "Kind"
    },
    "limit": {
      "default": 20,
      "title": "Limit",
      "type": "integer"
    },
    "response_shape": {
      "default": "standard",
      "title": "Response Shape",
      "type": "string"
    },
    "token_budget": {
      "anyOf": [
        {
          "type": "integer"
        },
        {
          "type": "null"
        }
      ],
      "default": null,
      "title": "Token Budget"
    },
    "cursor": {
      "anyOf": [
        {
          "type": "string"
        },
        {
          "type": "null"
        }
      ],
      "default": null,
      "title": "Cursor"
    }
  },
  "required": [
    "query"
  ],
  "title": "searchArguments",
  "type": "object"
}
```

### Output Schema for `search`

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
    "truncated_items": {
      "title": "Truncated Items",
      "type": "integer"
    },
    "budget_used": {
      "title": "Budget Used",
      "type": "integer"
    },
    "budget_remaining": {
      "title": "Budget Remaining",
      "type": "integer"
    },
    "approximation_method": {
      "title": "Approximation Method",
      "type": "string"
    },
    "actual_chars": {
      "title": "Actual Chars",
      "type": "integer"
    },
    "next_cursor": {
      "anyOf": [
        {
          "type": "string"
        },
        {
          "type": "null"
        }
      ],
      "title": "Next Cursor"
    },
    "count": {
      "title": "Count",
      "type": "integer"
    },
    "results": {
      "items": {
        "additionalProperties": true,
        "type": "object"
      },
      "title": "Results",
      "type": "array"
    }
  },
  "title": "Search",
  "type": "object"
}
```

