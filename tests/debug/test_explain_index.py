# -*- coding: utf-8 -*-
"""
TEST EXPLAIN_INDEX TOOL
========================
Test the new user-friendly index explanation tool.
"""

import sys
import io
import asyncio
import httpx
import json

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
    return json.loads(text)


async def call_mcp_tool(session_id: str, tool_name: str, arguments: dict):
    """Call an MCP tool"""
    async with httpx.AsyncClient(timeout=30.0) as client:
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

        content = result["result"]["content"][0]["text"]
        return json.loads(content)


def print_explanation(explanation: dict):
    """Pretty print the explanation"""
    print("\n" + "="*80)
    print("INDEX EXPLANATION")
    print("="*80)

    print(f"\nRepository: {explanation['repository']}")
    print(f"\n{explanation['summary']}")

    if explanation.get('details'):
        print("\n" + "-"*80)
        print("DETAILS")
        print("-"*80)
        details = explanation['details']
        print(f"  Last Indexed: {details['last_indexed']}")
        print(f"  Indexed Commit: {details['indexed_commit']}")
        print(f"  Latest Commit: {details['latest_commit']}")
        print(f"  Commits Behind: {details['commits_behind']}")
        print(f"\n  Statistics:")
        stats = details['statistics']
        print(f"    Files: {stats['files']}")
        print(f"    Functions: {stats['functions']}")
        print(f"    Index Size: {stats['index_size']}")
        print(f"\n  Status: {details['status']}")

    print("\n" + "-"*80)
    print("HOW TO REINDEX")
    print("-"*80)

    for key, info in explanation['how_to_reindex'].items():
        title = key.replace('_', ' ').title()
        print(f"\n{title}:")
        print(f"  Tool: {info['tool']}")
        print(f"  Command: {info['command']}")
        print(f"  Description: {info['description']}")
        if 'when_to_use' in info:
            print(f"  When to use: {info['when_to_use']}")
        if 'priority' in info:
            print(f"  Priority: {info['priority']}")
        if 'cost' in info:
            print(f"  Cost: {info['cost']}")
        if 'what_it_does' in info:
            print(f"  What it does:")
            for item in info['what_it_does']:
                print(f"    - {item}")

    print("\n" + "-"*80)
    print("AVAILABLE OPERATIONS")
    print("-"*80)
    for op in explanation['available_operations']:
        print(f"  • {op}")

    print("\n" + "="*80)


async def test_explain_index():
    """Test the explain_index tool"""

    print("\n" + "="*80)
    print("TESTING EXPLAIN_INDEX TOOL")
    print("="*80)
    print(f"Repository: {TEST_REPO}\n")

    # Initialize session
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
                        "name": "explain-test",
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
        session_id = init_response.headers.get("mcp-session-id")
        print(f"✅ Session ID: {session_id}\n")

    # Test explain_index
    print("[2] Calling explain_index...")
    explanation = await call_mcp_tool(session_id, "explain_index", {"repository": TEST_REPO})

    if "error" in explanation:
        print(f"\n❌ ERROR: {explanation['error']}")
        return False

    # Print the explanation
    print_explanation(explanation)

    print("\n✅ Test completed successfully!")
    return True


if __name__ == "__main__":
    try:
        result = asyncio.run(test_explain_index())
        sys.exit(0 if result else 1)
    except AttributeError:
        loop = asyncio.get_event_loop()
        result = loop.run_until_complete(test_explain_index())
        sys.exit(0 if result else 1)
    except Exception as e:
        print(f"\n❌ TEST FAILED: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
