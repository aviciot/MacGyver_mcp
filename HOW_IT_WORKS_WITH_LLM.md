# 🧠 How MacGyver Works with Claude (LLM) - Complete Explanation

## The Complete Flow - Step by Step

### Scenario: User asks "How is query history tracked?"

---

## Step 1: User Asks Question → Claude (LLM)

```
👤 USER: "How is query history tracked in aviciot/mcp_db_performance?"
     ↓
🤖 CLAUDE (LLM): "I need to search the code. Let me use the ask_about_code tool."
```

**What Claude knows:**
- It has access to MacGyver MCP tools (via MCP protocol)
- One tool is `ask_about_code` which searches code
- Claude **DECIDES** to call this tool

---

## Step 2: Claude Calls MacGyver Tool

**Claude makes an MCP tool call:**

```json
{
  "tool": "ask_about_code",
  "arguments": {
    "repository": "aviciot/mcp_db_performance",
    "question": "How is query history tracked?"
  }
}
```

**Key point:** ✅ **Claude decides WHICH tool to call** based on the user's question!

**Why efficient:** Claude doesn't read the entire codebase - it asks MacGyver to search!

---

## Step 3: MacGyver Searches the Index

**Inside MacGyver (NO LLM):**

```python
# 1. Extract search terms from question
terms = extract_search_terms("How is query history tracked?")
# Result: ["query", "history", "tracked"]

# 2. Search the pre-built index
for file in index["files"]:
    for function in file["functions"]:
        if "query" in function.name:
            score += 10
        if "history" in function.name:
            score += 10
        # etc...

# 3. Return top matches
matches = [
    {"name": "QueryHistoryTracker", "file": "server/history_tracker.py", "score": 30},
    {"name": "record_query", "file": "server/history_tracker.py", "score": 20},
    {"name": "get_query_history", "file": "server/history_tracker.py", "score": 15}
]
```

**Key point:** ❌ **NO LLM used here!** Pure dictionary lookup!

**Time:** 0.04 seconds (40 milliseconds)
**Cost:** $0

---

## Step 4: MacGyver Fetches Code from GitHub

**MacGyver fetches the actual code:**

```python
# For each top match, get the code
for match in top_3_matches:
    code = github_api.get_file(match["file"], match["line"])
    # Returns ~30 lines of code with context
```

**Key point:** ❌ **NO LLM used here!** Just GitHub API!

**Time:** ~2.2 seconds (3 files × 0.7s each)
**Cost:** $0

---

## Step 5: MacGyver Returns Results to Claude

**MacGyver returns:**

```json
{
  "question": "How is query history tracked?",
  "matches_found": 10,
  "relevant_code": [
    {
      "rank": 1,
      "name": "QueryHistoryTracker",
      "file": "server/history_tracker.py",
      "line": 18,
      "score": 30,
      "code_snippet": "
           15 |
           16 | logger = logging.getLogger('history_tracker_postgres')
           17 |
    >>>    18 | class QueryHistoryTracker:
           19 |     '''
           20 |     PostgreSQL implementation of query history tracking
           21 |     '''
           22 |     def __init__(self, db_connector):
           23 |         self.db = db_connector
           24 |
           ... (30 more lines)
      "
    },
    // ... 2 more matches
  ],
  "performance": {
    "response_size_chars": 3245,
    "estimated_context_tokens": 811
  }
}
```

**Size:** ~3,245 characters ≈ 811 tokens

---

## Step 6: Claude Reads Results and Answers User

```
🤖 CLAUDE reads the 811 tokens and understands:
   "Ah! The QueryHistoryTracker class in server/history_tracker.py
    handles query history. It uses PostgreSQL with asyncpg."
     ↓
🤖 CLAUDE composes answer to user:
   "Query history is tracked using the QueryHistoryTracker class in
    server/history_tracker.py (line 18). This class implements
    PostgreSQL-based tracking using asyncpg for async operations..."
     ↓
👤 USER gets the answer!
```

**Claude's token usage:**
- Read MacGyver's response: 811 tokens
- Generate answer: ~150 tokens
- **Total: 961 tokens**

---

## 🎯 Why This is Efficient - The Magic

### Without Index (Old Way):

```
👤 USER: "How is query history tracked?"
     ↓
🤖 CLAUDE: "I need to read the entire repository..."
     ↓
📁 Read ALL 53 files (let's say 10,000 lines total)
     ↓
🤖 CLAUDE reads ~40,000 tokens
     ↓
💰 COST: 40,000 tokens × $0.003/1k = $0.12 per question!
⏱️  TIME: ~30 seconds (reading all that code)
```

### With Index (MacGyver Way):

```
👤 USER: "How is query history tracked?"
     ↓
🤖 CLAUDE: "Let me use ask_about_code tool"
     ↓
🔍 MacGyver searches index (0.04s, $0)
     ↓
📥 MacGyver fetches 3 relevant files (2.2s, $0)
     ↓
🤖 CLAUDE reads ~811 tokens
     ↓
💰 COST: 811 tokens × $0.003/1k = $0.0024 per question!
⏱️  TIME: ~3 seconds
```

### Savings:

| Metric | Without Index | With Index | Savings |
|--------|--------------|------------|---------|
| **Tokens** | 40,000 | 811 | **49x less!** |
| **Cost** | $0.12 | $0.0024 | **50x cheaper!** |
| **Time** | 30s | 3s | **10x faster!** |

---

## 🎮 Who Decides What?

### Claude (LLM) Decides:

1. ✅ **WHICH tool to call**
   - User asks question → Claude decides "use ask_about_code"
   - User asks to analyze bug → Claude decides "use analyze_bug"

