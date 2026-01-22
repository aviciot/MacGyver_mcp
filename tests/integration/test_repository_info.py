"""
Integration Test: Repository Info Tools
========================================

Tests the repository_info tools:
- list_allowed_repositories
- check_repository_access

These tools were added 2026-01-21 to expose repository configuration
to MCP clients, allowing users to see which repositories MacGyver can
work with and what permissions it has.
"""

import asyncio
import httpx
import json
import sys
import os


MCP_URL = os.getenv("MCP_URL", "http://localhost:8200/mcp")
ADMIN_TOKEN = os.getenv("ADMIN_TOKEN", "macgyver_admin_change_this_secure_token")


class MCPClient:
    """Simple MCP client for testing"""

    def __init__(self, url: str, auth_token: str):
        self.url = url
        self.auth_token = auth_token
        self.session_id = None
        self.client = None

    async def __aenter__(self):
        self.client = httpx.AsyncClient(timeout=30.0)
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        if self.client:
            await self.client.aclose()

    async def send_message(self, message: dict):
        """Send MCP message and return response"""
        headers = {
            "Authorization": self.auth_token,
            "Content-Type": "application/json",
            "Accept": "application/json, text/event-stream"
        }

        if self.session_id:
            headers["mcp-session-id"] = self.session_id

        response = await self.client.post(self.url, json=message, headers=headers)

        # Extract session ID
        new_session_id = response.headers.get("mcp-session-id")
        if new_session_id:
            self.session_id = new_session_id

        # Parse SSE response
        for line in response.text.split('\n'):
            if line.startswith('data: '):
                return json.loads(line[6:])

        # Fallback to plain JSON
        return response.json()

    async def initialize(self):
        """Initialize MCP session"""
        return await self.send_message({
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

    async def call_tool(self, tool_name: str, arguments: dict = None):
        """Call an MCP tool"""
        return await self.send_message({
            "jsonrpc": "2.0",
            "id": 2,
            "method": "tools/call",
            "params": {
                "name": tool_name,
                "arguments": arguments or {}
            }
        })


async def test_list_allowed_repositories():
    """Test list_allowed_repositories tool"""
    print("\n" + "="*80)
    print("TEST 1: list_allowed_repositories")
    print("="*80)

    async with MCPClient(MCP_URL, ADMIN_TOKEN) as client:
        # Initialize
        print("\n[1] Initializing session...")
        init_response = await client.initialize()
        if "result" not in init_response:
            print(f"❌ FAIL: Initialize failed: {init_response}")
            return False
        print("✅ Session initialized")

        # Call list_allowed_repositories
        print("\n[2] Calling list_allowed_repositories...")
        response = await client.call_tool("list_allowed_repositories")

        # Check response structure
        if "result" not in response:
            print(f"❌ FAIL: No result in response: {response}")
            return False

        result = response["result"]

        # Extract content value
        if "content" in result:
            content = result["content"]
            if isinstance(content, list) and len(content) > 0:
                data = content[0].get("text")
                if data:
                    try:
                        data = json.loads(data)
                    except:
                        pass
            else:
                data = content
        else:
            data = result

        print(f"\n[3] Response structure: {json.dumps(data, indent=2)}")

        # Validate response
        if isinstance(data, dict):
            if "status" in data and data["status"] == "success":
                print(f"\n✅ PASS: Got {data.get('count', 0)} repositories")
                if "repositories" in data:
                    for repo in data["repositories"]:
                        print(f"  • {repo.get('repository')} - {repo.get('permissions')}")
                return True
            elif "status" in data and data["status"] == "no_repositories_configured":
                print(f"\n⚠️  WARN: No repositories configured (expected if settings.yaml is empty)")
                return True

        print(f"\n❌ FAIL: Unexpected response structure")
        return False


async def test_check_repository_access():
    """Test check_repository_access tool"""
    print("\n" + "="*80)
    print("TEST 2: check_repository_access")
    print("="*80)

    async with MCPClient(MCP_URL, ADMIN_TOKEN) as client:
        # Initialize
        print("\n[1] Initializing session...")
        await client.initialize()

        # Test with a repository that might be configured
        test_repo = "aviciot/mcp_db_performance"

        print(f"\n[2] Checking access for: {test_repo}...")
        response = await client.call_tool("check_repository_access", {"repository": test_repo})

        # Check response
        if "result" not in response:
            print(f"❌ FAIL: No result in response: {response}")
            return False

        result = response["result"]

        # Extract content value
        if "content" in result:
            content = result["content"]
            if isinstance(content, list) and len(content) > 0:
                data = content[0].get("text")
                if data:
                    try:
                        data = json.loads(data)
                    except:
                        pass
            else:
                data = content
        else:
            data = result

        print(f"\n[3] Response: {json.dumps(data, indent=2)}")

        # Validate response structure
        if isinstance(data, dict) and "status" in data:
            status = data["status"]
            if status in ["allowed", "not_allowed", "not_configured"]:
                print(f"\n✅ PASS: Got valid status: {status}")
                if status == "allowed":
                    print(f"  Permissions: {data.get('permissions')}")
                    print(f"  Capabilities: {data.get('capabilities')}")
                return True

        print(f"\n❌ FAIL: Invalid response structure")
        return False


async def run_all_tests():
    """Run all repository info tests"""
    print("\n" + "="*80)
    print("INTEGRATION TESTS: Repository Info Tools")
    print("="*80)
    print(f"MCP URL: {MCP_URL}")

    results = []

    # Test 1: list_allowed_repositories
    try:
        result = await test_list_allowed_repositories()
        results.append(("list_allowed_repositories", result))
    except Exception as e:
        print(f"\n❌ EXCEPTION in test_list_allowed_repositories: {e}")
        import traceback
        traceback.print_exc()
        results.append(("list_allowed_repositories", False))

    # Test 2: check_repository_access
    try:
        result = await test_check_repository_access()
        results.append(("check_repository_access", result))
    except Exception as e:
        print(f"\n❌ EXCEPTION in test_check_repository_access: {e}")
        import traceback
        traceback.print_exc()
        results.append(("check_repository_access", False))

    # Summary
    print("\n" + "="*80)
    print("TEST SUMMARY")
    print("="*80)

    passed = sum(1 for _, result in results if result)
    total = len(results)

    for name, result in results:
        status = "✅ PASS" if result else "❌ FAIL"
        print(f"{status} {name}")

    print(f"\nTotal: {passed}/{total} passed")

    return passed == total


if __name__ == "__main__":
    success = asyncio.run(run_all_tests())
    sys.exit(0 if success else 1)
