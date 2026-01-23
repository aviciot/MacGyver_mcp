"""
Comprehensive Test Suite for MacGyver MCP
==========================================
Tests all functionality step-by-step
"""

import sys
import asyncio
import json

# Test configuration
MCP_URL = "http://localhost:8200"
ADMIN_TOKEN = "macgyver_admin_change_this_secure_token"

async def test_list_allowed_repositories():
    """Test 1: List allowed repositories"""
    print("\n" + "="*80)
    print("TEST 1: list_allowed_repositories")
    print("="*80)

    # For FastMCP 2.x HTTP, we need to use SSE client
    # But for testing, let's use direct HTTP requests with proper endpoints
    import httpx

    # Try MCP protocol endpoint
    async with httpx.AsyncClient() as client:
        # FastMCP 2.x uses /sse endpoint for MCP protocol
        try:
            # First, initialize session
            init_response = await client.post(
                f"{MCP_URL}/messages",
                headers={
                    "Authorization": ADMIN_TOKEN,
                    "Content-Type": "application/json"
                },
                json={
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
            )
            print(f"Initialize response: {init_response.status_code}")
            if init_response.status_code == 200:
                print(f"Response: {init_response.text}")

            # List tools
            tools_response = await client.post(
                f"{MCP_URL}/messages",
                headers={
                    "Authorization": ADMIN_TOKEN,
                    "Content-Type": "application/json"
                },
                json={
                    "jsonrpc": "2.0",
                    "id": 2,
                    "method": "tools/list",
                    "params": {}
                }
            )
            print(f"\nList tools response: {tools_response.status_code}")
            if tools_response.status_code == 200:
                tools_data = tools_response.json()
                print(f"Available tools: {json.dumps(tools_data, indent=2)}")

            # Call list_allowed_repositories
            call_response = await client.post(
                f"{MCP_URL}/messages",
                headers={
                    "Authorization": ADMIN_TOKEN,
                    "Content-Type": "application/json"
                },
                json={
                    "jsonrpc": "2.0",
                    "id": 3,
                    "method": "tools/call",
                    "params": {
                        "name": "list_allowed_repositories",
                        "arguments": {}
                    }
                }
            )
            print(f"\nCall tool response: {call_response.status_code}")
            if call_response.status_code == 200:
                result = call_response.json()
                print(f"Result: {json.dumps(result, indent=2)}")
                return result
            else:
                print(f"Error: {call_response.text}")
                return None

        except Exception as e:
            print(f"Error during test: {e}")
            import traceback
            traceback.print_exc()
            return None

async def test_check_repository_access_valid():
    """Test 2: Check access for valid repository"""
    print("\n" + "="*80)
    print("TEST 2: check_repository_access (valid repo)")
    print("="*80)

    import httpx
    async with httpx.AsyncClient() as client:
        try:
            response = await client.post(
                f"{MCP_URL}/messages",
                headers={
                    "Authorization": ADMIN_TOKEN,
                    "Content-Type": "application/json"
                },
                json={
                    "jsonrpc": "2.0",
                    "id": 4,
                    "method": "tools/call",
                    "params": {
                        "name": "check_repository_access",
                        "arguments": {
                            "repository": "aviciot/mcp_db_performance",
                            "action": "analyze"
                        }
                    }
                }
            )
            print(f"Response: {response.status_code}")
            if response.status_code == 200:
                result = response.json()
                print(f"Result: {json.dumps(result, indent=2)}")
                return result
            else:
                print(f"Error: {response.text}")
                return None
        except Exception as e:
            print(f"Error: {e}")
            return None

async def test_check_repository_access_invalid():
    """Test 3: Check access for invalid repository"""
    print("\n" + "="*80)
    print("TEST 3: check_repository_access (invalid repo)")
    print("="*80)

    import httpx
    async with httpx.AsyncClient() as client:
        try:
            response = await client.post(
                f"{MCP_URL}/messages",
                headers={
                    "Authorization": ADMIN_TOKEN,
                    "Content-Type": "application/json"
                },
                json={
                    "jsonrpc": "2.0",
                    "id": 5,
                    "method": "tools/call",
                    "params": {
                        "name": "check_repository_access",
                        "arguments": {
                            "repository": "facebook/react",
                            "action": "fix"
                        }
                    }
                }
            )
            print(f"Response: {response.status_code}")
            if response.status_code == 200:
                result = response.json()
                print(f"Result: {json.dumps(result, indent=2)}")
                return result
            else:
                print(f"Error: {response.text}")
                return None
        except Exception as e:
            print(f"Error: {e}")
            return None

async def test_authentication_missing():
    """Test 4: Authentication - missing token"""
    print("\n" + "="*80)
    print("TEST 4: Authentication (missing token)")
    print("="*80)

    import httpx
    async with httpx.AsyncClient() as client:
        try:
            response = await client.post(
                f"{MCP_URL}/messages",
                headers={
                    "Content-Type": "application/json"
                },
                json={
                    "jsonrpc": "2.0",
                    "id": 6,
                    "method": "tools/list",
                    "params": {}
                }
            )
            print(f"Response: {response.status_code}")
            print(f"Result: {response.text}")
            return response.status_code == 401
        except Exception as e:
            print(f"Error: {e}")
            return False

async def test_authentication_invalid():
    """Test 5: Authentication - invalid token"""
    print("\n" + "="*80)
    print("TEST 5: Authentication (invalid token)")
    print("="*80)

    import httpx
    async with httpx.AsyncClient() as client:
        try:
            response = await client.post(
                f"{MCP_URL}/messages",
                headers={
                    "Authorization": "invalid_token_12345",
                    "Content-Type": "application/json"
                },
                json={
                    "jsonrpc": "2.0",
                    "id": 7,
                    "method": "tools/list",
                    "params": {}
                }
            )
            print(f"Response: {response.status_code}")
            print(f"Result: {response.text}")
            return response.status_code == 403
        except Exception as e:
            print(f"Error: {e}")
            return False

async def run_all_tests():
    """Run all tests"""
    print("="*80)
    print("MACGYVER MCP COMPREHENSIVE TEST SUITE")
    print("="*80)

    results = {}

    # Test 1: List allowed repositories
    result1 = await test_list_allowed_repositories()
    results['list_allowed_repositories'] = result1 is not None

    # Test 2: Check valid repo access
    result2 = await test_check_repository_access_valid()
    results['check_valid_repo'] = result2 is not None

    # Test 3: Check invalid repo access
    result3 = await test_check_repository_access_invalid()
    results['check_invalid_repo'] = result3 is not None

    # Test 4: Missing auth
    result4 = await test_authentication_missing()
    results['auth_missing'] = result4

    # Test 5: Invalid auth
    result5 = await test_authentication_invalid()
    results['auth_invalid'] = result5

    # Summary
    print("\n" + "="*80)
    print("TEST SUMMARY")
    print("="*80)
    for test_name, passed in results.items():
        status = "[PASS]" if passed else "[FAIL]"
        print(f"{status} - {test_name}")

    all_passed = all(results.values())
    print("\n" + "="*80)
    if all_passed:
        print("ALL TESTS PASSED!")
    else:
        print("SOME TESTS FAILED")
    print("="*80)

    return all_passed

if __name__ == "__main__":
    asyncio.run(run_all_tests())
