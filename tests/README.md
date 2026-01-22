# MacGyver MCP - Test Suite

Comprehensive test suite for MacGyver MCP with proper organization for regression testing.

## Test Structure

```
tests/
├── run_tests.py                    # Main test runner
├── conftest.py                     # Pytest configuration
├── requirements.txt                # Test dependencies
│
├── unit/                           # Unit tests (fast, isolated)
│   └── test_*.py
│
├── integration/                    # Integration tests (MCP protocol, auth, database)
│   ├── test_macgyver.py           # Comprehensive MCP protocol test
│   ├── test_macgyver_simple.py    # Simple HTTP test
│   └── test_repository_info.py    # Repository info tools test
│
├── regression/                     # Regression tests (prevent known bugs from returning)
│   └── test_return_type_annotation_bug.py
│
└── debug/                          # Debug/development test files (not automated)
    ├── README.md
    ├── test_real_mcp_client.py
    ├── test_macgyver_comprehensive.py
    ├── test_actual_mcp_call.py
    ├── test_raw_http_response.py
    └── test_tools_mcp_protocol.py
```

## Quick Start

### Run All Tests

```bash
# From project root
python tests/run_tests.py

# Or from tests directory
cd tests && python run_tests.py
```

### Run Specific Test Suites

```bash
# Only unit tests (fast)
python tests/run_tests.py --unit

# Only integration tests (requires running server)
python tests/run_tests.py --integration

# Only regression tests (fast)
python tests/run_tests.py --regression

# Quick tests (unit + regression, no integration)
python tests/run_tests.py --quick
```

### Run Inside Docker

```bash
# Run all tests inside MacGyver container
docker exec macgyver_mcp python tests/run_tests.py

# Run quick tests
docker exec macgyver_mcp python tests/run_tests.py --quick
```

## Test Categories

### Unit Tests (tests/unit/)

Fast, isolated tests for individual components:
- Function logic
- Helper utilities
- Configuration validation
- No external dependencies (no MCP server, no database)

**Status**: 🚧 To be added in future phases

### Integration Tests (tests/integration/)

Tests requiring running MCP server:
- MCP protocol communication
- Authentication and RBAC
- Tool execution
- Database connectivity

**Current Tests**:
- `test_macgyver.py` - Comprehensive MCP protocol test with session management
- `test_macgyver_simple.py` - Simple HTTP-based test (recommended for quick validation)
- `test_repository_info.py` - Tests for `list_allowed_repositories` and `check_repository_access`

### Regression Tests (tests/regression/)

Tests that prevent known bugs from returning:
- Each test documents a specific bug, its cause, and solution
- These tests MUST always pass
- If a regression test fails, someone re-introduced a known bug

**Current Tests**:
- `test_return_type_annotation_bug.py` - Ensures no `@mcp.tool` functions have return type annotations (discovered 2026-01-21)

## Environment Variables

Tests use these environment variables (with defaults):

```bash
MCP_URL=http://localhost:8200/mcp      # MacGyver MCP server URL
ADMIN_TOKEN=macgyver_admin_change_this_secure_token
DEV_TOKEN_1=macgyver_dev_change_this_secure_token
VIEWER_TOKEN=macgyver_viewer_change_this_secure_token
```

Set them before running tests:

```bash
export ADMIN_TOKEN="your_admin_token"
export DEV_TOKEN_1="your_dev_token"
export VIEWER_TOKEN="your_viewer_token"

python tests/run_tests.py
```

## Test Dependencies

Install test dependencies:

```bash
pip install -r tests/requirements.txt
```

Required packages:
- `requests` - HTTP client
- `httpx` - Async HTTP client for MCP protocol tests
- `pytest` - Testing framework (for future pytest-based tests)

## What's Tested

### Integration Tests

#### test_macgyver_simple.py (Recommended)
- ✅ Health checks (`/healthz`)
- ✅ Authentication (all 3 roles: admin, developer, viewer)
- ✅ Tool discovery
- ✅ Role-based access control (RBAC)
- ✅ Tool execution permissions
- ✅ Database schema verification
- ✅ Security (invalid token rejection)

#### test_repository_info.py (New - 2026-01-21)
- ✅ `list_allowed_repositories` tool
- ✅ `check_repository_access` tool
- ✅ Repository permission validation
- ✅ Capability checking

### Regression Tests

#### test_return_type_annotation_bug.py
- ✅ Scans all tool files for return type annotations
- ✅ Fails if any `@mcp.tool` function has `-> Type` annotation
- ✅ Prevents FastMCP 2.x + MCPJam incompatibility

