# New Tool: explain_index

## Overview

The `explain_index` tool provides a user-friendly explanation of the code index status with clear instructions on how to reindex. This is the **recommended tool for users** to understand their index status and learn how to maintain it.

## Why We Added This Tool

While `get_index_status` provides technical details, users often need:
1. **Plain language explanation** of what the index is and its current state
2. **Clear instructions** on how to reindex if needed
3. **Context about when to use** different reindexing options
4. **Time-based information** like "indexed 2 hours ago" instead of timestamps

## Usage

```python
explain_index(repository="owner/repo")
```

## Access Control

- **Viewer** ✅
- **Developer** ✅
- **Admin** ✅

All roles can view index explanations.

## Example Outputs

### Case 1: Repository Not Indexed Yet

```json
{
  "repository": "aviciot/mcp_db_performance",
  "summary": "📭 Repository 'aviciot/mcp_db_performance' has NOT been indexed yet.\n\nThe code index is a knowledge base that allows MacGyver to:\n  • Search for functions and classes\n  • Read source code\n  • Understand code structure\n  • Analyze bugs intelligently\n\nYou need to build the index first before using search and analysis tools.",

  "how_to_reindex": {
    "first_time_indexing": {
      "tool": "index_repository",
      "command": "index_repository(repository=\"aviciot/mcp_db_performance\")",
      "description": "Build the index for the first time (takes 30-60 seconds)",
      "cost": "$0 (no LLM tokens used)",
      "what_it_does": [
        "Clones repository from GitHub",
        "Parses all Python files using AST",
        "Extracts functions, classes, imports",
        "Builds 5-layer knowledge base",
        "Stores in PostgreSQL as JSONB"
      ]
    }
  },

  "available_operations": [
    "index_repository - Build index for first time"
  ]
}
```

### Case 2: Repository Indexed and Up to Date

```json
{
  "repository": "aviciot/mcp_db_performance",
  "summary": "✅ Repository 'aviciot/mcp_db_performance' is INDEXED and UP TO DATE.\n\nThe index is current with the latest commit (9c2b37a3).",

  "details": {
    "last_indexed": "2026-01-22 09:15:44 (2 hours ago)",
    "indexed_commit": "9c2b37a3",
    "latest_commit": "9c2b37a3",
    "commits_behind": 0,
    "statistics": {
      "files": 53,
      "functions": 199,
      "index_size": "267.5 KB"
    },
    "status": "Up to date - no reindexing needed"
  },

  "how_to_reindex": {
    "force_rebuild": {
      "tool": "index_repository",
      "command": "index_repository(repository=\"aviciot/mcp_db_performance\", force=true)",
      "description": "Force complete rebuild (takes 30-60 seconds)",
      "when_to_use": "Use if index seems corrupted or you want to rebuild from scratch"
    },
    "incremental_update": {
      "tool": "refresh_index",
      "command": "refresh_index(repository=\"aviciot/mcp_db_performance\")",
      "description": "Quick update with latest changes (currently does full rebuild)",
      "when_to_use": "Use to update to latest GitHub commit (faster in future versions)"
    }
  },

  "available_operations": [
    "search_code_index - Search for functions/classes",
    "read_code - Read source code with context",
    "refresh_index - Update to latest commit",
    "index_repository (force=true) - Force rebuild"
  ]
}
```

### Case 3: Repository Indexed but Stale

