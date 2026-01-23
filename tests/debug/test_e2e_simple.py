# -*- coding: utf-8 -*-
"""
SIMPLE END-TO-END TEST
======================
Uses the same proven client code as test_code_indexing.py
but adds force rebuild to test from scratch.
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


def parse_sse_response(text: str):
    """Parse Server-Sent Events response"""
    for line in text.split('\n'):
        if line.startswith('data: '):
            return json.loads(line[6:])
    # Fallback - try parsing as plain JSON
    return json.loads(text)


async def call_mcp_tool(session_id: str, tool_name: str, arguments: dict):
    """Call an MCP tool"""
    async with httpx.AsyncClient(timeout=300.0) as client:
        response = await client.post(
            MCP_URL,
            json={
                "jsonrpc": "2.0",
                "id": tool_name,
                "method": "tools/call",
                "params": {
                    "name": tool_name,
                    "arguments": arguments
                }
            },
            headers={
                "Authorization": f"Bearer {AUTH_TOKEN}",
                "mcp-session-id": session_id,
                "Content-Type": "application/json",
                "Accept": "application/json, text/event-stream"
            }
        )

        result = parse_sse_response(response.text)

        if "error" in result:
            return {"error": result["error"]["message"]}

        # Parse the content
        content = result["result"]["content"][0]["text"]
        try:
            return json.loads(content)
        except json.JSONDecodeError as e:
            # Content might already be a dict or have extra formatting
            print(f"Warning: JSON parse error: {e}")
            print(f"Content type: {type(content)}")
            print(f"Content preview: {content[:200] if len(content) > 200 else content}")
            # Try returning content as-is if it looks like a dict
            if isinstance(content, dict):
                return content
            raise


async def test_e2e():
    """Run E2E test"""

    print("\n" + "="*80)
    print("END-TO-END CODE INDEXING TEST")
    print("="*80)
    print(f"Repository: {TEST_REPO}")
    print(f"MCP Server: {MCP_URL}\n")

    # [1] Initialize session
    print("[1] Initializing session...")
    async with httpx.AsyncClient(timeout=30.0) as client:
        init_response = await client.post(
            MCP_URL,
            json={
                "jsonrpc": "2.0",
                "id": 1,
                "method": "initialize",
                "params": {
                    "protocolVersion": "2024-11-05",
                    "capabilities": {},
                    "clientInfo": {
                        "name": "e2e-test",
                        "version": "1.0.0"
                    }
                }
            },
            headers={
                "Authorization": f"Bearer {AUTH_TOKEN}",
                "Content-Type": "application/json",
                "Accept": "application/json, text/event-stream"
            }
        )

        init_result = parse_sse_response(init_response.text)

        if "error" in init_result:
            print(f"❌ Initialize failed: {init_result['error']}")
            print(f"Response: {json.dumps(init_result, indent=2)}")
            return False

        if "result" not in init_result:
            print(f"❌ Unexpected response (no result field)")
            print(f"Status: {init_response.status_code}")
            print(f"Response: {json.dumps(init_result, indent=2)}")
            return False

        # Get session ID from header
        session_id = init_response.headers.get("mcp-session-id")
        server_name = init_result["result"]["serverInfo"]["name"]

        print(f"✅ Session ID: {session_id}")
        print(f"✅ Server: {server_name}")

    # [2] Check initial status
    print(f"\n[2] Checking initial index status...")
    status1 = await call_mcp_tool(session_id, "get_index_status", {"repository": TEST_REPO})

    print(f"Status: {status1.get('status')}")
    if status1.get("status") == "indexed":
        print(f"  - Indexed at: {status1.get('indexed_at')}")
        print(f"  - Files: {status1.get('file_count')}")
        print(f"  - Functions: {status1.get('function_count')}")

    # [3] Force rebuild index
    print(f"\n[3] Building fresh index (force=True)...")
    print("⏱️  This will take 30-60 seconds...")

    start_time = time.time()

    index_result = await call_mcp_tool(
        session_id,
        "index_repository",
        {"repository": TEST_REPO, "force": True}
    )

    elapsed = time.time() - start_time

    if "error" in index_result:
        print(f"\n❌ INDEX FAILED")
        print(json.dumps(index_result, indent=2))
        return False

    print(f"\n✅ INDEX BUILT in {elapsed:.1f}s")
    print(f"  - Commit: {index_result.get('commit_hash')}")
    print(f"  - Files: {index_result.get('file_count')}")
    print(f"  - Functions: {index_result.get('function_count')}")
    print(f"  - Classes: {index_result.get('class_count')}")
    print(f"  - Lines: {index_result.get('line_count')}")
    print(f"  - Size: {index_result.get('index_size_kb')} KB")
    print(f"  - Cost: {index_result.get('cost')}")

    # [4] Verify status
    print(f"\n[4] Verifying index status...")
    status2 = await call_mcp_tool(session_id, "get_index_status", {"repository": TEST_REPO})

    if status2.get("status") != "indexed":
        print(f"❌ ERROR: Expected 'indexed', got '{status2.get('status')}'")
        return False

    print(f"✅ Status: {status2.get('status')}")
    print(f"  - Up to date: {status2.get('commits_behind') == 0}")
    print(f"  - Recommendation: {status2.get('recommendation')}")

    # [5] Test search
    print(f"\n[5] Testing search for 'query'...")
    search_result = await call_mcp_tool(
        session_id,
        "search_code_index",
        {"repository": TEST_REPO, "query": "query", "layer": "quick_nav"}
    )

    if "error" in search_result:
        print(f"❌ SEARCH FAILED: {search_result['error']}")
        return False

    match_count = search_result.get("match_count", 0)
    print(f"✅ Found {match_count} matches")

    if match_count > 0:
        print(f"\n  First 3 matches:")
        for i, match in enumerate(search_result.get("matches", [])[:3], 1):
            print(f"    {i}. {match['type']}: {match['name']} ({match['file']}:{match['line']})")

    # [6] Test code reading
    print(f"\n[6] Testing code reading...")
    if search_result.get("matches"):
        first_match = search_result["matches"][0]
        file_path = first_match["file"]
        line = first_match["line"]

        read_result = await call_mcp_tool(
            session_id,
            "read_code",
            {
                "repository": TEST_REPO,
                "file_path": file_path,
                "line_range": f"{line}-{line + 10}",
                "context_lines": 2
            }
        )

        if "error" in read_result:
            print(f"❌ READ FAILED: {read_result['error']}")
            return False

        print(f"✅ Read {read_result.get('showing_lines')} of {read_result.get('total_lines')} lines")
        print(f"  File: {file_path}")

    # [7] Test explain_index (bonus)
    print(f"\n[7] Testing explain_index (user-friendly status)...")
    explain_result = await call_mcp_tool(session_id, "explain_index", {"repository": TEST_REPO})

    if "error" not in explain_result:
        print(f"✅ Got explanation")
        print(f"  Summary: {explain_result.get('summary', '')[:80]}...")
        print(f"  Available operations: {len(explain_result.get('available_operations', []))}")

    # [8] Final validation
    print(f"\n[8] Final validation...")

    checks = {
        "Index exists": status2.get("status") == "indexed",
        "Has files": status2.get("file_count", 0) > 0,
        "Has functions": status2.get("function_count", 0) > 0,
        "Up to date": status2.get("commits_behind", 1) == 0,
        "Search works": match_count > 0,
        "Read works": "code" in read_result if match_count > 0 else True,
        "Explain works": "summary" in explain_result
    }

    all_passed = all(checks.values())

    for check, passed in checks.items():
        status = "✅" if passed else "❌"
        print(f"  {status} {check}")

    # Summary
    print("\n" + "="*80)
    if all_passed:
        print("✅ ALL TESTS PASSED - INDEXING SYSTEM FULLY FUNCTIONAL")
        print("="*80)
        print(f"\nSummary:")
        print(f"  - Repository: {TEST_REPO}")
        print(f"  - Files indexed: {index_result.get('file_count')}")
        print(f"  - Functions found: {index_result.get('function_count')}")
        print(f"  - Index time: {elapsed:.1f}s")
        print(f"  - Index size: {index_result.get('index_size_kb')} KB")
        print(f"  - Cost: $0 (no LLM tokens)")
        print(f"  - Search results: {match_count} matches")
    else:
        print("❌ SOME TESTS FAILED - SEE DETAILS ABOVE")
        print("="*80)

    return all_passed


if __name__ == "__main__":
    try:
        result = asyncio.run(test_e2e())
        sys.exit(0 if result else 1)
    except AttributeError:
        # Python 3.6 compatibility
        loop = asyncio.get_event_loop()
        result = loop.run_until_complete(test_e2e())
        sys.exit(0 if result else 1)
    except Exception as e:
        print(f"\n❌ TEST FAILED WITH EXCEPTION: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
