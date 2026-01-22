# 📊 Context Size Tracking - What It Means

## The Question

**User asked:** "How much context do we provide the LLM to process?"

## The Answer

MacGyver **doesn't use LLM** to generate answers (cost = $0).

BUT MacGyver **returns data to Claude** (the LLM using MacGyver), and Claude needs to READ that data.

## What We're Tracking

### Response Size = Context for Claude

When you ask: "How is query history tracked?"

**MacGyver returns:**
```json
{
  "question": "How is query history tracked?",
  "matches_found": 10,
  "relevant_code": [
    {
      "name": "QueryHistoryTracker",
      "file": "server/history_tracker.py",
      "code_snippet": "... 50 lines of code ..."
    },
    {
      "name": "record_query",
      "file": "server/history_tracker.py",
      "code_snippet": "... 50 lines of code ..."
    },
    {
      "name": "get_query_history",
      "file": "server/history_tracker.py",
      "code_snippet": "... 50 lines of code ..."
    }
  ]
}
```

**Total size:** ~3,000 characters ≈ **750 tokens**

**This is context Claude needs to read!**

---

## Example Output

### Small Query (1 match)

```json
{
  "performance": {
    "response_size_chars": 1200,
    "estimated_context_tokens": 300,
    "note": "Context tokens = how much Claude needs to read this response"
  }
}
```

**Interpretation:**
- MacGyver returned 1,200 characters
- Claude will read ~300 tokens
- In Claude's 200k context window, this uses 0.15%

### Medium Query (3 matches)

```json
{
  "performance": {
    "response_size_chars": 3500,
    "estimated_context_tokens": 875,
    "note": "Context tokens = how much Claude needs to read this response"
  }
}
```

**Interpretation:**
- MacGyver returned 3,500 characters
- Claude will read ~875 tokens
- In Claude's 200k context window, this uses 0.44%

### Large Query (10 matches)

```json
{
  "performance": {
    "response_size_chars": 8000,
    "estimated_context_tokens": 2000,
    "note": "Context tokens = how much Claude needs to read this response"
  }
}
```

**Interpretation:**
- MacGyver returned 8,000 characters
- Claude will read ~2,000 tokens
- In Claude's 200k context window, this uses 1%

---

## Token Estimation Method

### Formula:
```
estimated_tokens = response_chars / 4
```

### Why "/ 4"?

**For code, the average is:**
- **English text:** 1 token ≈ 4 characters
- **Code:** 1 token ≈ 3-5 characters (depending on language)
- **JSON:** 1 token ≈ 4-5 characters

We use 4 as a conservative estimate.

### Examples:

```python
# Code example
"def calculate_total(items):"
# 30 chars ÷ 4 = 7.5 tokens
# Actual: 8 tokens ✅ Close!

# JSON example
'{"name":"QueryHistoryTracker","line":18}'
# 42 chars ÷ 4 = 10.5 tokens
# Actual: 11 tokens ✅ Close!
```

**Accuracy:** ±20% (good enough for estimates)

---

## Why This Matters

### 1. Context Window Management

**Claude has 200,000 token context window.**

If each query returns 2,000 tokens:
- You can do **100 queries** before hitting limit
- Then Claude starts "forgetting" early context

**What to watch:**
- If queries return > 5,000 tokens → might be too much
- If queries return < 500 tokens → good!

### 2. Response Speed

**Larger responses = slower:**
- 500 tokens: Claude reads in ~0.5s
- 2,000 tokens: Claude reads in ~2s
- 10,000 tokens: Claude reads in ~10s

**What to watch:**
- If response_size_chars > 20,000 → might be slow

### 3. Cost Tracking (If Using Claude API)

**If you're using Claude API (not Desktop):**
- Input tokens: $3 per 1M tokens
- Reading 2,000 tokens = $0.006

**What to watch:**
- 1,000 queries × 2,000 tokens = 2M tokens = $6

---

## Real Example

### Debug Output:

