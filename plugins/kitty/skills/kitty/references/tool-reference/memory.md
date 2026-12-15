# Memory Tools

Generated from the MCPServer tool registry. Update the tool definitions,
then run `uv run python scripts/generate_tool_reference.py`.

## `add_litter_box_entry` — Record a pitfall

Adds new data.

Record a negative lesson in the litter box.

Use this to remember failures, anti-patterns, unsupported approaches,
regressions, and things to never do again.

Args:
    category: One of 'failure', 'anti-pattern', 'unsupported', 'regression', 'never-do'.
    description: What happened or what to avoid.
    context: Optional additional context (file paths, error messages, etc.).
    source_agent: Optional identifier of the agent recording this.

Returns:
    Dict with the new entry id, box name, and export path.

### Parameters

| Name | Required | Type | Default |
|---|---:|---|---|
| `category` | yes | `string` | `None` |
| `description` | yes | `string` | `None` |
| `context` | no | `string` | `` |
| `source_agent` | no | `string` | `` |

### Input Schema

```json
{
  "properties": {
    "category": {
      "title": "Category",
      "type": "string"
    },
    "description": {
      "title": "Description",
      "type": "string"
    },
    "context": {
      "default": "",
      "title": "Context",
      "type": "string"
    },
    "source_agent": {
      "default": "",
      "title": "Source Agent",
      "type": "string"
    }
  },
  "required": [
    "category",
    "description"
  ],
  "title": "add_litter_box_entryArguments",
  "type": "object"
}
```

### Output Schema for `add_litter_box_entry`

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
    "id": {
      "title": "Id",
      "type": "integer"
    },
    "box": {
      "title": "Box",
      "type": "string"
    },
    "exported_to": {
      "title": "Exported To",
      "type": "string"
    }
  },
  "title": "Entry",
  "type": "object"
}
```

## `add_treat_box_entry` — Record a successful approach

Adds new data.

Record a positive lesson in the treat box.

Use this to remember best practices, validated patterns, conventions,
optimizations, and things to always do.

Args:
    category: One of 'best-practice', 'validated-pattern', 'always-do', 'convention', 'optimization'.
    description: The positive pattern or practice.
    context: Optional additional context (file paths, examples, etc.).
    source_agent: Optional identifier of the agent recording this.

Returns:
    Dict with the new entry id, box name, and export path.

### Parameters

| Name | Required | Type | Default |
|---|---:|---|---|
| `category` | yes | `string` | `None` |
| `description` | yes | `string` | `None` |
| `context` | no | `string` | `` |
| `source_agent` | no | `string` | `` |

### Input Schema

```json
{
  "properties": {
    "category": {
      "title": "Category",
      "type": "string"
    },
    "description": {
      "title": "Description",
      "type": "string"
    },
    "context": {
      "default": "",
      "title": "Context",
      "type": "string"
    },
    "source_agent": {
      "default": "",
      "title": "Source Agent",
      "type": "string"
    }
  },
  "required": [
    "category",
    "description"
  ],
  "title": "add_treat_box_entryArguments",
  "type": "object"
}
```

See the [shared output schema](#output-schema-for-add_litter_box_entry).

## `get_agent_handoff` — Retrieve an agent handoff

Read-only.

Fetch a persisted agent-handoff payload by its ``run_id``.

The Python API ``cartograph.memory.stage_handoff`` stores these records.
Workflow journals and context bundles are separate. Expired records
are treated as missing.

Args:
    run_id: The identifier used when staging the record.

Returns:
    Dict with the handoff record fields, or ``{"error": ...}`` when the
    run_id is unknown or expired.

### Parameters

| Name | Required | Type | Default |
|---|---:|---|---|
| `run_id` | yes | `string` | `None` |

### Input Schema

```json
{
  "properties": {
    "run_id": {
      "title": "Run Id",
      "type": "string"
    }
  },
  "required": [
    "run_id"
  ],
  "title": "get_agent_handoffArguments",
  "type": "object"
}
```

### Output Schema for `get_agent_handoff`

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
    "run_id": {
      "title": "Run Id",
      "type": "string"
    },
    "session_id": {
      "title": "Session Id",
      "type": "string"
    },
    "agent_name": {
      "title": "Agent Name",
      "type": "string"
    },
    "role": {
      "title": "Role",
      "type": "string"
    },
    "payload": {
      "additionalProperties": true,
      "title": "Payload",
      "type": "object"
    },
    "created_at": {
      "title": "Created At",
      "type": "integer"
    },
    "expires_at": {
      "title": "Expires At",
      "type": "integer"
    }
  },
  "title": "Handoff",
  "type": "object"
}
```

