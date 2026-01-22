# 🔍 Code Explorer Tools - Free-Form Code Q&A

## Overview

Two new tools that let you ask **natural language questions** about code using the code index:

1. **`ask_about_code`** - Ask questions, get answers with code snippets
2. **`explore_code_structure`** - Get high-level overview of repository structure

## Why These Tools?

With the code index built, users can now:
- ❓ Ask questions in plain English
- 🔍 Get intelligent answers with relevant code
- 📊 Understand repository structure
- 🎯 Navigate to exact code locations
- 💡 Learn how features work

**No more grepping or manual searching!**

## Tool 1: ask_about_code

### Purpose
Ask natural language questions about code and get intelligent answers with relevant code snippets.

### Usage

```python
ask_about_code(
    repository="owner/repo",
    question="How is authentication handled?"
)
```

### Example Questions

✅ **Good questions:**
- "How is query history tracked?"
- "Where is feedback stored?"
- "What handles database connections?"
- "How does caching work?"
- "Where are errors logged?"
- "What validates user input?"
- "How is data encrypted?"

❌ **Less effective questions:**
- "Show me everything" (too broad)
- "What is this?" (needs context)

### Example Output

**Question:** "How is query history tracked?"

```json
{
  "question": "How is query history tracked?",
  "repository": "aviciot/mcp_db_performance",
  "matches_found": 10,
  "summary": "Found 10 relevant code locations. The most relevant is 'QueryHistoryTracker' (class) in server/history_tracker.py:18.",

  "relevant_code": [
    {
      "rank": 1,
      "type": "class",
      "name": "QueryHistoryTracker",
      "file": "server/history_tracker.py",
      "line": 18,
      "relevance_score": 30,
      "code_snippet": "
           15 |
           16 | logger = logging.getLogger('history_tracker_postgres')
           17 |
    >>>    18 | class QueryHistoryTracker:
           19 |     '''
           20 |     PostgreSQL implementation of query history tracking
           21 |     Uses asyncpg for async database operations
           22 |     '''
           23 |     def __init__(self, db_connector):
           24 |         self.db = db_connector
           25 |         self.logger = logger
           26 |
      ",
      "details": {
        "methods": ["__init__", "record_query", "get_history", "clear_old"]
      }
    },
    {
      "rank": 2,
      "type": "function",
      "name": "get_query_history_tracker",
      "file": "server/history_tracker.py",
      "line": 408,
      "relevance_score": 20,
      "code_snippet": "...",
      "details": {
        "params": []
      }
    }
  ],

  "explore_further": [
    {
      "suggestion": "Check other related code in server/history_tracker.py",
      "items": [
        "record_query (line 156)",
        "get_recent_queries (line 203)"
      ]
    },
    {
      "suggestion": "Explore related files",
      "items": [
        "server/tools/database_tools.py",
        "server/knowledge_db.py"
      ]
    }
  ]
}
```

### How It Works

1. **Extract search terms** from the question
   - Question: "How is query history tracked?"
   - Terms: `["query", "history", "tracked"]`

2. **Search the code index** for matches
   - Searches function names, class names, parameters
   - Scores by relevance

3. **Read actual code** from GitHub
   - Gets top 3 matches
   - Includes 8 lines of context

4. **Provide suggestions** for further exploration
   - Related code in same file
   - Related files

### Access Control
- ✅ Viewer
- ✅ Developer
- ✅ Admin

## Tool 2: explore_code_structure

### Purpose
Get a high-level overview of repository structure with statistics and key components.

### Usage

```python
# Full repository structure
explore_code_structure(repository="owner/repo")

# Focused on specific area
explore_code_structure(
    repository="owner/repo",
    focus="tools"  # or "api", "database", etc.
)
```

### Example Output

**Without focus:**

```json
{
  "repository": "aviciot/mcp_db_performance",
  "total_files": 53,
  "summary": "Repository has 53 files across 7 directories, with 199 functions and 13 classes.",

  "directories": {
    "server": {
      "file_count": 13,
      "function_count": 41,
      "class_count": 7
    },
    "server/tools": {
      "file_count": 19,
      "function_count": 102,
      "class_count": 3
    },
    "server/resources": {
      "file_count": 7,
      "function_count": 12,
      "class_count": 0
    }
  },

  "key_components": [
    {
      "file": "server/config.py",
      "classes": 1,
      "functions": 4
    },
    {
      "file": "server/tools/database_tools.py",
      "classes": 0,
      "functions": 8
    }
  ],

  "most_functions": [
    {
      "file": "server/tools/database_tools.py",
      "functions": 8,
      "classes": 0,
      "total": 8
    },
    {
      "file": "server/history_tracker.py",
      "functions": 15,
      "classes": 1,
      "total": 16
    }
  ]
}
```

