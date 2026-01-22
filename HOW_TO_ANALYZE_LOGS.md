# 🔍 How to Analyze Logs for Performance Improvements

## Quick Start Guide

### Step 1: Enable Debug Logging

Edit `server/config/settings.yaml`:

```yaml
debug:
  trace_code_search: true       # ⭐ Shows search process
  trace_performance: true       # ⭐ Shows timing metrics
  trace_github_api: true        # Shows GitHub API calls
  trace_indexing: false         # Only needed during indexing
```

### Step 2: Restart Container

```bash
cd "C:\Users\acohen.SHIFT4CORP\Desktop\PythonProjects\MCP Performance\macgyver_mcp"
docker-compose restart
```

### Step 3: Run a Test Query

```bash
# Option 1: Use the test script
python tests/debug/test_code_explorer.py

# Option 2: Use MCPJam
# Ask: "How is query history tracked?" in aviciot/mcp_db_performance
```

### Step 4: Check Logs

```bash
# See all logs
docker logs macgyver_mcp --tail 200

# Filter for specific traces
docker logs macgyver_mcp --tail 200 | findstr /C:"[SEARCH]" /C:"[PERF]" /C:"[COST]"
```

---

## What to Look For in Logs

### Example Good Output

```
🔍 [SEARCH] Starting search for question: 'How is query history tracked?'
🔍 [SEARCH] Extracted 3 search terms: ['query', 'history', 'tracked']
🔍 [SEARCH] Searching through 53 indexed files...
  ✅ Match: QueryHistoryTracker in server/history_tracker.py (score=30, name:query(+10), name:history(+10), name:tracked(+10))
  ✅ Match: record_query in server/history_tracker.py (score=20, name:query(+10), name:history(+10))
  📄 server/history_tracker.py: 2 matches
🔍 [SEARCH] Scanned 53 files, 199 functions, 13 classes
🔍 [SEARCH] Found 10 total matches, returning top 10
🔍 [SEARCH] Top 3 matches:
    1. QueryHistoryTracker (class) in server/history_tracker.py:18 [score=30]
    2. record_query (function) in server/history_tracker.py:156 [score=20]
    3. get_query_history (function) in server/history_tracker.py:203 [score=15]
⏱️  [PERF] Search completed in 0.042s
📥 [GITHUB] Fetching code snippets for top 3 matches...
  📥 [1/3] Fetching server/history_tracker.py:18 (QueryHistoryTracker)...
  ✅ [1/3] Fetched in 0.823s
  📥 [2/3] Fetching server/history_tracker.py:156 (record_query)...
  ✅ [2/3] Fetched in 0.691s
  📥 [3/3] Fetching server/history_tracker.py:203 (get_query_history)...
  ✅ [3/3] Fetched in 0.734s
⏱️  [PERF] Total time: 2.290s (search: 0.042s, github: 2.248s)
💰 [COST] LLM tokens: 0, Cost: $0.00 (pure search + GitHub API)
```

---

## Performance Analysis Checklist

### 1. ✅ Search Speed Check

**Look for:**
```
⏱️  [PERF] Search completed in 0.042s
```

**Good:** < 0.1s
**OK:** 0.1s - 0.5s
**Slow:** > 0.5s

**If slow:**
- ❓ How many files are indexed?
- ❓ Are there too many functions/classes?
- 🔧 **Fix:** Optimize search algorithm or filter files

---

### 2. ✅ Match Quality Check

**Look for:**
```
🔍 [SEARCH] Found 10 total matches
🔍 [SEARCH] Top 3 matches:
    1. QueryHistoryTracker (class) [score=30]
    2. record_query (function) [score=20]
    3. get_query_history (function) [score=15]
```

**Good:** Top matches are relevant (high scores)
**Bad:** Top matches are irrelevant or low scores

**Questions to ask:**
- ❓ Are top 3 matches relevant to the question?
- ❓ Are scores distributed well (high scores for good matches)?
- ❓ Are we missing obvious matches?

**If poor quality:**
- 🔧 Adjust scoring weights (line 61-67 in code_explorer.py)
- 🔧 Add more search terms
- 🔧 Consider semantic search (embeddings)

---

### 3. ✅ GitHub API Performance Check

