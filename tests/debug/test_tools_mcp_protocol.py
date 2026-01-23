"""
Test MacGyver MCP Tools via MCP Protocol
=========================================
Uses MCP Python SDK to call tools properly
"""

import asyncio
import sys
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

async def test_list_allowed_repositories():
    """Test list_allowed_repositories via MCP protocol"""
    print("="*80)
    print("TEST: list_allowed_repositories")
    print("="*80)

    server_params = StdioServerParameters(
        command="docker",
        args=[
            "exec",
            "-i",
            "macgyver_mcp",
            "python",
            "-c",
            "import sys; sys.path.insert(0, '/app'); from mcp_app import mcp; from server import app; import asyncio; asyncio.run(mcp.run_stdio())"
        ],
        env={
            "AUTH_TOKEN": "macgyver_admin_change_this_secure_token"
        }
    )

    async with stdio_client(server_params) as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()

            # List tools
            tools = await session.list_tools()
            print(f"\nAvailable tools: {[t.name for t in tools.tools]}")

            # Call list_allowed_repositories
            result = await session.call_tool("list_allowed_repositories", {})
            print(f"\nResult:\n{result.content}")

            return result

async def test_check_repository_access():
    """Test check_repository_access via MCP protocol"""
    print("\n" + "="*80)
    print("TEST: check_repository_access")
    print("="*80)

    server_params = StdioServerParameters(
        command="docker",
        args=[
            "exec",
            "-i",
            "macgyver_mcp",
            "python",
            "-c",
            "import sys; sys.path.insert(0, '/app'); from mcp_app import mcp; from server import app; import asyncio; asyncio.run(mcp.run_stdio())"
        ],
        env={
            "AUTH_TOKEN": "macgyver_admin_change_this_secure_token"
        }
    )

    async with stdio_client(server_params) as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()

            # Call check_repository_access
            result = await session.call_tool(
                "check_repository_access",
                {"repository": "aviciot/mcp_db_performance"}
            )
            print(f"\nResult:\n{result.content}")

            return result

async def main():
    """Run all tests"""
    print("MacGyver MCP Tool Tests via MCP Protocol")
    print("="*80)

    try:
        result1 = await test_list_allowed_repositories()
        result2 = await test_check_repository_access()

        print("\n" + "="*80)
        print("ALL TESTS COMPLETED")
        print("="*80)

    except Exception as e:
        print(f"\nERROR: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)

if __name__ == "__main__":
    asyncio.run(main())