**With focus on "tools":**

```json
{
  "repository": "aviciot/mcp_db_performance",
  "filtered_by": "tools",
  "total_files": 53,

  "directories": {
    "server/tools": {
      "file_count": 19,
      "function_count": 102,
      "class_count": 3
    }
  },

  "key_components": [
    {
      "file": "server/tools/database_tools.py",
      "classes": 0,
      "functions": 8
    },
    {
      "file": "server/tools/oracle_analysis.py",
      "classes": 0,
      "functions": 6
    }
  ]
}
```

### Use Cases

1. **New developer onboarding** - Understand code structure
2. **Code review** - See which areas have most code
3. **Refactoring** - Identify large files that need splitting
4. **Feature planning** - Understand affected components

### Access Control
- ✅ Viewer
- ✅ Developer
- ✅ Admin

## Testing

Run the test suite:

```bash
python tests/debug/test_code_explorer.py
```

Expected output:
```
✅ Found 10 matches for "How is query history tracked?"
✅ Repository has 53 files across 7 directories
✅ Focused exploration found 20 components in 'tools'
```

## Real-World Examples

### Example 1: Understanding Authentication

**Question:** "How is authentication handled?"

**Response:**
- Found `AuthMiddleware` class in `server/auth_middleware.py`
- Shows code for token validation
- Suggests related: `check_token()`, `require_roles()`

### Example 2: Finding Bug Locations

**Question:** "Where is the database connection pool created?"

**Response:**
- Found `create_connection_pool()` in `server/db_connector.py`
- Shows connection string configuration
- Suggests related: `get_connection()`, `close_pool()`

### Example 3: Feature Planning

**Use:** `explore_code_structure(focus="api")`

**Response:**
- Shows all API-related files
- Counts functions in each endpoint
- Identifies main API entry points

## Integration with Other Tools

These tools work great with others:

1. **ask_about_code** → Find code
2. **read_code** → Read full implementation
3. **search_code_index** → Find similar patterns
4. **explain_index** → Check if index is up to date

## Workflow Example

```
User: "I need to understand how query caching works in aviciot/mcp_db_performance"

Claude will:
1. Call ask_about_code(question="how query caching works")
2. Get top matches with code snippets
3. Call read_code() for detailed implementation
4. Explain the caching strategy

Result: User understands caching in ~10 seconds!
```

## Performance

- **ask_about_code**: ~2-3 seconds
  - Index search: < 100ms
  - GitHub API calls: ~1-2s (3 files)
  - No LLM cost (just search + read)

- **explore_code_structure**: < 1 second
  - Pure index analysis
  - No GitHub API calls
  - No LLM cost

## Limitations

1. **Index must be up to date**
   - Use `refresh_index` if code changed
   - Use `explain_index` to check staleness

2. **Works best with specific questions**
   - ✅ "How is X implemented?"
   - ✅ "Where is Y handled?"
   - ❌ "Tell me everything about the code"

3. **Python files only** (for now)
   - Current indexer parses Python using AST
   - Future: Support for JS, Go, etc.

## Future Enhancements

1. **Semantic search** - Use embeddings for better matching
2. **Multi-language support** - Index JS, Go, TypeScript
3. **Call graph analysis** - "What calls this function?"
4. **Dependency tracking** - "What depends on this module?"
5. **Historical analysis** - "How has this code changed?"

## Architecture

**File:** `server/tools/code_explorer.py` (384 lines)

**Key Functions:**
- `extract_search_terms()` - Parse natural language questions
- `search_index_for_question()` - Find relevant code in index
- `read_code_snippet()` - Get code from GitHub
- `ask_about_code()` - Main Q&A tool
- `explore_code_structure()` - Structure analysis tool

**Dependencies:**
- Code index (from `code_index.py`)
- GitHub API (from `bug_analyzer.py`)
- No LLM required (pure search + retrieval)

## Summary

✅ **Added 2 new exploration tools**
✅ **Natural language code Q&A**
✅ **Zero LLM cost** (pure search)
✅ **Fast** (2-3 seconds)
✅ **Tested** and working
✅ **Integrated** with existing tools

**Total Phase 4 tools: 8** (was 6, added 2)

Users can now **ask questions about code in plain English** and get intelligent answers! 🎉
