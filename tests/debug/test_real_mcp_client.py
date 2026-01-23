"""
REAL MCP CLIENT TEST - Like MCPJam uses
=========================================
Direct HTTP connection to MCP server, no proxy
"""

import asyncio
import httpx
import json

MCP_URL = "http://localhost:8200/mcp"
AUTH_TOKEN = "macgyver_admin_change_this_secure_token"

class HTTPClientTransport:
    """HTTP transport for MCP"""

    def __init__(self, url: str, auth_token: str):
        self.url = url
        self.auth_token = auth_token
        self.client = None
        self.session_id = None

    async def __aenter__(self):
        self.client = httpx.AsyncClient(timeout=30.0)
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

async def test_list_allowed_repositories():
    """Test the actual tool call"""
    print("="*80)
    print("REAL MCP CLIENT TEST - list_allowed_repositories")
    print("="*80)

    async with HTTPClientTransport(MCP_URL, AUTH_TOKEN) as transport:

        # Step 1: Initialize
        print("\n[1] Initializing session...")
        init_response = await transport.send_message({
            "jsonrpc": "2.0",
            "id": 1,
            "method": "initialize",
            "params": {
                "protocolVersion": "2024-11-05",
                "capabilities": {},
                "clientInfo": {
                    "name": "test-client",
                    "version": "1.0.0"
                }
            }
        })
        print(f"OK Session ID: {transport.session_id}")
        print(f"OK Server: {init_response['result']['serverInfo']['name']}")

        # Step 2: List tools
        print("\n[2] Listing tools...")
        tools_response = await transport.send_message({
            "jsonrpc": "2.0",
            "id": 2,
            "method": "tools/list",
            "params": {}
        })

        tools = tools_response['result']['tools']
        print(f"OK Found {len(tools)} tools:")
        for tool in tools:
            print(f"  - {tool['name']}")

        # Step 3: Call list_allowed_repositories
        print("\n[3] Calling list_allowed_repositories...")
        call_response = await transport.send_message({
            "jsonrpc": "2.0",
            "id": 3,
            "method": "tools/call",
            "params": {
                "name": "list_allowed_repositories",
                "arguments": {}
            }
        })

        print("\n" + "="*80)
        print("RESULT FROM MCP SERVER:")
        print("="*80)

        if "result" in call_response:
            result = call_response["result"]

            # Check for error
            if result.get("isError"):
                print("ERROR:")
                for content in result.get("content", []):
                    print(content.get("text", ""))
                return False

            # Parse the actual data
            if "structuredContent" in result:
                data = result["structuredContent"]
                print(json.dumps(data, indent=2))

                # Verify data
                if data.get("status") == "success" and data.get("count", 0) > 0:
                    print("\nSUCCESS: Got repository data!")
                    return True
                else:
                    print("\nFAIL: Empty or invalid response")
                    return False
            else:
                # Try parsing text content
                for content in result.get("content", []):
                    if content.get("type") == "text":
                        text = content.get("text", "")
                        try:
                            data = json.loads(text)
                            print(json.dumps(data, indent=2))

                            if data.get("status") == "success" and data.get("count", 0) > 0:
                                print("\nSUCCESS: Got repository data!")
                                return True
                        except:
                            print(text)

                print("\nFAIL: Could not parse response")
                return False
        else:
            print("ERROR: No result in response")
            print(json.dumps(call_response, indent=2))
            return False

if __name__ == "__main__":
    result = asyncio.run(test_list_allowed_repositories())
    print("\n" + "="*80)
    if result:
        print("TEST PASSED - list_allowed_repositories WORKS")
    else:
        print("TEST FAILED - list_allowed_repositories BROKEN")
    print("="*80)
    exit(0 if result else 1)