```json
{
  "repository": "aviciot/mcp_db_performance",
  "summary": "⚠️  Repository 'aviciot/mcp_db_performance' is indexed but STALE.\n\nYour index is 5 commits behind the latest GitHub commit.\n\nRecommendation: Run refresh_index to update with latest changes.",

  "details": {
    "last_indexed": "2026-01-21 15:30:22 (1 day ago)",
    "indexed_commit": "a1b2c3d4",
    "latest_commit": "9c2b37a3",
    "commits_behind": 5,
    "statistics": {
      "files": 53,
      "functions": 199,
      "index_size": "267.5 KB"
    },
    "status": "Out of date - missing 5 recent commit(s)"
  },

  "how_to_reindex": {
    "recommended_update": {
      "tool": "refresh_index",
      "command": "refresh_index(repository=\"aviciot/mcp_db_performance\")",
      "description": "Update to latest commit (recommended)",
      "priority": "HIGH"
    },
    "force_rebuild": {
      "tool": "index_repository",
      "command": "index_repository(repository=\"aviciot/mcp_db_performance\", force=true)",
      "description": "Force complete rebuild (use if refresh fails)",
      "priority": "LOW"
    }
  },

  "available_operations": [
    "refresh_index - Update to latest commit (RECOMMENDED)",
    "search_code_index - Search (may show outdated code)",
    "read_code - Read source (always gets latest from GitHub)",
    "index_repository (force=true) - Force rebuild"
  ]
}
```

## How to Reindex

The tool provides two main reindexing options:

### Option 1: Force Rebuild (Complete Rebuild)

**When to use:**
- Index seems corrupted
- You want to rebuild from scratch
- First time indexing

**Command:**
```python
index_repository(repository="owner/repo", force=true)
```

**What it does:**
1. Clones repository from GitHub
2. Parses all Python files using AST
3. Extracts functions, classes, imports
4. Builds 5-layer knowledge base
5. Stores in PostgreSQL as JSONB

**Time:** 30-60 seconds for typical repos
**Cost:** $0 (no LLM tokens used)

### Option 2: Refresh Index (Incremental Update)

**When to use:**
- Index is stale (behind latest commit)
- Want to update to latest changes
- Regular maintenance

**Command:**
```python
refresh_index(repository="owner/repo")
```

**What it does:**
- Updates index with latest GitHub commit
- Currently does full rebuild (incremental coming in future)
- Faster than force rebuild in future versions

**Time:** Currently same as full rebuild (2-5 seconds planned)
**Cost:** $0 (no LLM tokens used)

## Comparison with get_index_status

| Feature | explain_index | get_index_status |
|---------|--------------|------------------|
| **Audience** | End users | Developers/Technical |
| **Output** | Plain language | Technical details |
| **Instructions** | Yes (with examples) | No |
| **Time format** | "2 hours ago" | ISO timestamp |
| **Recommendations** | Contextualized | Brief |
| **Use case** | Understanding status | Programmatic checks |

**Recommendation:** Use `explain_index` for interactive user queries, use `get_index_status` for programmatic status checks.

## Testing

Run the test to see the tool in action:

```bash
python tests/debug/test_explain_index.py
```

## Integration in E2E Test

The tool is included in the comprehensive E2E test:

```bash
python tests/debug/test_e2e_simple.py
```

This validates:
- ✅ Tool responds correctly
- ✅ Summary is generated
- ✅ Reindexing instructions are provided
- ✅ Available operations list is accurate

## Implementation Details

**File:** `server/tools/code_index.py`
**Function:** `explain_index(repository: str)`
**Lines:** ~360-520

**Key Features:**
1. Calls internal `_get_index_status_internal()` to avoid circular MCP tool calls
2. Formats timestamps as "X days/hours/minutes ago"
3. Provides contextual recommendations based on status
4. Lists available operations based on current state
5. Shows step-by-step reindexing instructions

## Future Enhancements

1. **Show recent changes:** List files modified since last index
2. **Index health score:** Quality metric (0-100) for index freshness
3. **Automatic refresh suggestions:** "Your index is 24 hours old, consider refreshing"
4. **Interactive mode:** Allow user to trigger reindex directly from explanation
5. **Multi-repository summary:** Show status for all configured repos

## Benefits

✅ **User-friendly** - Non-technical users can understand status
✅ **Actionable** - Clear instructions on what to do next
✅ **Educational** - Explains what indexing does and why it matters
✅ **Contextual** - Different guidance based on current state
✅ **Time-aware** - Shows relative time (2 hours ago vs timestamps)
✅ **Complete** - Lists all available operations for current state

## Related Tools

- `get_index_status` - Technical status check
- `index_repository` - Build or rebuild index
- `refresh_index` - Update to latest commit
- `search_code_index` - Search indexed code
- `read_code` - Read source code with context