2. ✅ **WHAT arguments to pass**
   - Extracts repository name from question
   - Extracts the actual question to search for

3. ✅ **HOW to use the results**
   - Reads the code snippets returned
   - Composes natural language answer
   - Decides if more tools are needed

### MacGyver (NO LLM) Does:

1. ❌ **Search the index** (pure dictionary lookup)
2. ❌ **Fetch code from GitHub** (API calls)
3. ❌ **Format results** (JSON)

**MacGyver is like a librarian:** Claude asks "find me books about X", librarian finds them, Claude reads them.

---

## 📊 Real Example with Numbers

### Question: "How does caching work?"

#### Claude's Decision (Uses LLM):
```
Claude thinks: "The user wants to understand caching implementation.
I should call ask_about_code with question 'How does caching work?'"

Token usage: ~100 tokens (Claude's internal reasoning)
```

#### MacGyver's Search (No LLM):
```
1. Extract terms: ["caching", "work"] (0ms, no LLM)
2. Search index: Found 15 matches (40ms, no LLM)
3. Fetch top 3 from GitHub (2.1s, no LLM)
4. Format response (5ms, no LLM)

Total time: 2.145s
Total tokens: 0
Total cost: $0
```

#### Claude Reads Results (Uses LLM):
```
Claude reads: 3,500 chars = 875 tokens
Claude generates: ~200 token answer

Total tokens: 1,075
Cost: $0.003
```

#### Total Flow:
```
User question → Claude (100 tokens) → MacGyver ($0) → Claude (875 tokens) → User

Total tokens: 975
Total cost: $0.003
Total time: 2.2s
```

---

## 🔑 Key Insights

### 1. The Index is Pre-Built

**When indexing happens:**
```
$ index_repository("owner/repo")
  → Clones repo
  → Parses all Python files with AST
  → Extracts functions, classes, imports
  → Builds 5-layer index
  → Stores in PostgreSQL

Time: 30-60 seconds (one-time)
Cost: $0 (no LLM)
```

**When querying happens:**
```
$ ask_about_code("How is X tracked?")
  → Searches pre-built index
  → Returns in 0.04s
  → Cost: $0

This is why it's fast!
```

### 2. Claude Never Sees the Whole Codebase

**Without index:**
```
Claude context window: 200,000 tokens
Average repository: 50,000 tokens
Result: Can fit 4 repos in context
Problem: Costs $0.15 per query!
```

**With index:**
```
Claude context window: 200,000 tokens
MacGyver returns: 800 tokens (only relevant code)
Result: Can handle 250 queries in one session!
Problem solved: Costs $0.0024 per query!
```

### 3. Two-Stage Architecture

```
Stage 1: Fast Search (MacGyver)
  - Searches pre-built index
  - No LLM needed
  - Returns: Top 10 matches
  - Time: 40ms
  - Cost: $0

Stage 2: Smart Understanding (Claude)
  - Reads ONLY the relevant code
  - Uses LLM to understand
  - Returns: Natural language answer
  - Time: 2s
  - Cost: $0.003

Total: Fast + Smart!
```

---

## 🎯 Why This Design is Brilliant

### Problem 1: LLMs are Expensive
**Solution:** Don't use LLM for search - use index!

### Problem 2: LLMs are Slow
**Solution:** Pre-build index once, search it instantly!

### Problem 3: LLMs have Context Limits
**Solution:** Only show LLM the relevant parts!

### Problem 4: Code Changes
**Solution:** Refresh index in 2-5 seconds!

---

## 🧪 Test It Yourself

### See Claude's Decision:

In MCPJam, ask:
```
"How is query history tracked in aviciot/mcp_db_performance?"
```

Watch in logs:
```bash
docker logs macgyver_mcp --tail 100 --follow
```

You'll see:
```
# Claude calls the tool
INFO: ✅ Admin User (role: admin) → /mcp
INFO: Processing request of type CallToolRequest
INFO: 🔓 Admin access: Admin User → ask_about_code

# MacGyver searches (NO LLM)
INFO: ❓ ask_about_code: aviciot/mcp_db_performance, question='How is query history tracked?'
INFO: 🔍 [SEARCH] Starting search for question: 'How is query history tracked?'
INFO: 🔍 [SEARCH] Extracted 3 search terms: ['query', 'history', 'tracked']
INFO: 🔍 [SEARCH] Searching through 53 indexed files...
INFO: ⏱️  [PERF] Search completed in 0.042s

# MacGyver returns results
INFO: 📊 [CONTEXT] Response size: 3,245 chars ≈ 811 tokens for Claude to process
```

---

## 📚 Summary

### The Flow:
1. 🧠 **User** asks Claude
2. 🤖 **Claude** (LLM) decides to call `ask_about_code` tool
3. 🔍 **MacGyver** searches index (NO LLM, $0, 40ms)
4. 📥 **MacGyver** fetches code from GitHub (NO LLM, $0, 2s)
5. 📊 **MacGyver** returns 800 tokens to Claude
6. 🤖 **Claude** (LLM) reads results and answers user

### Who Does What:
- **Claude (LLM):** Decides WHICH tool, reads results, answers user
- **MacGyver (NO LLM):** Searches index, fetches code

### Why Efficient:
- ⚡ Pre-built index → fast search (40ms)
- 💰 No LLM for search → cheap ($0 for search)
- 🎯 Only return relevant code → small context (800 tokens vs 50,000)
- 📉 50x cheaper, 10x faster than reading whole repo!

### The Magic:
**Separate "finding" (fast, cheap) from "understanding" (smart, LLM)!**

---

That's it! Now you understand the complete flow! 🎉
