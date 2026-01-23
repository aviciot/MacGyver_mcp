"""
Architecture Visualization & Flow Tracing Tools
================================================

Killer features for understanding code architecture!
"""

from mcp_app import mcp
from tools.tool_auth import require_roles
from tools.bug_analyzer import check_repository_access
from tools.code_index import load_code_index
from utils.graph_analyzer import GraphAnalyzer
from config import get_config
import logging

logger = logging.getLogger(__name__)
config = get_config()

DEBUG_SEARCH = config.get('debug.trace_code_search', False)


def _get_analyzer(repository: str) -> tuple:
    """Helper to load index and create analyzer"""
    # Check repository access
    access_check = check_repository_access(repository, action="analyze")
    if not access_check["allowed"]:
        return None, {
            "error": "repository_not_allowed",
            "message": access_check["message"]
        }

    # Load index
    index = load_code_index(repository)
    if not index:
        return None, {
            "error": "not_indexed",
            "message": "Repository not indexed. Use index_repository first.",
            "repository": repository
        }

    # Get graphs
    index_data = index['data']
    call_graph = index_data.get("layer_3_dependencies", {}).get("call_graph", {})
    import_graph = index_data.get("layer_3_dependencies", {}).get("import_graph", {})

    if not call_graph:
        return None, {
            "error": "no_call_graph",
            "message": "Call graph not built. Re-index the repository.",
            "repository": repository
        }

    # Create analyzer
    analyzer = GraphAnalyzer(call_graph, import_graph)

    return analyzer, None


@mcp.tool(
    name="visualize_architecture",
    description=(
        "Visualize repository architecture with layers, components, and dependencies.\n\n"
        "**Access:** All roles\n"
        "**Parameters:**\n"
        "- repository: Owner/repo format\n"
        "- view: Type of visualization (layers, stats, hotspots, database_paths)\n"
        "**Returns:** Architecture visualization with Mermaid diagram\n\n"
        "**Views:**\n"
        "- layers: Show API → Business → Data layers\n"
        "- stats: Show graph statistics\n"
        "- hotspots: Show most frequently called functions\n"
        "- database_paths: Show all paths to database"
    )
)
@require_roles(['viewer', 'developer', 'admin'])
def visualize_architecture(repository: str, view: str = "layers"):
    """
    Visualize repository architecture - KILLER FEATURE!

    Shows high-level architecture, layers, and component relationships.
    """
    logger.info(f"🏗️  visualize_architecture: {repository}, view={view}")

    analyzer, error = _get_analyzer(repository)
    if error:
        return error

    response = {
        "repository": repository,
        "view": view
    }

    if view == "layers":
        # Identify architectural layers
        layers = analyzer.identify_layers()

        response["layers"] = {
            "entry_points": {
                "count": len(layers["entry_points"]),
                "functions": layers["entry_points"][:10]  # Top 10
            },
            "business_logic": {
                "count": len(layers["business_logic"]),
                "functions": layers["business_logic"][:10]
            },
            "data_access": {
                "count": len(layers["data_access"]),
                "functions": layers["data_access"][:10]
            }
        }

        # Generate Mermaid diagram
        mermaid = _generate_layers_mermaid(layers)
        response["mermaid_diagram"] = mermaid

        response["summary"] = (
            f"Architecture: 3-Layer Pattern\n"
            f"├─ Entry Points (API): {len(layers['entry_points'])} functions\n"
            f"├─ Business Logic: {len(layers['business_logic'])} functions\n"
            f"└─ Data Access: {len(layers['data_access'])} functions"
        )

    elif view == "stats":
        stats = analyzer.get_graph_stats()
        response["stats"] = stats

        response["summary"] = (
            f"Graph Statistics:\n"
            f"├─ Total functions: {stats['total_functions']}\n"
            f"├─ Total calls: {stats['total_calls']}\n"
            f"├─ Internal calls: {stats['internal_calls']}\n"
            f"├─ External calls: {stats['external_calls']}\n"
            f"└─ Avg calls per function: {stats['avg_calls_per_function']}"
        )

    elif view == "hotspots":
        hotspots = analyzer.find_hotspots(top_n=10)

        response["hotspots"] = [
            {"function": func, "called_by_count": count}
            for func, count in hotspots
        ]

        response["summary"] = f"Top {len(hotspots)} Most Called Functions (Hotspots)"

    elif view == "database_paths":
        db_functions = analyzer.find_database_access_points()

        response["database_access_functions"] = db_functions[:20]
        response["count"] = len(db_functions)

        response["summary"] = (
            f"Database Access Analysis:\n"
            f"└─ {len(db_functions)} functions access the database"
        )

    else:
        response["error"] = f"Unknown view: {view}"
        response["available_views"] = ["layers", "stats", "hotspots", "database_paths"]

    return response


