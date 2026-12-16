# Analysis Tools

Generated from the MCPServer tool registry. Update the tool definitions,
then run `uv run python scripts/generate_tool_reference.py`.

## `find_dependencies` — Trace upstream dependencies

Read-only.

Find transitive dependencies of a node. Returns nodes this depends on.

### Parameters

| Name | Required | Type | Default |
|---|---:|---|---|
| `name` | yes | `string` | `None` |
| `edge_kinds` | no | `array \| null` | `None` |
| `max_depth` | no | `integer` | `5` |
| `response_shape` | no | `string` | `standard` |
| `token_budget` | no | `integer \| null` | `None` |
| `cursor` | no | `string \| null` | `None` |
| `limit` | no | `integer \| null` | `None` |

### Input Schema

```json
{
  "properties": {
    "name": {
      "title": "Name",
      "type": "string"
    },
    "edge_kinds": {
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
      "title": "Edge Kinds"
    },
    "max_depth": {
      "default": 5,
      "title": "Max Depth",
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
    "name"
  ],
  "title": "find_dependenciesArguments",
  "type": "object"
}
```

### Output Schema for `find_dependencies`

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
    "count": {
      "title": "Count",
      "type": "integer"
    },
    "source": {
      "additionalProperties": true,
      "title": "Source",
      "type": "object"
    },
    "target": {
      "additionalProperties": true,
      "title": "Target",
      "type": "object"
    },
    "dependencies": {
      "items": {
        "additionalProperties": true,
        "type": "object"
      },
      "title": "Dependencies",
      "type": "array"
    },
    "dependents": {
      "items": {
        "additionalProperties": true,
        "type": "object"
      },
      "title": "Dependents",
      "type": "array"
    }
  },
  "title": "Traversal",
  "type": "object"
}
```

## `find_dependents` — Find affected dependents

Read-only.

Find what depends on a node (impact analysis). Returns nodes that depend on this.

### Parameters

| Name | Required | Type | Default |
|---|---:|---|---|
| `name` | yes | `string` | `None` |
| `edge_kinds` | no | `array \| null` | `None` |
| `max_depth` | no | `integer` | `5` |
| `response_shape` | no | `string` | `standard` |
| `token_budget` | no | `integer \| null` | `None` |
| `cursor` | no | `string \| null` | `None` |
| `limit` | no | `integer \| null` | `None` |

### Input Schema

```json
{
  "properties": {
    "name": {
      "title": "Name",
      "type": "string"
    },
    "edge_kinds": {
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
      "title": "Edge Kinds"
    },
    "max_depth": {
      "default": 5,
      "title": "Max Depth",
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
    "name"
  ],
  "title": "find_dependentsArguments",
  "type": "object"
}
```

See the [shared output schema](#output-schema-for-find_dependencies).

## `rank_nodes` — Rank symbols by importance

Read-only.

Rank nodes by importance (in-degree or transitive dependents).

Parameters
----------
scope : list[str] | None
    Optional list of file paths or qualified names to restrict the ranking.
kind : str | None
    Filter to a specific node kind (e.g. "class", "function").
limit : int
    Maximum number of results to return.
algorithm : str
    "in_degree" (default) for direct edge count, or "transitive" for
    recursive reverse-dependency count.

Each entry in ``ranked`` carries a ``centrality`` field — a weighted-PageRank
score in ``[0, 1]`` reflecting structural importance, distinct from the
chosen ``algorithm`` score. The cache is refreshed lazily on first read
after the graph changes and is stable within a graph version, so callers
may use it as a secondary sort key. See ``summarise_node`` in
``src/cartograph/server/tools/query.py`` for the canonical per-node schema.

### Parameters

| Name | Required | Type | Default |
|---|---:|---|---|
| `scope` | no | `array \| null` | `None` |
| `kind` | no | `string \| null` | `None` |
| `limit` | no | `integer` | `20` |
| `algorithm` | no | `string` | `in_degree` |
| `response_shape` | no | `string` | `standard` |
| `token_budget` | no | `integer \| null` | `None` |
| `cursor` | no | `string \| null` | `None` |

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
    "algorithm": {
      "default": "in_degree",
      "title": "Algorithm",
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
    }
  },
  "title": "rank_nodesArguments",
  "type": "object"
}
```

### Output Schema for `rank_nodes`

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
    "ranked": {
      "items": {
        "additionalProperties": true,
        "type": "object"
      },
      "title": "Ranked",
      "type": "array"
    }
  },
  "title": "Ranking",
  "type": "object"
}
```

