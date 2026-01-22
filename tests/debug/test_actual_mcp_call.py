"""
Test ACTUAL MCP Tool Call Flow
================================
This tests the real MCP protocol call like Claude Desktop does
"""

import json
import requests
import re

def parse_sse_response(text):
    """Parse Server-Sent Events format"""
    # Look for "data: {...}" lines
    for line in text.split('\n'):
        if line.startswith('data: '):
            json_str = line[6:]  # Remove "data: " prefix
            try:
                return json.loads(json_str)
            except:
                pass
    return None

MCP_URL = "http://localhost:8200/mcp"
AUTH_TOKEN = "macgyver_admin_change_this_secure_token"

print("="*80)
print("TESTING ACTUAL MCP TOOL CALL FLOW")
print("="*80)

# Step 1: Initialize session
print("\n[STEP 1] Initialize MCP session")
print("-"*80)
init_request = {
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
}

response = requests.post(
    MCP_URL,
    headers={
        "Authorization": AUTH_TOKEN,
        "Content-Type": "application/json",
        "Accept": "application/json, text/event-stream"
    },
    json=init_request
)

print(f"Response status: {response.status_code}")
print(f"Response body: {response.text}")

# Extract session ID from response headers
session_id = response.headers.get("mcp-session-id")
print(f"Session ID: {session_id}")

# Step 2: List tools
print("\n[STEP 2] List available tools")
print("-"*80)
list_tools_request = {
    "jsonrpc": "2.0",
    "id": 2,
    "method": "tools/list",
    "params": {}
}

response = requests.post(
    MCP_URL,
    headers={
        "Authorization": AUTH_TOKEN,
        "Content-Type": "application/json",
        "Accept": "application/json, text/event-stream",
        "mcp-session-id": session_id
    },
    json=list_tools_request
)

print(f"Response status: {response.status_code}")
if response.status_code == 200:
    tools_data = parse_sse_response(response.text)
    if tools_data:
        print(f"Available tools:")
        if "result" in tools_data and "tools" in tools_data["result"]:
            for tool in tools_data["result"]["tools"]:
                print(f"  - {tool['name']}")
        else:
            print(f"Response: {json.dumps(tools_data, indent=2)}")
    else:
        print(f"Could not parse SSE response: {response.text}")
else:
    print(f"Error: {response.text}")

# Step 3: Call list_allowed_repositories
print("\n[STEP 3] Call list_allowed_repositories")
print("-"*80)
call_tool_request = {
    "jsonrpc": "2.0",
    "id": 3,
    "method": "tools/call",
    "params": {
        "name": "list_allowed_repositories",
        "arguments": {}
    }
}

print(f"Request: {json.dumps(call_tool_request, indent=2)}")
print()

response = requests.post(
    MCP_URL,
    headers={
        "Authorization": AUTH_TOKEN,
        "Content-Type": "application/json",
        "Accept": "application/json, text/event-stream",
        "mcp-session-id": session_id
    },
    json=call_tool_request
)

print(f"Response status: {response.status_code}")
print(f"Response headers: {dict(response.headers)}")
print()

if response.status_code == 200:
    result_data = parse_sse_response(response.text)
    if result_data:
        print("RESPONSE JSON:")
        print(json.dumps(result_data, indent=2))

        # Check if there's an actual result
        if "result" in result_data:
            print("\n[RESULT]")
            print("-"*80)
            if "content" in result_data["result"]:
                for content in result_data["result"]["content"]:
                    if content.get("type") == "text":
                        # Parse the text content as JSON if possible
                        text_content = content.get("text", "")
                        try:
                            parsed_content = json.loads(text_content)
                            print(json.dumps(parsed_content, indent=2))
                        except:
                            print(text_content)
            else:
                print(json.dumps(result_data["result"], indent=2))
        else:
            print("\n⚠️ WARNING: No 'result' field in response!")
    else:
        print(f"Could not parse SSE response: {response.text}")
else:
    print(f"Error response: {response.text}")

print("\n" + "="*80)
print("TEST COMPLETE")
print("="*80)
