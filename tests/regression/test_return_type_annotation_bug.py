"""
Regression Test: Return Type Annotation Bug
============================================

Bug discovered: 2026-01-21
Issue: FastMCP 2.x with MCPJam incompatibility

PROBLEM:
  Tool functions with return type annotations like `-> Dict[str, Any]`
  were returning empty values to MCPJam clients, even though the function
  executed correctly and returned data.

ROOT CAUSE:
  FastMCP's response serialization for MCPJam fails when return type
  annotations are present on tool functions.

SOLUTION:
  Remove ALL return type annotations from @mcp.tool decorated functions.

This regression test ensures we never accidentally add return type
annotations back to tool functions.
"""

import ast
import os
from pathlib import Path


def check_tool_functions_for_return_annotations():
    """Check all tool files for return type annotations on @mcp.tool functions."""

    tools_dir = Path(__file__).parent.parent.parent / "server" / "tools"
    violations = []

    for tool_file in tools_dir.glob("*.py"):
        if tool_file.name.startswith("__"):
            continue

        with open(tool_file, 'r', encoding='utf-8') as f:
            source = f.read()

        try:
            tree = ast.parse(source)
        except SyntaxError:
            print(f"⚠️  Could not parse {tool_file.name}")
            continue

        # Find all function definitions
        for node in ast.walk(tree):
            if isinstance(node, ast.FunctionDef):
                # Check if it has a decorator that looks like @mcp.tool
                has_mcp_tool = False
                for decorator in node.decorator_list:
                    if isinstance(decorator, ast.Call):
                        if isinstance(decorator.func, ast.Attribute):
                            if decorator.func.attr == 'tool':
                                has_mcp_tool = True
                    elif isinstance(decorator, ast.Attribute):
                        if decorator.attr == 'tool':
                            has_mcp_tool = True

                # If it's an MCP tool and has return annotation, that's a violation
                if has_mcp_tool and node.returns is not None:
                    violations.append({
                        'file': tool_file.name,
                        'function': node.name,
                        'line': node.lineno,
                        'annotation': ast.unparse(node.returns)
                    })

    return violations


def test_no_return_type_annotations():
    """
    REGRESSION TEST: Verify no tool functions have return type annotations.

    This test MUST pass. If it fails, someone added return type annotations
    back to tool functions, which will break MCPJam compatibility.
    """
    print("\n" + "="*80)
    print("REGRESSION TEST: Return Type Annotation Bug")
    print("="*80)
    print("\nChecking all tool functions for return type annotations...")

    violations = check_tool_functions_for_return_annotations()

    if violations:
        print(f"\n❌ FAILED: Found {len(violations)} tool functions with return type annotations!")
        print("\nViolations:")
        for v in violations:
            print(f"  • {v['file']}:{v['line']} - {v['function']}() -> {v['annotation']}")

        print("\n⚠️  CRITICAL: Remove these return type annotations!")
        print("   They break FastMCP 2.x compatibility with MCPJam clients.")
        print("   Tool functions return correct data but MCPJam receives empty values.")

        return False
    else:
        print("✅ PASSED: No return type annotations found on tool functions.")
        print("   All tool functions correctly omit return type hints.")
        return True


if __name__ == "__main__":
    import sys
    success = test_no_return_type_annotations()
    sys.exit(0 if success else 1)
