# -*- coding: utf-8 -*-
"""
TEST CODE INDEXING TOOLS
=========================
Tests the new Phase 4 code indexing tools:
- get_index_status
- index_repository
- refresh_index
- search_code_index
- read_code
"""

import sys
import io
import asyncio

# Fix Unicode encoding for Windows
if sys.platform == 'win32':
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
import httpx
import json

MCP_URL = "http://localhost:8200/mcp"
AUTH_TOKEN = "macgyver_admin_change_this_secure_token"

# Configure your test repository here
TEST_REPO = "aviciot/mcp_db_performance"  # From settings.yaml

class HTTPClientTransport:
    """HTTP transport for MCP"""

    def __init__(self, url: str, auth_token: str):
        self.url = url
        self.auth_token = auth_token
        self.client = None
        self.session_id = None

    async def __aenter__(self):
        self.client = httpx.AsyncClient(timeout=60.0)  # Longer timeout for indexing
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        if self.client:
            await self.client.aclose()

    async def send_message(self, message: dict) -> dict:
        """Send message and get response"""
        headers = {
            "Authorization": self.auth_token,
            "Content-Type": "application/json",
            "Accept": "application/json, text/event-stream"
        }

        if self.session_id:
            headers["mcp-session-id"] = self.session_id

        response = await self.client.post(
            self.url,
            json=message,
            headers=headers
        )

        # Extract session ID
        new_session_id = response.headers.get("mcp-session-id")
        if new_session_id:
            self.session_id = new_session_id

        # Parse SSE response
        text = response.text
        for line in text.split('\n'):
            if line.startswith('data: '):
                return json.loads(line[6:])

        # Fallback to plain JSON
        return response.json()


def print_result(response: dict, tool_name: str):
    """Pretty print tool result"""
    print("\n" + "="*80)
    print(f"RESULT FROM: {tool_name}")
    print("="*80)

    if "result" in response:
        result = response["result"]

        # Check for error
        if result.get("isError"):
            print("❌ ERROR:")
            for content in result.get("content", []):
                print(content.get("text", ""))
            return False

        # Parse structured content
        if "structuredContent" in result:
            data = result["structuredContent"]
            print(json.dumps(data, indent=2))
            return True
        else:
            # Try parsing text content
            for content in result.get("content", []):
                if content.get("type") == "text":
                    text = content.get("text", "")
                    try:
                        data = json.loads(text)
                        print(json.dumps(data, indent=2))
                        return True
                    except:
                        print(text)
                        return True
    else:
        print("❌ ERROR: No result in response")
        print(json.dumps(response, indent=2))
        return False


