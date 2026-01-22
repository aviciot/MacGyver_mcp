"""
Code Quality Analysis Tools
============================

Detect potential issues, dead code, and complexity problems using call graph analysis.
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
    name="detect_dead_code",
    description=(
        "Find potentially dead/unused code in the repository.\\n\\n"
        "**Access:** All roles\\n"
        "**Parameters:**\\n"
        "- repository: Owner/repo format\\n"
        "**Returns:** List of functions that are never called\\n\\n"
        "**What it finds:**\\n"
        "- Functions not called by anyone (except entry points)\\n"
        "- Private functions that are unused\\n"
        "- Potential candidates for removal"
    )
)
@require_roles(['viewer', 'developer', 'admin'])
def detect_dead_code(repository: str):
    """
    Detect dead code (functions never called).

    Uses call graph to find functions that nobody calls.
    Filters out entry points (like MCP tools, API endpoints).
    """
    logger.info(f"💀 detect_dead_code: {repository}")

    analyzer, error = _get_analyzer(repository)
    if error:
        return error

    # Find functions not called by anyone
    all_functions = set(analyzer.call_graph.keys())
    called_functions = set()

    for caller, callees in analyzer.call_graph.items():
        for callee in callees:
            if not callee.startswith('external:') and not callee.startswith('unknown:'):
                called_functions.add(callee)

    potentially_dead = all_functions - called_functions

    # Filter out obvious entry points
    dead_code = []
    entry_point_keywords = ['@mcp.tool', 'main', 'endpoint', 'handler', 'route', '__main__']

    for func in potentially_dead:
        # Check if it's a private function (starts with _)
        func_name = func.split(':')[-1] if ':' in func else func
        is_private = func_name.startswith('_')

        # Check if it looks like an entry point
        is_likely_entry_point = any(keyword in func.lower() for keyword in entry_point_keywords)

        if is_private or not is_likely_entry_point:
            dead_code.append({
                "function": func,
                "type": "private" if is_private else "public",
                "suspicion_level": "high" if is_private else "medium"
            })

    # Sort by suspicion level
    dead_code.sort(key=lambda x: (x['suspicion_level'] == 'high'), reverse=True)

    return {
        "repository": repository,
        "dead_code_found": len(dead_code),
        "total_functions": len(all_functions),
        "percentage": round((len(dead_code) / len(all_functions)) * 100, 1) if all_functions else 0,
        "dead_code": dead_code[:20],  # Top 20
        "summary": (
            f"Found {len(dead_code)} potentially unused functions "
            f"({round((len(dead_code) / len(all_functions)) * 100, 1)}% of codebase).\\n"
            f"High suspicion: {len([d for d in dead_code if d['suspicion_level'] == 'high'])} private functions\\n"
            f"Medium suspicion: {len([d for d in dead_code if d['suspicion_level'] == 'medium'])} public functions"
        )
    }


@mcp.tool(
    name="detect_circular_dependencies",
    description=(
        "Find circular dependencies in the code.\\n\\n"
        "**Access:** All roles\\n"
        "**Parameters:**\\n"
        "- repository: Owner/repo format\\n"
        "**Returns:** List of circular dependency cycles\\n\\n"
        "**Why this matters:**\\n"
        "- Circular dependencies make code hard to test\\n"
        "- Can cause import errors\\n"
        "- Indicates poor separation of concerns"
    )
)
@require_roles(['viewer', 'developer', 'admin'])
def detect_circular_dependencies(repository: str):
    """
    Detect circular dependencies (A calls B, B calls A).

    Circular dependencies are code smells that make testing difficult.
    """
    logger.info(f"🔄 detect_circular_dependencies: {repository}")

    analyzer, error = _get_analyzer(repository)
    if error:
        return error

    cycles = analyzer.detect_cycles()

    # Filter out trivial cycles (self-calls)
    meaningful_cycles = [c for c in cycles if len(set(c)) > 1]

    return {
        "repository": repository,
        "cycles_found": len(meaningful_cycles),
        "cycles": [
            {
                "cycle_length": len(set(cycle)),
                "functions": list(set(cycle)),
                "severity": "high" if len(set(cycle)) <= 3 else "medium"
            }
            for cycle in meaningful_cycles[:10]
        ],
        "summary": (
            f"Found {len(meaningful_cycles)} circular dependency cycles.\\n"
            f"Small cycles (2-3 functions): {len([c for c in meaningful_cycles if len(set(c)) <= 3])}\\n"
            f"Large cycles (4+ functions): {len([c for c in meaningful_cycles if len(set(c)) > 3])}"
        )
    }


@mcp.tool(
    name="detect_complexity_issues",
    description=(
        "Find overly complex functions with deep call chains.\\n\\n"
        "**Access:** All roles\\n"
        "**Parameters:**\\n"
        "- repository: Owner/repo format\\n"
        "- max_depth: Maximum acceptable depth (default: 10)\\n"
        "**Returns:** Functions with complexity issues\\n\\n"
        "**What it finds:**\\n"
        "- Functions that call too many other functions\\n"
        "- Deep call chains (performance risk)\\n"
        "- God objects (do too much)"
    )
)
@require_roles(['viewer', 'developer', 'admin'])
def detect_complexity_issues(repository: str, max_depth: int = 10):
    """
    Find overly complex functions (deep call chains, many dependencies).

    Complex functions are hard to understand, test, and maintain.
    """
    logger.info(f"🧩 detect_complexity_issues: {repository}, max_depth={max_depth}")

    analyzer, error = _get_analyzer(repository)
    if error:
        return error

    complex_functions = []

    for func in analyzer.call_graph.keys():
        complexity = analyzer.calculate_complexity(func)

        # Skip external/unknown functions
        if func.startswith('external:') or func.startswith('unknown:'):
            continue

        # Check for issues
        issues = []
        severity = "low"

        if complexity['max_depth'] > max_depth:
            issues.append(f"Deep call chain: {complexity['max_depth']} levels")
            severity = "high"

        if complexity['direct_callees'] > 15:
            issues.append(f"Too many direct calls: {complexity['direct_callees']}")
            severity = "high" if severity == "low" else severity

        if complexity['transitive_callees'] > 50:
            issues.append(f"Large dependency tree: {complexity['transitive_callees']} functions")
            severity = "medium" if severity == "low" else severity

        if issues:
            complex_functions.append({
                "function": func,
                "issues": issues,
                "severity": severity,
                "metrics": complexity
            })

    # Sort by severity
    complex_functions.sort(key=lambda x: {'high': 3, 'medium': 2, 'low': 1}[x['severity']], reverse=True)

    return {
        "repository": repository,
        "complex_functions_found": len(complex_functions),
        "complex_functions": complex_functions[:15],  # Top 15
        "summary": (
            f"Found {len(complex_functions)} functions with complexity issues.\\n"
            f"High severity: {len([f for f in complex_functions if f['severity'] == 'high'])}\\n"
            f"Medium severity: {len([f for f in complex_functions if f['severity'] == 'medium'])}\\n"
            f"Low severity: {len([f for f in complex_functions if f['severity'] == 'low'])}"
        )
    }


@mcp.tool(
    name="analyze_code_quality",
    description=(
        "Comprehensive code quality analysis.\\n\\n"
        "**Access:** All roles\\n"
        "**Parameters:**\\n"
        "- repository: Owner/repo format\\n"
        "**Returns:** Complete quality report\\n\\n"
        "**Analyzes:**\\n"
        "- Dead code detection\\n"
        "- Circular dependencies\\n"
        "- Complexity issues\\n"
        "- Hotspots and bottlenecks"
    )
)
@require_roles(['viewer', 'developer', 'admin'])
def analyze_code_quality(repository: str):
    """
    Run comprehensive code quality analysis.

    Combines multiple analyses into one report.
    """
    logger.info(f"🔍 analyze_code_quality: {repository}")

    analyzer, error = _get_analyzer(repository)
    if error:
        return error

    # Run all analyses
    dead_result = detect_dead_code(repository)
    circular_result = detect_circular_dependencies(repository)
    complexity_result = detect_complexity_issues(repository)

    # Get additional stats
    stats = analyzer.get_graph_stats()
    hotspots = analyzer.find_hotspots(top_n=5)

    # Calculate quality score
    total_functions = stats['total_functions']
    dead_percentage = dead_result.get('percentage', 0)
    cycles_count = circular_result.get('cycles_found', 0)
    complex_count = complexity_result.get('complex_functions_found', 0)

    # Simple scoring (100 is perfect)
    quality_score = 100
    quality_score -= min(dead_percentage, 30)  # Penalize dead code
    quality_score -= min(cycles_count * 2, 20)  # Penalize cycles
    quality_score -= min((complex_count / total_functions) * 50, 30)  # Penalize complexity

    quality_score = max(0, int(quality_score))

    # Determine grade
    if quality_score >= 90:
        grade = "A (Excellent)"
    elif quality_score >= 80:
        grade = "B (Good)"
    elif quality_score >= 70:
        grade = "C (Fair)"
    elif quality_score >= 60:
        grade = "D (Needs Improvement)"
    else:
        grade = "F (Poor)"

    return {
        "repository": repository,
        "quality_score": quality_score,
        "grade": grade,
        "statistics": stats,
        "dead_code": {
            "count": dead_result.get('dead_code_found', 0),
            "percentage": dead_percentage
        },
        "circular_dependencies": {
            "count": cycles_count
        },
        "complexity_issues": {
            "count": complex_count
        },
        "hotspots": [
            {"function": func, "called_by": count}
            for func, count in hotspots
        ],
        "summary": (
            f"Code Quality Report for {repository}\\n"
            f"{'=' * 50}\\n"
            f"Overall Score: {quality_score}/100 ({grade})\\n\\n"
            f"Key Findings:\\n"
            f"  • Total Functions: {total_functions}\\n"
            f"  • Dead Code: {dead_result.get('dead_code_found', 0)} ({dead_percentage}%)\\n"
            f"  • Circular Dependencies: {cycles_count}\\n"
            f"  • Complex Functions: {complex_count}\\n\\n"
            f"Top Hotspots:\\n" +
            ''.join([f"  • {func}: called {count} times\\n" for func, count in hotspots[:3]])
        )
    }