## `query_litter_box` — Look up past pitfalls

Read-only.

Query negative lessons from the litter box.

Args:
    category: Optional filter — one of 'failure', 'anti-pattern', 'unsupported', 'regression', 'never-do'.
    search: Optional substring to search for in descriptions.
    limit: Maximum number of entries to return (default 50).
    token_budget: Optional approximate token budget (len/4). When set the result
        is re-ranked by ``relevance_score`` and truncated to fit; ``truncated``
        in the response is True when entries were dropped to honor the budget.

Returns:
    Dict with count, list of matching entries (each carrying ``relevance_score``),
    and a ``truncated`` flag indicating whether the budget caused truncation.

### Parameters

| Name | Required | Type | Default |
|---|---:|---|---|
| `category` | no | `string \| null` | `None` |
| `search` | no | `string \| null` | `None` |
| `limit` | no | `integer` | `50` |
| `token_budget` | no | `integer \| null` | `None` |

### Input Schema

```json
{
  "properties": {
    "category": {
      "anyOf": [
        {
          "type": "string"
        },
        {
          "type": "null"
        }
      ],
      "default": null,
      "title": "Category"
    },
    "search": {
      "anyOf": [
        {
          "type": "string"
        },
        {
          "type": "null"
        }
      ],
      "default": null,
      "title": "Search"
    },
    "limit": {
      "default": 50,
      "title": "Limit",
      "type": "integer"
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
  "title": "query_litter_boxArguments",
  "type": "object"
}
```

### Output Schema for `query_litter_box`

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
    "entries": {
      "items": {
        "additionalProperties": true,
        "type": "object"
      },
      "title": "Entries",
      "type": "array"
    },
    "truncated": {
      "title": "Truncated",
      "type": "boolean"
    }
  },
  "title": "Memory",
  "type": "object"
}
```

## `query_treat_box` — Look up successful approaches

Read-only.

Query positive lessons from the treat box.

Args:
    category: Optional filter — one of 'best-practice', 'validated-pattern', 'always-do', 'convention', 'optimization'.
    search: Optional substring to search for in descriptions.
    limit: Maximum number of entries to return (default 50).
    token_budget: Optional approximate token budget (len/4). See ``query_litter_box``.

Returns:
    Dict with count, list of matching entries (each carrying ``relevance_score``),
    and a ``truncated`` flag indicating whether the budget caused truncation.

### Parameters

| Name | Required | Type | Default |
|---|---:|---|---|
| `category` | no | `string \| null` | `None` |
| `search` | no | `string \| null` | `None` |
| `limit` | no | `integer` | `50` |
| `token_budget` | no | `integer \| null` | `None` |

### Input Schema

```json
{
  "properties": {
    "category": {
      "anyOf": [
        {
          "type": "string"
        },
        {
          "type": "null"
        }
      ],
      "default": null,
      "title": "Category"
    },
    "search": {
      "anyOf": [
        {
          "type": "string"
        },
        {
          "type": "null"
        }
      ],
      "default": null,
      "title": "Search"
    },
    "limit": {
      "default": 50,
      "title": "Limit",
      "type": "integer"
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
  "title": "query_treat_boxArguments",
  "type": "object"
}
```

See the [shared output schema](#output-schema-for-query_litter_box).

