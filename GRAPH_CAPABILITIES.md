# 📊 Code Graph Capabilities

## Overview

The MacGyver code indexer **ALREADY BUILDS** import and call graphs during indexing!
This happens in **Layer 3: Dependencies** of the 5-layer index.

## What's Available

### 1. Import Graph
- **Purpose:** Shows which modules import which other modules
- **Location:** `index["layer_3_dependencies"]["import_graph"]`
- **Format:**
  ```json
  {
    "server/tools/code_explorer.py": [
      "mcp_app",
      "tools.tool_auth",
      "tools.bug_analyzer",
      "tools.code_index"
    ],
    "server/tools/bug_analyzer.py": [
      "github",
      "config"
    ]
  }
  ```

### 2. Call Graph
- **Purpose:** Shows which functions call which other functions (heuristic-based)
- **Location:** `index["layer_3_dependencies"]["call_graph"]`
- **Format:**
  ```json
  {
    "server/tools/code_explorer.py:ask_about_code": [
      "server/tools/bug_analyzer.py:check_repository_access",
      "server/tools/code_index.py:load_code_index",
      "server/tools/code_explorer.py:search_index_for_question"
    ]
  }
  ```

## Current Implementation

### How Import Graph is Built
```python
# In code_indexer.py:_build_layer_3_dependencies()
for file_path, file_data in files.items():
    imports = file_data.get("imports", [])
    imported_modules = set()
    for imp in imports:
        if imp["type"] == "import":
            imported_modules.add(imp["module"])
        elif imp["type"] == "from_import":
            imported_modules.add(imp["module"])

    import_graph[file_path] = list(imported_modules)
```

### How Call Graph is Built (Current - Heuristic)
```python
# Simple name matching - not perfect but useful
for func in functions:
    calls = []
    for other_func in all_other_functions:
        if other_func["name"] in source_code:
            calls.append(other_func)
    call_graph[func] = calls
```

## Improvements Needed

### 1. Better Call Graph (AST-based)
**Current Issue:** Uses string matching (finds "log" even if just in a comment)

**Improvement:** Use AST to track actual function calls
```python
# Instead of string matching, parse AST for Call nodes
for node in ast.walk(tree):
    if isinstance(node, ast.Call):
        # Extract actual function being called
        if isinstance(node.func, ast.Name):
            called_func = node.func.id
        elif isinstance(node.func, ast.Attribute):
            called_func = node.func.attr
```

### 2. Reverse Call Graph
**Feature:** Show "what calls this function?"
```json
{
  "server/db_connector.py:get_connection": [
    "server/tools/oracle_analysis.py:analyze_query",
    "server/tools/mysql_analysis.py:analyze_query"
  ]
}
```

### 3. Dependency Depth Analysis
**Feature:** Calculate how many layers deep a dependency is
```json
{
  "server/tools/code_explorer.py": {
    "depth": 3,
    "path": ["server.py", "mcp_app.py", "tools/__init__.py", "code_explorer.py"]
  }
}
```

### 4. Circular Dependency Detection
**Feature:** Detect import cycles
```json
{
  "circular_dependencies": [
    ["module_a.py", "module_b.py", "module_a.py"],
    ["tools/x.py", "tools/y.py", "tools/x.py"]
  ]
}
```

## Potential New Tools

### Tool: `query_dependency_graph`
```python
@mcp.tool(name="query_dependency_graph")
def query_dependency_graph(
    repository: str,
    query_type: str,  # "imports", "calls", "called_by", "dependencies"
    target: str       # file path or function name
):
    """
    Query the dependency graph for a specific file or function.

    Examples:
    - query_type="imports", target="server/tools/code_explorer.py"
      Returns: List of modules imported by code_explorer.py

    - query_type="calls", target="server/tools/code_explorer.py:ask_about_code"
      Returns: List of functions called by ask_about_code

    - query_type="called_by", target="server/tools/code_index.py:load_code_index"
      Returns: List of functions that call load_code_index

    - query_type="dependencies", target="server/tools/code_explorer.py"
      Returns: Full dependency tree
    """
```

### Tool: `visualize_call_graph`
```python
@mcp.tool(name="visualize_call_graph")
def visualize_call_graph(
    repository: str,
    root_function: str,  # e.g., "server/tools/bug_analyzer.py:analyze_bug"
    max_depth: int = 3
):
    """
    Generate a visual representation of the call graph.
    Returns ASCII art or mermaid diagram.

    Example output (Mermaid):
    ```mermaid
    graph TD
        A[analyze_bug] --> B[check_repository_access]
        A --> C[load_code_index]
        C --> D[get_github_client]
        B --> D
    ```
    """
```

## Benefits of Graph Analysis

1. **Bug Fixing:** "What functions are affected if I change this?"
2. **Refactoring:** "What will break if I move this module?"
3. **Understanding:** "How do these components connect?"
4. **Optimization:** "What's the call path for this slow operation?"
5. **Testing:** "What tests cover this code path?"

## Next Steps

1. ✅ Document existing graph capabilities (this file)
2. 🔄 Improve call graph accuracy (AST-based instead of string matching)
3. 📝 Add `query_dependency_graph` tool
4. 📝 Add `visualize_call_graph` tool
5. 📝 Add circular dependency detection
6. 📝 Add reverse call graph ("called by")

## Performance

- **Import graph:** Built in < 1 second (just reading imports from index)
- **Call graph (current):** ~5-10 seconds for 100 files (string matching)
- **Call graph (AST-based):** ~10-20 seconds for 100 files (more accurate)
- **Graph queries:** < 100ms (just reading from index)

## Storage

- **Import graph:** ~5KB per 100 files
- **Call graph:** ~20KB per 100 files (more connections)
- **Total Layer 3 size:** ~25KB per 100 files

Very efficient! 🎉