def _generate_layers_mermaid(layers: dict) -> str:
    """Generate Mermaid diagram showing architectural layers"""
    entry = layers["entry_points"][:3]
    business = layers["business_logic"][:3]
    data = layers["data_access"][:3]

    mermaid = "```mermaid\ngraph TD\n"
    mermaid += '    subgraph "API Layer (Entry Points)"\n'

    for i, func in enumerate(entry):
        func_short = func.split('/')[-1]  # Get just filename:funcname
        mermaid += f'        E{i}["{func_short}"]\n'

    mermaid += '    end\n\n'

    mermaid += '    subgraph "Business Logic Layer"\n'
    for i, func in enumerate(business):
        func_short = func.split('/')[-1]
        mermaid += f'        B{i}["{func_short}"]\n'

    mermaid += '    end\n\n'

    mermaid += '    subgraph "Data Access Layer"\n'
    for i, func in enumerate(data):
        func_short = func.split('/')[-1]
        mermaid += f'        D{i}["{func_short}"]\n'

    mermaid += '    end\n\n'

    # Add some connections (simplified)
    mermaid += '    E0 --> B0\n'
    mermaid += '    E1 --> B1\n'
    mermaid += '    B0 --> D0\n'
    mermaid += '    B1 --> D1\n'

    mermaid += "```"

    return mermaid


@mcp.tool(
    name="trace_feature_flow",
    description=(
        "Trace execution flow from entry point to end point.\n\n"
        "**Access:** All roles\n"
        "**Parameters:**\n"
        "- repository: Owner/repo format\n"
        "- start_function: Starting function (e.g., 'ask_about_code')\n"
        "- end_pattern: End pattern (e.g., 'db_connector.py:*' for any DB function)\n"
        "- max_depth: Maximum depth to trace (default: 10)\n"
        "**Returns:** Step-by-step execution flow with all paths"
    )
)
@require_roles(['viewer', 'developer', 'admin'])
def trace_feature_flow(
    repository: str,
    start_function: str,
    end_pattern: str = None,
    max_depth: int = 10
):
    """
    Trace feature execution flow - KILLER FEATURE!

    Shows step-by-step how a feature executes from start to finish.
    """
    logger.info(f"🔍 trace_feature_flow: {repository}, {start_function} → {end_pattern}")

    analyzer, error = _get_analyzer(repository)
    if error:
        return error

    # Find the full function key (file:function)
    # If user just provided function name, search for it
    if ':' not in start_function:
        # Search for function in call graph keys
        matching_keys = [k for k in analyzer.call_graph.keys() if k.endswith(f':{start_function}')]

        if not matching_keys:
            return {
                "error": "function_not_found",
                "message": f"Function '{start_function}' not found in index.",
                "suggestion": "Provide full path like 'server/tools/code_explorer.py:ask_about_code'"
            }

        if len(matching_keys) > 1:
            return {
                "error": "ambiguous_function",
                "message": f"Multiple functions named '{start_function}' found.",
                "matches": matching_keys,
                "suggestion": "Use full path to specify which one"
            }

        start_function = matching_keys[0]

    response = {
        "repository": repository,
        "start_function": start_function,
        "end_pattern": end_pattern
    }

    if end_pattern:
        # Find all paths to end pattern
        paths = analyzer.find_all_paths(start_function, end_pattern, max_depth=max_depth, max_paths=10)

        if not paths:
            response["paths_found"] = 0
            response["message"] = f"No paths found from {start_function} to {end_pattern}"
        else:
            response["paths_found"] = len(paths)
            response["paths"] = []

            for i, path in enumerate(paths, 1):
                path_info = {
                    "path_number": i,
                    "length": len(path),
                    "steps": _format_path_steps(path)
                }
                response["paths"].append(path_info)

            # Show shortest path
            shortest = min(paths, key=len)
            response["shortest_path"] = {
                "length": len(shortest),
                "steps": _format_path_steps(shortest)
            }

            response["summary"] = (
                f"Found {len(paths)} paths from {start_function} to {end_pattern}\n"
                f"Shortest path: {len(shortest)} steps"
            )

    else:
        # Just show what this function calls (one level)
        callees = analyzer.find_callees(start_function)
        callers = analyzer.find_callers(start_function)

        response["direct_callees"] = callees[:20]
        response["direct_callers"] = callers[:20]

        complexity = analyzer.calculate_complexity(start_function)
        response["complexity"] = complexity

        response["summary"] = (
            f"Function: {start_function}\n"
            f"├─ Calls: {len(callees)} functions\n"
            f"├─ Called by: {len(callers)} functions\n"
            f"├─ Total reachable: {complexity['transitive_callees']} functions\n"
            f"└─ Max depth: {complexity['max_depth']} levels"
        )

    return response


