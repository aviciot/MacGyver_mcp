"""
Graph Analyzer - Path Finding and Architecture Analysis
========================================================

Analyzes code graphs to find paths, detect patterns, and understand architecture.
"""

from typing import List, Dict, Set, Tuple, Optional
from collections import deque, defaultdict
import logging

logger = logging.getLogger(__name__)


class GraphAnalyzer:
    """Analyzes call graphs and import graphs for architecture understanding"""

    def __init__(self, call_graph: Dict[str, List[str]], import_graph: Dict[str, List[str]]):
        """
        Initialize with graphs from code index.

        Args:
            call_graph: {func_key: [called_funcs]}
            import_graph: {file_path: [imported_modules]}
        """
        self.call_graph = call_graph
        self.import_graph = import_graph

        # Build reverse graph for "what calls this?" queries
        self.reverse_call_graph = self._build_reverse_graph(call_graph)

    def _build_reverse_graph(self, graph: Dict[str, List[str]]) -> Dict[str, List[str]]:
        """Build reverse graph: who calls ME?"""
        reverse = defaultdict(list)
        for caller, callees in graph.items():
            for callee in callees:
                reverse[callee].append(caller)
        return dict(reverse)

    def find_all_paths(
        self,
        start: str,
        end: str,
        max_depth: int = 10,
        max_paths: int = 100
    ) -> List[List[str]]:
        """
        Find all paths from start to end using BFS.

        Args:
            start: Starting function (e.g., "server/tools/code_explorer.py:ask_about_code")
            end: Ending function or pattern (e.g., "server/db_connector.py:*" for any DB function)
            max_depth: Maximum path length
            max_paths: Maximum number of paths to return

        Returns:
            List of paths, each path is a list of function keys
        """
        all_paths = []
        queue = deque([(start, [start])])
        visited_paths = set()

        # Check if end is a pattern (ends with :*)
        is_pattern = end.endswith(':*')
        end_prefix = end[:-2] if is_pattern else end

        while queue and len(all_paths) < max_paths:
            current, path = queue.popleft()

            # Reached max depth
            if len(path) > max_depth:
                continue

            # Check if we reached the end
            if is_pattern:
                if current.startswith(end_prefix):
                    all_paths.append(path)
                    continue
            else:
                if current == end:
                    all_paths.append(path)
                    continue

            # Get all functions this one calls
            callees = self.call_graph.get(current, [])

            for callee in callees:
                # Skip if we've been here before in this path (avoid cycles)
                if callee in path:
                    continue

                # Create path signature to avoid duplicate paths
                new_path = path + [callee]
                path_sig = tuple(new_path)

                if path_sig not in visited_paths:
                    visited_paths.add(path_sig)
                    queue.append((callee, new_path))

        return all_paths

    def find_shortest_path(self, start: str, end: str, max_depth: int = 20) -> Optional[List[str]]:
        """Find the shortest path between two functions (BFS guarantees shortest)"""
        paths = self.find_all_paths(start, end, max_depth=max_depth, max_paths=1)
        return paths[0] if paths else None

    def find_callers(self, function_key: str, max_depth: int = 3) -> List[str]:
        """Find all functions that call this function (reverse lookup)"""
        return self.reverse_call_graph.get(function_key, [])

    def find_callees(self, function_key: str) -> List[str]:
        """Find all functions that this function calls"""
        return self.call_graph.get(function_key, [])

    def detect_cycles(self) -> List[List[str]]:
        """Detect circular dependencies in call graph"""
        cycles = []

        def dfs(node, path, visited):
            if node in path:
                # Found a cycle
                cycle_start = path.index(node)
                cycle = path[cycle_start:] + [node]
                cycles.append(cycle)
                return

            if node in visited:
                return

            visited.add(node)
            path.append(node)

            for neighbor in self.call_graph.get(node, []):
                # Only follow internal calls (not external:*)
                if not neighbor.startswith('external:') and not neighbor.startswith('unknown:'):
                    dfs(neighbor, path[:], visited)

        visited = set()
        for node in self.call_graph:
            if node not in visited:
                dfs(node, [], visited)

        return cycles

    def identify_layers(self) -> Dict[str, List[str]]:
        """
        Identify architectural layers based on call graph.

        Layers:
        - Entry points: Functions not called by anyone (API layer)
        - Data access: Functions that interact with DB, files, or external APIs
        - Business logic: Everything else (Middle layer)
        """
        all_functions = set(self.call_graph.keys())

        # Find entry points (not called by anyone internally)
        called_functions = set()
        for callees in self.call_graph.values():
            for callee in callees:
                if not callee.startswith('external:') and not callee.startswith('unknown:'):
                    called_functions.add(callee)

        entry_points = all_functions - called_functions

        # Find data access layer (functions that call DB/file/network operations)
        # Look for specific patterns in what they call
        data_keywords = [
            'db', 'database', 'query', 'fetch', 'select', 'insert', 'update', 'delete',
            'sql', 'postgres', 'mysql', 'mongo', 'redis',
            'read_file', 'write_file', 'open', 'file',
            'http', 'request', 'api', 'client',
            'connect', 'connection', 'pool'
        ]

        data_access = []
        for func, callees in self.call_graph.items():
            # Skip if already identified as entry point (API endpoints stay in API layer)
            if func in entry_points:
                continue

            # Check if this function calls data access operations
            for callee in callees:
                callee_lower = callee.lower()
                if any(keyword in callee_lower for keyword in data_keywords):
                    data_access.append(func)
                    break

        # Business logic is everything else
        business_logic = all_functions - entry_points - set(data_access)

        return {
            "entry_points": list(entry_points),
            "business_logic": list(business_logic),
            "data_access": data_access
        }

    def find_database_access_points(self) -> List[str]:
        """Find all functions that access database (call functions with 'db', 'query', 'fetch', etc.)"""
        db_keywords = ['db', 'database', 'query', 'fetch', 'select', 'insert', 'update', 'delete', 'sql', 'postgres', 'mysql']

        db_functions = []
        for func, callees in self.call_graph.items():
            for callee in callees:
                callee_lower = callee.lower()
                if any(keyword in callee_lower for keyword in db_keywords):
                    db_functions.append(func)
                    break

        return db_functions

    def find_external_api_calls(self) -> Dict[str, List[str]]:
        """Find all external API calls (GitHub, HTTP, etc.)"""
        external_apis = defaultdict(list)

        for func, callees in self.call_graph.items():
            for callee in callees:
                if callee.startswith('external:'):
                    api_call = callee[9:]  # Remove "external:" prefix

                    # Categorize API calls
                    if 'github' in api_call.lower():
                        external_apis['github'].append(func)
                    elif 'http' in api_call.lower() or 'request' in api_call.lower():
                        external_apis['http'].append(func)
                    elif 'api' in api_call.lower():
                        external_apis['api'].append(func)
                    else:
                        external_apis['other'].append(func)

        return dict(external_apis)

    def calculate_complexity(self, function_key: str) -> Dict[str, int]:
        """
        Calculate complexity metrics for a function.

        Returns:
            {
                "direct_callees": int,  # Functions it calls
                "direct_callers": int,  # Functions that call it
                "transitive_callees": int,  # All functions reachable from it
                "depth": int  # Max depth of call chain
            }
        """
        direct_callees = len(self.find_callees(function_key))
        direct_callers = len(self.find_callers(function_key))

        # Calculate transitive callees (BFS)
        reachable = set()
        queue = deque([function_key])
        max_depth = 0

        while queue:
            level_size = len(queue)
            max_depth += 1

            for _ in range(level_size):
                current = queue.popleft()
                if current in reachable:
                    continue

                reachable.add(current)
                callees = self.call_graph.get(current, [])

                for callee in callees:
                    if not callee.startswith('external:') and not callee.startswith('unknown:'):
                        if callee not in reachable:
                            queue.append(callee)

        return {
            "direct_callees": direct_callees,
            "direct_callers": direct_callers,
            "transitive_callees": len(reachable) - 1,  # -1 to exclude the function itself
            "max_depth": max_depth - 1
        }

    def find_hotspots(self, top_n: int = 10) -> List[Tuple[str, int]]:
        """
        Find most frequently called functions (hotspots).

        Returns:
            List of (function_key, call_count) sorted by call_count descending
        """
        call_counts = defaultdict(int)

        for callees in self.call_graph.values():
            for callee in callees:
                if not callee.startswith('external:') and not callee.startswith('unknown:'):
                    call_counts[callee] += 1

        # Sort by count descending
        hotspots = sorted(call_counts.items(), key=lambda x: x[1], reverse=True)

        return hotspots[:top_n]

    def get_graph_stats(self) -> Dict[str, any]:
        """Get overall graph statistics"""
        total_functions = len(self.call_graph)
        total_calls = sum(len(callees) for callees in self.call_graph.values())

        internal_calls = 0
        external_calls = 0
        unknown_calls = 0

        for callees in self.call_graph.values():
            for callee in callees:
                if callee.startswith('external:'):
                    external_calls += 1
                elif callee.startswith('unknown:'):
                    unknown_calls += 1
                else:
                    internal_calls += 1

        return {
            "total_functions": total_functions,
            "total_calls": total_calls,
            "internal_calls": internal_calls,
            "external_calls": external_calls,
            "unknown_calls": unknown_calls,
            "avg_calls_per_function": round(total_calls / total_functions, 2) if total_functions > 0 else 0
        }