```bash
🔍 [SEARCH] Found 10 total matches, returning top 10
📥 [GITHUB] Fetching code snippets for top 3 matches...
  ✅ [1/3] Fetched in 0.823s
  ✅ [2/3] Fetched in 0.691s
  ✅ [3/3] Fetched in 0.734s
⏱️  [PERF] Total time: 2.290s (search: 0.042s, github: 2.248s)
📊 [CONTEXT] Response size: 3,245 chars ≈ 811 tokens for Claude to process
```

**Interpretation:**
- MacGyver took 2.3 seconds to build response
- Response is 3,245 characters
- Claude will read ~811 tokens
- Uses 0.4% of Claude's context window
- Claude will take ~0.8s to read it

---

## Typical Ranges

| Query Type | Matches | Chars | Tokens | Context % |
|------------|---------|-------|--------|-----------|
| **Simple** | 1 | 1,000 | 250 | 0.125% |
| **Normal** | 3 | 3,500 | 875 | 0.44% |
| **Complex** | 10 | 8,000 | 2,000 | 1.0% |
| **Very Complex** | 10 (full) | 20,000 | 5,000 | 2.5% |

**Recommendation:** Keep queries returning < 5,000 tokens (< 20,000 chars)

---

## How to Control Context Size

### 1. Limit Matches Returned

**Current:** Returns top 3 matches (code in `code_explorer.py:199`)

```python
# Get code snippets for top 3 matches
for i, match in enumerate(matches[:3], 1):
```

**Could change to:**
- Top 1: ~1,000 tokens
- Top 2: ~1,500 tokens
- Top 5: ~3,000 tokens

### 2. Reduce Code Context Lines

**Current:** 8 lines before/after (code in `code_explorer.py:204`)

```python
code_snippet = read_code_snippet(
    repository,
    match["file"],
    match["line"],
    context_lines=8  # ← Controls how much code
)
```

**Could change to:**
- 4 lines: ~50% smaller
- 12 lines: ~50% larger

### 3. Filter Matches by Relevance

**Current:** Returns all matches with score > 0

**Could change to:**
- Only return matches with score > 10
- Only return matches from top 5 files

---

## Monitoring in Production

### Enable Debug Logging:

```yaml
# settings.yaml
debug:
  trace_performance: true
```

### Check Logs:

```bash
docker logs macgyver_mcp --tail 100 | findstr "[CONTEXT]"
```

**Example output:**
```
📊 [CONTEXT] Response size: 3,245 chars ≈ 811 tokens for Claude to process
📊 [CONTEXT] Response size: 1,892 chars ≈ 473 tokens for Claude to process
📊 [CONTEXT] Response size: 5,120 chars ≈ 1,280 tokens for Claude to process
```

### What to Look For:

✅ **Good:** Most responses < 5,000 chars (< 1,250 tokens)
⚠️ **Warning:** Some responses > 10,000 chars (> 2,500 tokens)
❌ **Problem:** Responses > 20,000 chars (> 5,000 tokens)

---

## Summary

### What MacGyver Does:
1. ✅ Searches code index (no LLM, no tokens)
2. ✅ Fetches code from GitHub (no LLM, no tokens)
3. ✅ Returns results to Claude

### What Claude Does:
1. Receives MacGyver's response
2. **Reads the response** (uses context tokens!)
3. Answers user's question

### What We Track:
- ❌ **NOT:** How many tokens MacGyver uses (0 tokens)
- ✅ **YES:** How many tokens Claude needs to read the response

### Example:
```
User: "How is caching implemented?"

MacGyver (0 tokens used):
  → Searches index
  → Finds 3 matches
  → Fetches code snippets
  → Returns 3,500 chars

Claude (875 tokens read):
  → Reads the 3,500 chars
  → Understands the code
  → Explains to user: "Caching is implemented using..."

Total: 875 tokens used (by Claude, not MacGyver)
```

---

## Try It Now!

```bash
# 1. Enable performance debug
# settings.yaml: debug.trace_performance: true

# 2. Restart
docker-compose restart

# 3. Run test
python tests/debug/test_code_explorer.py

# 4. Check logs
docker logs macgyver_mcp --tail 50 | findstr "[CONTEXT]"
```

You'll see:
```
📊 [CONTEXT] Response size: X chars ≈ Y tokens for Claude to process
```

Now you know how much context each query provides! 📊