def _format_path_steps(path: list) -> list:
    """Format path as step-by-step flow"""
    steps = []
    for i, func_key in enumerate(path, 1):
        # Parse func_key: file:function or external:module.method
        if func_key.startswith('external:'):
            step = {
                "step": i,
                "function": func_key[9:],
                "type": "external_call",
                "file": "external"
            }
        elif func_key.startswith('unknown:'):
            step = {
                "step": i,
                "function": func_key[8:],
                "type": "unknown",
                "file": "unknown"
            }
        else:
            parts = func_key.rsplit(':', 1)
            file_path = parts[0] if len(parts) > 1 else "unknown"
            func_name = parts[1] if len(parts) > 1 else func_key

            step = {
                "step": i,
                "function": func_name,
                "type": "internal_call",
                "file": file_path
            }

        steps.append(step)

    return steps


@mcp.tool(
    name="find_all_paths",
    description=(
        "Find all execution paths between two points in the code.\n\n"
        "**Access:** All roles\n"
        "**Parameters:**\n"
        "- repository: Owner/repo format\n"
        "- from_function: Starting function\n"
        "- to_function: Ending function (or pattern like 'file.py:*')\n"
        "- max_paths: Maximum paths to return (default: 10)\n"
        "**Returns:** All paths with analysis"
    )
)
@require_roles(['viewer', 'developer', 'admin'])
def find_all_paths_tool(
    repository: str,
    from_function: str,
    to_function: str,
    max_paths: int = 10
):
    """
    Find all paths between two functions - KILLER FEATURE!

    Perfect for: "How many ways to reach the database?"
    """
    logger.info(f"🛤️  find_all_paths: {repository}, {from_function} → {to_function}")

    analyzer, error = _get_analyzer(repository)
    if error:
        return error

    # Find paths
    paths = analyzer.find_all_paths(from_function, to_function, max_depth=15, max_paths=max_paths)

    if not paths:
        return {
            "repository": repository,
            "from": from_function,
            "to": to_function,
            "paths_found": 0,
            "message": f"No paths found between {from_function} and {to_function}"
        }

    # Analyze paths
    shortest = min(paths, key=len)
    longest = max(paths, key=len)

    # Find common functions (appear in multiple paths)
    function_counts = {}
    for path in paths:
        for func in path:
            function_counts[func] = function_counts.get(func, 0) + 1

    common_functions = sorted(
        [(func, count) for func, count in function_counts.items() if count > 1],
        key=lambda x: x[1],
        reverse=True
    )[:5]

    return {
        "repository": repository,
        "from": from_function,
        "to": to_function,
        "paths_found": len(paths),
        "shortest_path": {
            "length": len(shortest),
            "steps": _format_path_steps(shortest)
        },
        "longest_path": {
            "length": len(longest),
            "steps": _format_path_steps(longest)
        },
        "all_paths": [
            {
                "path_number": i,
                "length": len(path),
                "steps": _format_path_steps(path)
            }
            for i, path in enumerate(paths, 1)
        ],
        "common_functions": [
            {"function": func, "appears_in_paths": count}
            for func, count in common_functions
        ],
        "summary": (
            f"Found {len(paths)} paths from {from_function} to {to_function}\n"
            f"├─ Shortest: {len(shortest)} steps\n"
            f"├─ Longest: {len(longest)} steps\n"
            f"└─ Common functions: {len(common_functions)} appear in multiple paths"
        )
    }
