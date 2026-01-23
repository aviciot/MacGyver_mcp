# Future Features for MacGyver MCP

## 1. Hybrid LLM-Assisted Layer Detection

**Problem:** Current layer detection uses keyword matching (80-90% accurate).

**Solution:** Use LLM for uncertain cases only.

### How It Works:
1. **Automatic classification (90% of functions)** - Free, fast
   - Clear cases: `mysql_connector.execute()` → Data Access
   - Keywords match: No LLM needed

2. **LLM assistance (10% uncertain functions)** - ~$0.01 per index
   - Ambiguous names: `getData()`, `processRequest()`
   - LLM reads function code and context
   - Returns: layer + reasoning

### Benefits:
- ✅ **Cheap**: Only ~100 tokens for uncertain functions
- ✅ **Fast**: +2-3 seconds total
- ✅ **Accurate**: LLM understands context, not just keywords
- ✅ **Smart**: Handles edge cases correctly

### Cost Per Indexing:
- Typical repo: 300 functions
- 270 clear (automatic) - FREE
- 30 uncertain (LLM) - ~$0.01

### Implementation Notes:
```python
def identify_layers_hybrid(self):
    # Step 1: Automatic (keyword-based)
    for func in functions:
        confidence, layer = classify_automatic(func)
        if confidence < 0.8:
            uncertain.append(func)

    # Step 2: Ask LLM for uncertain cases
    if uncertain:
        llm_results = ask_llm_classify(uncertain)
        merge_results(llm_results)
```

**Priority:** Medium (nice-to-have, current approach works)

---

## 2. Pattern Detection Enhancements

- Auto-detect MVC pattern
- Identify god objects (functions with too many calls)
- Detect circular dependencies with visualization
- Find deep call chains (potential performance issues)

**Priority:** Low

---

## 3. Performance Profiling Integration

- Track actual execution time per function
- Identify real bottlenecks (not just guesses)
- Integrate with Python profiling tools

**Priority:** Medium

---

## 4. Architecture Drift Detection

- Compare architecture over time
- Alert when patterns change
- Track complexity growth

**Priority:** Low
