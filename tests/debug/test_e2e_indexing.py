# -*- coding: utf-8 -*-
"""
END-TO-END CODE INDEXING TEST
==============================
Complete workflow test:
1. Clear existing index
2. Build fresh index from GitHub
3. Verify index status
4. Test search functionality
5. Test code reading
"""

import sys
import io
import asyncio
import httpx
import json
import time

# Fix Unicode encoding for Windows
if sys.platform == 'win32':
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

MCP_URL = "http://localhost:8200/mcp"
AUTH_TOKEN = "macgyver_admin_change_this_secure_token"
TEST_REPO = "aviciot/mcp_db_performance"


class MCPClient:
    """Simple MCP client for testing"""

    def __init__(self, url, token):
        self.url = url
        self.token = token
        self.session_id = None
        self.request_id = 0

    async def initialize(self):
        """Initialize session"""
        async with httpx.AsyncClient(timeout=300.0) as client:
            response = await client.post(
                self.url,
                json={
                    "jsonrpc": "2.0",
                    "id": self._next_id(),
                    "method": "initialize",
                    "params": {"capabilities": {}}
                },
                headers={
                    "Authorization": f"Bearer {self.token}",
                    "Accept": "application/json, text/event-stream"
                }
            )
            result = response.json()
            if "error" in result:
                raise Exception(f"Initialize failed: {result['error']}")
            self.session_id = result["result"]["meta"]["sessionId"]
            return result["result"]

    async def call_tool(self, tool_name, arguments=None):
        """Call an MCP tool"""
        async with httpx.AsyncClient(timeout=300.0) as client:
            response = await client.post(
                self.url,
                json={
                    "jsonrpc": "2.0",
                    "id": self._next_id(),
                    "method": "tools/call",
                    "params": {
                        "name": tool_name,
                        "arguments": arguments or {}
                    }
                },
                headers={
                    "Authorization": f"Bearer {self.token}",
                    "X-Session-Id": self.session_id,
                    "Accept": "application/json, text/event-stream"
                }
            )
            result = response.json()
            if "error" in result:
                return {"error": result["error"]["message"]}

            # Parse the content
            content = result["result"]["content"][0]["text"]
            return json.loads(content)

    def _next_id(self):
        self.request_id += 1
        return self.request_id


def clear_index_from_db():
    """Clear existing index from PostgreSQL via Docker"""
    print("\n" + "="*80)
    print("STEP 1: CLEARING EXISTING INDEX")
    print("="*80)

    try:
        import subprocess

        # Use psql via Docker to clear index
        result = subprocess.run([
            "docker-compose", "exec", "-T", "macgyver_mcp",
            "python", "-c",
            f"import asyncio; "
            f"import asyncpg; "
            f"async def clear(): "
            f"  conn = await asyncpg.connect("
            f"    host='host.docker.internal', port=5435, "
            f"    database='omni', user='omni', password='omni'); "
            f"  result = await conn.execute("
            f"    'DELETE FROM macgyver.code_index WHERE repository_id IN "
            f"    (SELECT id FROM macgyver.repositories WHERE full_name = $1)', "
            f"    '{TEST_REPO}'); "
            f"  await conn.close(); "
            f"  print(result); "
            f"asyncio.run(clear())"
        ], capture_output=True, text=True, timeout=10)

        if result.returncode == 0:
            print(f"✅ Cleared existing index")
        else:
            print(f"⚠️  Could not clear index: {result.stderr}")

    except Exception as e:
        print(f"⚠️  Could not clear index (will rebuild anyway): {e}")


