# Debug Test Files

These are debugging/development test files created during troubleshooting sessions.
They are kept for reference but are not part of the automated test suite.

## Files

- `test_real_mcp_client.py` - Debug test for direct MCP protocol communication
- `test_macgyver_comprehensive.py` - Early comprehensive test (superseded by integration tests)
- `test_actual_mcp_call.py` - Debug test for MCP tool calls
- `test_raw_http_response.py` - Debug test for HTTP response parsing
- `test_tools_mcp_protocol.py` - Debug test for tool protocol

## Historical Context

These files were created on 2026-01-21 while debugging the **Return Type Annotation Bug**.

**Issue**: Tool functions with `-> Dict[str, Any]` return type annotations were returning
empty values to MCPJam clients, even though the functions executed correctly.

**Solution**: Removed all return type annotations from `@mcp.tool` decorated functions.

**Regression Test**: See `tests/regression/test_return_type_annotation_bug.py`

## Usage

These files are NOT run by `tests/run_tests.py`. They can be run manually for debugging:

```bash
python tests/debug/test_real_mcp_client.py
```

## Maintenance

These files may be deleted in the future once the bug is well-documented and
the regression test is proven stable.