## Expected Results

When all tests pass:

```
================================================================================
TEST SUMMARY
================================================================================
Unit Tests          :  0/ 0 SKIPPED
Integration Tests   :  3/ 3 PASSED
Regression Tests    :  1/ 1 PASSED

TOTAL               :  4/ 4

✅ All tests passed!
```

## Exit Codes

- `0` - All tests passed
- `1` - One or more tests failed

## Troubleshooting

### Connection Refused

If integration tests fail with "Connection refused":

1. **Check MacGyver is running**:
   ```bash
   docker ps | grep macgyver_mcp
   ```

2. **Check server logs**:
   ```bash
   docker logs macgyver_mcp
   ```

3. **Test health endpoint**:
   ```bash
   curl http://localhost:8200/healthz
   ```

4. **Verify port is correct**:
   - Default: `8200`
   - Check `docker-compose.yml` ports section

### Authentication Errors

If tests fail with "Invalid token":

1. Check tokens in `.env` file
2. Restart MacGyver after changing tokens:
   ```bash
   docker-compose restart
   ```
3. Verify token format (should be Bearer token)

### Tool Not Found

If tools are missing:

1. Check server logs for tool loading errors:
   ```bash
   docker logs macgyver_mcp | grep "Loading tools"
   ```

2. Verify tool files exist in `server/tools/`
3. Check for Python import errors
4. Ensure all tool functions use correct decorator:
   ```python
   @mcp.tool(name="tool_name", description="...")
   def tool_name(...):  # NO return type annotation!
   ```

### Regression Test Failures

If `test_return_type_annotation_bug.py` fails:

**CRITICAL**: Someone added return type annotations to tool functions!

1. Check the test output for which file/function has the violation
2. Remove the `-> Type` annotation from that function
3. Re-run tests to verify fix

Example fix:
```python
# ❌ WRONG - Will break MCPJam
@mcp.tool(name="my_tool", description="...")
def my_tool(param: str) -> Dict[str, Any]:
    return {"result": "value"}

# ✅ CORRECT - Works with MCPJam
@mcp.tool(name="my_tool", description="...")
def my_tool(param: str):
    return {"result": "value"}
```

## CI/CD Integration

Example GitHub Actions:

```yaml
name: Test MacGyver MCP

on: [push, pull_request]

jobs:
  test:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v2

      - name: Start MacGyver MCP
        run: docker-compose up -d

      - name: Wait for server
        run: sleep 10

      - name: Run tests
        run: docker exec macgyver_mcp python tests/run_tests.py
        env:
          ADMIN_TOKEN: ${{ secrets.MACGYVER_ADMIN_TOKEN }}
          DEV_TOKEN_1: ${{ secrets.MACGYVER_DEV_TOKEN }}
          VIEWER_TOKEN: ${{ secrets.MACGYVER_VIEWER_TOKEN }}
```

## Adding New Tests

### Adding a Regression Test

When you fix a bug:

1. Create `tests/regression/test_<bug_name>.py`
2. Document the bug in the file docstring:
   - What was the problem?
   - What was the root cause?
   - What was the solution?
3. Write a test that would have caught the bug
4. Ensure the test passes with your fix
5. The test will prevent the bug from returning

Example template:
```python
"""
Regression Test: <Bug Name>
============================

Bug discovered: YYYY-MM-DD
Issue: <Brief description>

PROBLEM:
  <Detailed problem description>

ROOT CAUSE:
  <Technical root cause>

SOLUTION:
  <How it was fixed>

This regression test ensures <what it prevents>.
"""

def test_<bug_name>():
    # Test implementation
    pass
```

### Adding an Integration Test

For new tools or features:

1. Create `tests/integration/test_<feature_name>.py`
2. Use the `MCPClient` class (see `test_repository_info.py`)
3. Test both success and failure cases
4. Validate response structure
5. Run test manually to verify it works
6. Add to test runner

## Notes

- Integration tests are non-destructive and safe to run on production
- No actual bug fixes are executed (only tested for access)
- Database queries are read-only for schema verification
- Tests take approximately 10-30 seconds to complete
- Debug files in `tests/debug/` are NOT run by `run_tests.py`

## Support

For issues with tests:

1. Check this README for troubleshooting
2. Review test file comments for specific test details
3. Check server logs for detailed error messages
4. Verify environment variables are set correctly
