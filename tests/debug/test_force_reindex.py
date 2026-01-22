# -*- coding: utf-8 -*-
"""Force re-index to store data as proper JSONB (not JSON string)"""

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


async def force_reindex():
    """Force rebuild of index to store as proper JSONB"""

    async with httpx.AsyncClient(timeout=300.0) as client:
        # Initialize session
        init = await client.post(
            MCP_URL,
            json={"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {"capabilities": {}}},
            headers={"Authorization": f"Bearer {AUTH_TOKEN}"}
        )
        init_response = init.json()
        if "error" in init_response:
            print(f"Error: {init_response['error']}")
            return
        session_id = init_response["result"]["meta"]["sessionId"]

        print(f"Session ID: {session_id}")
        print(f"\nForce rebuilding index for: {TEST_REPO}")
        print("This will take 30-60 seconds...")

        # Force rebuild
        result = await client.post(
            MCP_URL,
            json={
                "jsonrpc": "2.0",
                "id": 2,
                "method": "tools/call",
                "params": {
                    "name": "index_repository",
                    "arguments": {
                        "repository": TEST_REPO,
                        "force": True
                    }
                }
            },
            headers={
                "Authorization": f"Bearer {AUTH_TOKEN}",
                "X-Session-Id": session_id
            }
        )

        response = result.json()

        if "result" in response:
            data = response["result"]["content"][0]["text"]
            parsed = json.loads(data)

            print("\n" + "="*80)
            print("✅ INDEX REBUILT SUCCESSFULLY")
            print("="*80)
            print(json.dumps(parsed, indent=2))
            print("\nIndex is now stored as proper JSONB (not JSON string)")
        else:
            print("\n❌ ERROR:")
            print(json.dumps(response, indent=2))


if __name__ == "__main__":
    try:
        asyncio.run(force_reindex())
    except AttributeError:
        # Python 3.6 compatibility
        loop = asyncio.get_event_loop()
        loop.run_until_complete(force_reindex())