**Look for:**
```
  ✅ [1/3] Fetched in 0.823s
  ✅ [2/3] Fetched in 0.691s
  ✅ [3/3] Fetched in 0.734s
```

**Good:** < 1.0s per file
**OK:** 1.0s - 2.0s per file
**Slow:** > 2.0s per file

**If slow:**
- 🔧 **Potential Fix:** Cache code snippets locally
- 🔧 **Potential Fix:** Fetch in parallel (currently sequential)
- 🔧 **Check:** Network latency to GitHub

---

### 4. ✅ LLM Cost Check

**Look for:**
```
💰 [COST] LLM tokens: 0, Cost: $0.00 (pure search + GitHub API)
```

**Current:** $0.00 ✅ (No LLM used)

**If we add LLM in future:**
- Target: < $0.01 per query
- Monitor: Token count per query
- Optimize: Reduce prompt size, cache common answers

---

## Common Performance Issues & Fixes

### Issue 1: Search Returns No Matches

**Log shows:**
```
🔍 [SEARCH] Found 0 total matches
```

**Possible causes:**
1. ❌ Search terms don't match code
2. ❌ Code not indexed
3. ❌ Spelling mismatch

**Debug:**
```
🔍 [SEARCH] Extracted search terms: ['foo', 'bar']
```
- Are these the right terms?
- Do they exist in code?

**Fix:**
- Rephrase question
- Check if repository is indexed
- Use more general terms

---

### Issue 2: Too Many Irrelevant Matches

**Log shows:**
```
🔍 [SEARCH] Found 50 total matches
Top match: some_random_function [score=3]
```

**Problem:** Too many low-score matches

**Fix:**
- Increase score threshold (reject matches below score 10)
- Adjust scoring weights
- Filter by file path (e.g., only search in specific directories)

---

### Issue 3: GitHub API is Slow

**Log shows:**
```
✅ [1/3] Fetched in 3.245s
✅ [2/3] Fetched in 2.891s
```

**Problem:** Network latency or rate limiting

**Fix:**
1. **Cache snippets** - Store fetched code locally
2. **Parallel fetches** - Fetch 3 files at once (not sequential)
3. **Reduce context** - Fetch fewer lines (currently 8 before/after)

---

### Issue 4: Search is Slow

**Log shows:**
```
⏱️  [PERF] Search completed in 1.250s
🔍 [SEARCH] Scanned 500 files, 2000 functions, 200 classes
```

**Problem:** Too much to search

**Fix:**
1. **Filter files** - Skip test files, node_modules, etc.
2. **Pre-filter by path** - Only search in relevant directories
3. **Index optimization** - Use better data structures

---

## Sharing Logs for Analysis

### How to Share Logs:

```bash
# 1. Enable all debug flags
# 2. Run a specific test
python tests/debug/test_code_explorer.py > test_output.txt 2>&1

# 3. Get container logs
docker logs macgyver_mcp --tail 500 > container_logs.txt

# 4. Share both files with me
```

### What to Include:

1. **The question asked:** "How is query history tracked?"
2. **Expected results:** "Should find QueryHistoryTracker class"
3. **Actual results:** What did it return?
4. **Performance concern:** "Too slow" or "Wrong matches"
5. **Full logs:** From both test output and container logs

---

## Example Analysis Session

### You provide:
```
Question: "How does caching work?"
Problem: Found 20 matches, but top match is irrelevant

Logs:
🔍 [SEARCH] Extracted 2 search terms: ['caching', 'work']
🔍 [SEARCH] Found 20 total matches
    1. get_work_status (function) [score=10]  ❌ Wrong!
    2. cache_manager (class) [score=10]       ✅ Right!
```

### I analyze:
```
Problem: 'work' term is too generic (matches "get_work_status")
Solution:
1. Filter out common words like 'work', 'get', 'set'
2. Boost matches that have BOTH terms together
3. Adjust scoring: cache_manager should get +20 for 'caching' in class name
```

### I provide fix:
```python
# Adjust scoring in code_explorer.py
if term in cls_name_lower:
    relevance_score += 20  # Increased from 10
```

---

## Next Steps

1. ✅ Enable debug logging
2. 🧪 Run test queries
3. 📊 Check logs against checklist above
4. 📤 Share logs if you see issues
5. 🔧 I'll analyze and suggest specific improvements!

Ready to try? Let me know when you've run a test! 🚀