async def run_e2e_test():
    """Run complete end-to-end test"""

    print("\n" + "="*80)
    print("END-TO-END CODE INDEXING TEST")
    print("="*80)
    print(f"Repository: {TEST_REPO}")
    print(f"MCP Server: {MCP_URL}")

    # Clear existing index (not async)
    clear_index_from_db()

    # Initialize client
    client = MCPClient(MCP_URL, AUTH_TOKEN)

    print("\n" + "="*80)
    print("STEP 2: INITIALIZING SESSION")
    print("="*80)

    init_result = await client.initialize()
    print(f"✅ Session ID: {client.session_id}")
    print(f"✅ Server: {init_result['serverInfo']['name']}")

    # Step 1: Check status (should be not_indexed)
    print("\n" + "="*80)
    print("STEP 3: CHECK INDEX STATUS (should be NOT INDEXED)")
    print("="*80)

    status1 = await client.call_tool("get_index_status", {"repository": TEST_REPO})
    print(json.dumps(status1, indent=2))

    if status1.get("status") == "not_indexed":
        print("✅ Confirmed: Repository not indexed")
    else:
        print("⚠️  Warning: Repository shows as indexed")

    # Step 2: Build index
    print("\n" + "="*80)
    print("STEP 4: BUILD INDEX (this will take 30-60 seconds)")
    print("="*80)

    start_time = time.time()

    index_result = await client.call_tool(
        "index_repository",
        {"repository": TEST_REPO, "force": True}
    )

    elapsed = time.time() - start_time

    print(json.dumps(index_result, indent=2))

    if "error" in index_result:
        print(f"\n❌ INDEX FAILED: {index_result['error']}")
        return False

    print(f"\n✅ INDEX BUILT SUCCESSFULLY in {elapsed:.1f} seconds")
    print(f"   - Files: {index_result.get('file_count')}")
    print(f"   - Functions: {index_result.get('function_count')}")
    print(f"   - Classes: {index_result.get('class_count')}")
    print(f"   - Lines: {index_result.get('line_count')}")
    print(f"   - Size: {index_result.get('index_size_kb')} KB")
    print(f"   - Cost: {index_result.get('cost')}")

    # Step 3: Check status again (should be indexed)
    print("\n" + "="*80)
    print("STEP 5: VERIFY INDEX STATUS (should be INDEXED)")
    print("="*80)

    status2 = await client.call_tool("get_index_status", {"repository": TEST_REPO})
    print(json.dumps(status2, indent=2))

    if status2.get("status") == "indexed":
        print("✅ Confirmed: Repository indexed successfully")
    else:
        print(f"❌ ERROR: Expected 'indexed', got '{status2.get('status')}'")
        return False

    # Step 4: Test search
    print("\n" + "="*80)
    print("STEP 6: TEST SEARCH (search for 'query')")
    print("="*80)

    search_result = await client.call_tool(
        "search_code_index",
        {
            "repository": TEST_REPO,
            "query": "query",
            "layer": "quick_nav"
        }
    )

    if "error" in search_result:
        print(f"❌ SEARCH FAILED: {search_result['error']}")
        return False

    print(f"✅ Found {search_result.get('match_count')} matches")

    # Show first 3 matches
    for i, match in enumerate(search_result.get("matches", [])[:3], 1):
        print(f"\n  Match {i}:")
        print(f"    Type: {match['type']}")
        print(f"    Name: {match['name']}")
        print(f"    File: {match['file']}")
        print(f"    Line: {match['line']}")

    if search_result.get('match_count', 0) > 3:
        print(f"\n  ... and {search_result['match_count'] - 3} more matches")

    # Step 5: Test code reading
    print("\n" + "="*80)
    print("STEP 7: TEST CODE READING")
    print("="*80)

    if search_result.get("matches"):
        first_match = search_result["matches"][0]
        file_path = first_match["file"]
        line = first_match["line"]

        print(f"Reading: {file_path}:{line}")

        read_result = await client.call_tool(
            "read_code",
            {
                "repository": TEST_REPO,
                "file_path": file_path,
                "start_line": line,
                "end_line": line + 10,
                "context_lines": 3
            }
        )

        if "error" in read_result:
            print(f"❌ READ FAILED: {read_result['error']}")
            return False

        print(f"✅ Read {read_result.get('showing_lines')} of {read_result.get('total_lines')} lines")
        print("\nCode Preview:")
        print("-" * 80)
        # Show first 15 lines of code
        code_lines = read_result.get("code", "").split("\n")[:15]
        for line in code_lines:
            print(line)
        if len(read_result.get("code", "").split("\n")) > 15:
            print("... (truncated)")
        print("-" * 80)

    # Final validation
    print("\n" + "="*80)
    print("STEP 8: FINAL VALIDATION")
    print("="*80)

    # Verify index is still valid
    final_status = await client.call_tool("get_index_status", {"repository": TEST_REPO})

    checks = {
        "Index exists": final_status.get("status") == "indexed",
        "Has files": final_status.get("file_count", 0) > 0,
        "Has functions": final_status.get("function_count", 0) > 0,
        "Not stale": final_status.get("commits_behind", 1) == 0,
        "Search working": search_result.get("match_count", 0) > 0,
        "Read working": "code" in read_result
    }

    all_passed = all(checks.values())

    print("\nValidation Checks:")
    for check, passed in checks.items():
        status = "✅" if passed else "❌"
        print(f"  {status} {check}")

    print("\n" + "="*80)
    if all_passed:
        print("✅ ALL TESTS PASSED - INDEXING SYSTEM FULLY FUNCTIONAL")
    else:
        print("❌ SOME TESTS FAILED - SEE DETAILS ABOVE")
    print("="*80)

    return all_passed


if __name__ == "__main__":
    try:
        result = asyncio.run(run_e2e_test())
        sys.exit(0 if result else 1)
    except AttributeError:
        # Python 3.6 compatibility
        loop = asyncio.get_event_loop()
        result = loop.run_until_complete(run_e2e_test())
        sys.exit(0 if result else 1)
    except Exception as e:
        print(f"\n❌ TEST FAILED WITH EXCEPTION: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