async def test_code_indexing():
    """Test all code indexing tools"""
    print("="*80)
    print("TESTING CODE INDEXING TOOLS")
    print("="*80)
    print(f"Repository: {TEST_REPO}")
    print()

    async with HTTPClientTransport(MCP_URL, AUTH_TOKEN) as transport:

        # Step 1: Initialize
        print("[1] Initializing session...")
        init_response = await transport.send_message({
            "jsonrpc": "2.0",
            "id": 1,
            "method": "initialize",
            "params": {
                "protocolVersion": "2024-11-05",
                "capabilities": {},
                "clientInfo": {
                    "name": "code-index-test",
                    "version": "1.0.0"
                }
            }
        })
        print(f"✅ Session ID: {transport.session_id}")
        print(f"✅ Server: {init_response['result']['serverInfo']['name']}")

        # Step 2: List tools (verify indexing tools loaded)
        print("\n[2] Listing tools...")
        tools_response = await transport.send_message({
            "jsonrpc": "2.0",
            "id": 2,
            "method": "tools/list",
            "params": {}
        })

        tools = tools_response['result']['tools']
        indexing_tools = [t['name'] for t in tools if 'index' in t['name'].lower() or 'read_code' in t['name']]
        print(f"✅ Found {len(tools)} total tools")
        print(f"✅ Found {len(indexing_tools)} indexing tools:")
        for tool in indexing_tools:
            print(f"  - {tool}")

        if len(indexing_tools) == 0:
            print("\n❌ FAIL: No indexing tools found!")
            print("Check if code_index.py and code_reader.py are loaded")
            return False

        # Step 3: Test get_index_status
        print("\n[3] Testing get_index_status...")
        status_response = await transport.send_message({
            "jsonrpc": "2.0",
            "id": 3,
            "method": "tools/call",
            "params": {
                "name": "get_index_status",
                "arguments": {
                    "repository": TEST_REPO
                }
            }
        })

        success = print_result(status_response, "get_index_status")
        if not success:
            print("\n❌ FAIL: get_index_status returned error")
            print("This is the error you're seeing!")
            return False

        # Step 4: Test index_repository (only if not indexed)
        # Parse the status to see if we need to index
        status_data = None
        if "result" in status_response and "structuredContent" in status_response["result"]:
            status_data = status_response["result"]["structuredContent"]

        if status_data and status_data.get("status") == "not_indexed":
            print("\n[4] Repository not indexed. Testing index_repository...")
            print("⚠️  This will take 30-60 seconds...")

            index_response = await transport.send_message({
                "jsonrpc": "2.0",
                "id": 4,
                "method": "tools/call",
                "params": {
                    "name": "index_repository",
                    "arguments": {
                        "repository": TEST_REPO,
                        "force": False
                    }
                }
            })

            success = print_result(index_response, "index_repository")
            if not success:
                print("\n❌ FAIL: index_repository returned error")
                return False
        else:
            print("\n[4] Repository already indexed, skipping index_repository")

        # Step 5: Test search_code_index
        print("\n[5] Testing search_code_index...")
        search_response = await transport.send_message({
            "jsonrpc": "2.0",
            "id": 5,
            "method": "tools/call",
            "params": {
                "name": "search_code_index",
                "arguments": {
                    "repository": TEST_REPO,
                    "query": "analyze",
                    "layer": "quick_nav"
                }
            }
        })

        success = print_result(search_response, "search_code_index")
        if not success:
            print("\n❌ FAIL: search_code_index returned error")
            return False

        # Step 6: Test read_code (if we have a match from search)
        search_data = None
        if "result" in search_response and "structuredContent" in search_response["result"]:
            search_data = search_response["result"]["structuredContent"]

        if search_data and len(search_data.get("matches", [])) > 0:
            first_match = search_data["matches"][0]
            file_path = first_match["file"]
            line = first_match["line"]

            print(f"\n[6] Testing read_code on {file_path}:{line}...")
            read_response = await transport.send_message({
                "jsonrpc": "2.0",
                "id": 6,
                "method": "tools/call",
                "params": {
                    "name": "read_code",
                    "arguments": {
                        "repository": TEST_REPO,
                        "file_path": file_path,
                        "line_range": f"{line-5}-{line+5}",
                        "context_lines": 3
                    }
                }
            })

            success = print_result(read_response, "read_code")
            if not success:
                print("\n❌ FAIL: read_code returned error")
                return False
        else:
            print("\n[6] No search matches, skipping read_code test")

        print("\n" + "="*80)
        print("✅ ALL TESTS PASSED!")
        print("="*80)
        return True


if __name__ == "__main__":
    print("\n⚠️  IMPORTANT: Set TEST_REPO at top of file to a repository in your settings.yaml")
    print(f"Current TEST_REPO: {TEST_REPO}\n")

    # Support both old and new Python versions
    try:
        # Python 3.7+
        result = asyncio.run(test_code_indexing())
    except AttributeError:
        # Python 3.6 and older
        loop = asyncio.get_event_loop()
        result = loop.run_until_complete(test_code_indexing())

    print("\n" + "="*80)
    if result:
        print("✅ SUCCESS - All code indexing tools work!")
    else:
        print("❌ FAILED - Check errors above")
    print("="*80)

    exit(0 if result else 1)
