# -*- coding: utf-8 -*-
"""
TEST CODE EXPLORER TOOLS
========================
Test the new free-form code exploration tools.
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
    async with httpx.AsyncClient(timeout=60.0) as client:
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


async def test_code_explorer():
    """Test the code exploration tools"""

    print("\n" + "="*80)
    print("TESTING CODE EXPLORER TOOLS")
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
                        "name": "explorer-test",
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

    # Test 1: Ask about code
    print("[2] Testing ask_about_code...")
    questions = [
        "How is query history tracked?",
        "Where is feedback stored?",
        "What handles database connections?"
    ]

    for i, question in enumerate(questions, 1):
        print(f"\n  Question {i}: '{question}'")
        result = await call_mcp_tool(
            session_id,
            "ask_about_code",
            {"repository": TEST_REPO, "question": question}
        )

        if "error" in result:
            print(f"  ❌ Error: {result['error']}")
        else:
            print(f"  ✅ Found {result['matches_found']} matches")
            print(f"  Summary: {result['summary']}")

            if result.get('relevant_code'):
                top_match = result['relevant_code'][0]
                print(f"  Top match: {top_match['name']} in {top_match['file']}:{top_match['line']}")
                print(f"  Code snippet preview:")
                snippet_lines = top_match['code_snippet'].split('\n')[:5]
                for line in snippet_lines:
                    print(f"    {line}")

    # Test 2: Explore code structure
    print(f"\n[3] Testing explore_code_structure...")
    result = await call_mcp_tool(
        session_id,
        "explore_code_structure",
        {"repository": TEST_REPO}
    )

    if "error" in result:
        print(f"  ❌ Error: {result['error']}")
    else:
        print(f"  ✅ {result['summary']}")
        print(f"\n  Key directories:")
        for dir_name, dir_info in list(result['directories'].items())[:5]:
            print(f"    {dir_name}:")
            print(f"      Files: {dir_info['file_count']}, Functions: {dir_info['function_count']}, Classes: {dir_info['class_count']}")

        if result.get('key_components'):
            print(f"\n  Key components:")
            for comp in result['key_components'][:5]:
                print(f"    {comp['file']} - {comp['functions']} functions, {comp['classes']} classes")

    # Test 3: Focused exploration
    print(f"\n[4] Testing focused exploration (tools focus)...")
    result = await call_mcp_tool(
        session_id,
        "explore_code_structure",
        {"repository": TEST_REPO, "focus": "tools"}
    )

    if "error" in result:
        print(f"  ❌ Error: {result['error']}")
    else:
        print(f"  ✅ Filtered by: {result.get('filtered_by')}")
        print(f"  Found {len(result.get('key_components', []))} key components in 'tools'")
        if result.get('key_components'):
            for comp in result['key_components'][:3]:
                print(f"    {comp['file']}")

    # Final summary
    print("\n" + "="*80)
    print("✅ CODE EXPLORER TESTS COMPLETE")
    print("="*80)

    return True


if __name__ == "__main__":
    try:
        result = asyncio.run(test_code_explorer())
        sys.exit(0 if result else 1)
    except AttributeError:
        loop = asyncio.get_event_loop()
        result = loop.run_until_complete(test_code_explorer())
        sys.exit(0 if result else 1)
    except Exception as e:
        print(f"\n❌ TEST FAILED: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
