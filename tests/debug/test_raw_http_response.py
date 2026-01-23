"""
Test RAW HTTP Response - See actual bytes sent
"""

import httpx
import json

MCP_URL = "http://localhost:8200/mcp"
AUTH_TOKEN = "macgyver_admin_change_this_secure_token"

# Session ID from initialization
session_id = None

# Initialize
print("Initializing...")
response = httpx.post(
    MCP_URL,
    headers={
        "Authorization": AUTH_TOKEN,
        "Content-Type": "application/json",
        "Accept": "application/json, text/event-stream"
    },
    json={
        "jsonrpc": "2.0",
        "id": 1,
        "method": "initialize",
        "params": {
            "protocolVersion": "2024-11-05",
            "capabilities": {},
            "clientInfo": {"name": "test", "version": "1.0"}
        }
    }
)
session_id = response.headers.get("mcp-session-id")
print(f"Session ID: {session_id}\n")

# Call tool
print("Calling list_allowed_repositories...")
response = httpx.post(
    MCP_URL,
    headers={
        "Authorization": AUTH_TOKEN,
        "Content-Type": "application/json",
        "Accept": "application/json, text/event-stream",
        "mcp-session-id": session_id
    },
    json={
        "jsonrpc": "2.0",
        "id": 2,
        "method": "tools/call",
        "params": {
            "name": "list_allowed_repositories",
            "arguments": {}
        }
    }
)

print("="*80)
print("RAW HTTP RESPONSE:")
print("="*80)
print(f"Status: {response.status_code}")
print(f"Headers: {dict(response.headers)}")
print("\nRaw Body:")
print(response.text)
print("\n" + "="*80)

# Try to parse SSE
for line in response.text.split('\n'):
    if line.startswith('data: '):
        data = json.loads(line[6:])
        print("PARSED SSE DATA:")
        print(json.dumps(data, indent=2))

        if "result" in data:
            result = data["result"]
            print("\n\nRESULT OBJECT:")
            print(json.dumps(result, indent=2))

            if "structuredContent" in result:
                print("\n\nSTRUCTURED CONTENT:")
                print(json.dumps(result["structuredContent"], indent=2))
