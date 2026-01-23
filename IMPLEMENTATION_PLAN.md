# 🎯 Architecture Visualization - Implementation Plan

## Overview

Building **killer architecture understanding features**!

From: "Here are 3 code matches"
To: "Here's the complete architecture, all paths, and execution flow"

---

## Phase 1: Foundation - AST Call Graph ✅ (Starting Now!)

**File:** `server/utils/code_indexer.py`
**Size:** +45 lines
**Time:** 30 minutes

### What:
- Replace string matching with AST parsing
- Extract ACTUAL function calls (no false positives)
- 95-100% accuracy

### Code:
```python
def _extract_function_calls(self, tree: ast.AST) -> List[str]:
    """Extract actual function calls from AST"""
    # Walk AST, find Call nodes, return function names
```

---

## Phase 2: Path Finding - The Brain 🧠

**File:** `server/utils/graph_analyzer.py` (NEW)
**Size:** ~200 lines
**Time:** 1 hour

### What:
- BFS algorithm to find all paths between points
- Shortest path calculation
- Cycle detection
- Layer detection (API → Business → Data)

### Functions:
```python
def find_all_paths(from_func, to_func, max_depth=10)
def find_shortest_path(from_func, to_func)
def detect_cycles()
def identify_layers(call_graph)
def find_database_access_points()
def find_external_api_calls()
```

---

## Phase 3: Visualization - The Beauty 🎨

**File:** `server/tools/architecture_visualizer.py` (NEW)
**Size:** ~300 lines
**Time:** 1.5 hours

### Tool 1: `visualize_architecture`

**Shows:**
- Architectural layers (API → Business → Data)
- Component relationships
- External dependencies
- Mermaid diagram

**Example output:**
```mermaid
graph TD
    subgraph "API Layer"
        A[ask_about_code]
        B[analyze_bug]
    end

    subgraph "Business Layer"
        C[search_index]
        D[check_access]
    end

    subgraph "Data Layer"
        E[PostgreSQL]
        F[GitHub API]
    end

    A --> C
    A --> D
    C --> E
    D --> E
    B --> F
```

### Tool 2: `visualize_call_graph`

**Shows:**
- Specific function call graph
- Max depth control
- Highlighting specific paths

---

## Phase 4: Flow Tracing - The Power ⚡

**File:** `server/tools/flow_tracer.py` (NEW)
**Size:** ~250 lines
**Time:** 1.5 hours

### Tool 1: `trace_feature_flow`

**Shows:**
- Step-by-step execution path
- Database queries at each step
- API calls at each step
- Timing estimates
- Data flow

**Example:**
```
Flow: ask_about_code → PostgreSQL

Step 1: ask_about_code()
  ├─ Auth check ✅
  └─ Time: 0ms

Step 2: load_code_index()
  ├─ Database: SELECT * FROM code_index
  ├─ Rows returned: 53
  └─ Time: 40ms

Step 3: search_index()
  ├─ Memory scan: 199 functions
  └─ Time: 42ms

Total: 82ms, 1 DB query, 0 API calls
```

### Tool 2: `find_all_paths`

**Shows:**
- All possible paths between two points
- Shortest vs longest
- Most common intermediary

---

## Phase 5: Pattern Detection - The Intelligence 🤖

**File:** `server/tools/pattern_detector.py` (NEW)
**Size:** ~200 lines
**Time:** 1 hour

### Features:
- Auto-detect 3-tier architecture
- Find MVC pattern
- Detect repository pattern
- Identify god objects
- Find circular dependencies
- Detect deep call chains

---

## Implementation Order:

### Hour 1: Foundation
✅ Implement AST call graph (done by minute 30)
✅ Test accuracy improvement

### Hour 2: Brain
✅ Build path finding algorithms
✅ Layer detection
✅ Test path finding

### Hour 3-4: Visualization
✅ `visualize_architecture` tool
✅ Mermaid diagram generation
✅ ASCII art for terminal

### Hour 5-6: Flow Tracing
✅ `trace_feature_flow` tool
✅ `find_all_paths` tool
✅ Test with real queries

### Hour 7: Pattern Detection (Bonus)
✅ Auto-detect patterns
✅ Anti-pattern warnings

### Hour 8: Polish & Test
✅ Integration testing
✅ Documentation
✅ Examples

---

## Expected Results:

### Before:
```
User: "How does bug fixing work?"

MacGyver:
"Found 3 matches:
1. fix_bug() in server/tools/bug_fixer.py
2. analyze_bug() in server/tools/bug_analyzer.py
3. apply_fix() in server/tools/bug_fixer.py"
```

### After:
```
User: "How does bug fixing work?"

MacGyver:
"Bug Fixing Architecture:

┌─────────────────────────────────────────┐
│ Entry Point: fix_bug()                  │
└─────────────────────────────────────────┘
           ↓
┌─────────────────────────────────────────┐
│ Step 1: Analyze                         │
│ ├─ analyze_bug()                        │
│ ├─ fetch_repository() → GitHub API      │
│ └─ load_code_index() → PostgreSQL       │
└─────────────────────────────────────────┘
           ↓
┌─────────────────────────────────────────┐
│ Step 2: Generate Fix                    │
│ ├─ generate_fix()                       │
│ └─ validate_fix()                       │
└─────────────────────────────────────────┘
           ↓
┌─────────────────────────────────────────┐
│ Step 3: Apply & Commit                  │
│ ├─ apply_fix()                          │
│ ├─ create_pull_request() → GitHub API   │
│ └─ store_fix_attempt() → PostgreSQL     │
└─────────────────────────────────────────┘

Total: 7 steps, 2 external systems
Path: API → Business → Data → External

[View full flow] [Show Mermaid diagram]
```

---

## File Structure:

```
server/
├── utils/
│   ├── code_indexer.py (MODIFY - add AST)
│   └── graph_analyzer.py (NEW - path finding)
│
└── tools/
    ├── architecture_visualizer.py (NEW)
    ├── flow_tracer.py (NEW)
    └── pattern_detector.py (NEW - bonus)
```

---

## Total Size:

- AST call graph: +45 lines
- Graph analyzer: +200 lines
- Architecture visualizer: +300 lines
- Flow tracer: +250 lines
- Pattern detector: +200 lines (bonus)

**Total: ~995 lines (~20% of codebase)**

---

## Dependencies:

All built-in Python - NO new packages needed! ✅

- `ast` - Already using it
- `collections.deque` - For BFS
- `typing` - Already using it
- `json` - Already using it

---

## Risk Assessment:

### Low Risk:
✅ All new code (not modifying existing tools)
✅ AST is well-tested in Python
✅ Graph algorithms are standard

### Medium Risk:
⚠️ Large call graphs might be slow (mitigate with max_depth)
⚠️ Circular dependencies in code (handle gracefully)

### Mitigation:
- Add max_depth limits (default: 10)
- Cache graph analysis results
- Timeout after 30 seconds

---

## Testing Plan:

### Unit Tests:
- Test AST call extraction
- Test path finding algorithms
- Test Mermaid generation

### Integration Tests:
- Index a real repository
- Run all visualization tools
- Verify accuracy

### Performance Tests:
- Large repositories (1000+ files)
- Deep call chains (20+ levels)
- Complex graphs

---

## Success Metrics:

✅ Call graph accuracy: 95%+ (from 30-50%)
✅ False positives: <5% (from 50-70%)
✅ Visualization generation: <2 seconds
✅ Path finding: <1 second
✅ User satisfaction: "This is amazing!" 🎉

---

## Let's Go! 🚀

Starting implementation NOW!
