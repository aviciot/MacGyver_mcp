"""
Repository Map Generator
========================
Generates Aider-style repository maps for LLM context.

Provides concise symbol-level view of codebase showing:
- File paths
- Function signatures with line numbers
- Class definitions with methods
- Import statements

Ranked by relevance to keywords using simple scoring algorithm.
"""

import logging
from typing import Dict, List, Any, Optional

logger = logging.getLogger(__name__)


def calculate_file_relevance(file_path: str, file_data: Dict[str, Any], keywords: List[str]) -> float:
    """
    Calculate relevance score for a file based on keywords.

    Uses scoring similar to PageRank:
    - Function name matches: +10
    - Class name matches: +8
    - Import matches: +3
    - File path matches: +5

    Args:
        file_path: Relative file path
        file_data: File data from index (functions, classes, imports)
        keywords: Keywords from issue/search

    Returns:
        Relevance score (higher = more relevant)
    """
    score = 0.0

    # Normalize keywords
    keywords_lower = [k.lower() for k in keywords]
    file_path_lower = file_path.lower()

    # File path matching (high priority)
    for keyword in keywords_lower:
        if keyword in file_path_lower:
            score += 5.0

    # Function name matching
    for func in file_data.get("functions", []):
        func_name_lower = func["name"].lower()
        for keyword in keywords_lower:
            if keyword in func_name_lower:
                score += 10.0
                break  # Count each function once

    # Class name matching
    for cls in file_data.get("classes", []):
        cls_name_lower = cls["name"].lower()
        for keyword in keywords_lower:
            if keyword in cls_name_lower:
                score += 8.0
                break

    # Import matching (looking for import errors)
    for imp in file_data.get("imports", []):
        module_lower = imp.get("module", "").lower()
        name_lower = imp.get("name", "").lower()
        for keyword in keywords_lower:
            if keyword in module_lower or keyword in name_lower:
                score += 3.0
                break

    # Boost for public functions (more likely to be relevant)
    public_funcs = [f for f in file_data.get("functions", []) if f.get("is_public", False)]
    score += len(public_funcs) * 0.1

    return score


def format_function_signature(func: Dict[str, Any]) -> str:
    """
    Format function signature for repository map.

    Args:
        func: Function data from index

    Returns:
        Formatted string like: "function_name(arg1, arg2) -> ReturnType"
    """
    params = ", ".join(func.get("params", []))
    signature = f"{func['name']}({params})"

    # Add return type if available
    if func.get("returns"):
        signature += f" -> {func['returns']}"

    # Add decorators if present
    decorators = func.get("decorators", [])
    if decorators:
        # Show first decorator only for brevity
        signature = f"@{decorators[0]} {signature}"

    return signature


def format_class_signature(cls: Dict[str, Any]) -> str:
    """
    Format class signature for repository map.

    Args:
        cls: Class data from index

    Returns:
        Formatted string like: "ClassName(BaseClass)"
    """
    signature = cls["name"]

    # Add base classes if present
    bases = cls.get("bases", [])
    if bases:
        signature += f"({', '.join(bases)})"

    return signature


def generate_repository_map(
    index_data: Dict[str, Any],
    keywords: List[str],
    max_tokens: int = 1000,
    max_files: int = 15
) -> str:
    """
    Generate Aider-style repository map for LLM context.

    This provides a concise symbol-level view of the codebase,
    showing the most relevant files and their key symbols.

    Args:
        index_data: Full code index (5-layer structure)
        keywords: Keywords to rank relevance by
        max_tokens: Approximate max tokens for map (default 1k)
        max_files: Maximum number of files to include

    Returns:
        Formatted repository map as string
    """
    if not index_data or "layer_1_quick_nav" not in index_data:
        return "# Repository Map\n\nNo index data available. Run index_repository first."

    files_data = index_data["layer_1_quick_nav"].get("files", {})

    if not files_data:
        return "# Repository Map\n\nNo files indexed."

    # Calculate relevance scores for all files
    scored_files = []
    for file_path, file_data in files_data.items():
        score = calculate_file_relevance(file_path, file_data, keywords)
        if score > 0:  # Only include files with some relevance
            scored_files.append((file_path, file_data, score))

    # Sort by relevance (highest first)
    scored_files.sort(key=lambda x: x[2], reverse=True)

    # Limit to top N files
    top_files = scored_files[:max_files]

    # Generate map
    lines = ["# Repository Map", ""]

    if keywords:
        lines.append(f"*Relevant to: {', '.join(keywords[:5])}*")
        lines.append("")

    # Estimate tokens and truncate if needed
    current_chars = sum(len(line) for line in lines)
    max_chars = max_tokens * 4  # Rough estimate: 1 token ≈ 4 chars

    for file_path, file_data, score in top_files:
        # Check if we're approaching token limit
        if current_chars > max_chars * 0.9:
            lines.append(f"\n*... {len(scored_files) - len(lines) + 2} more files not shown (token limit)*")
            break

        # File header
        file_header = f"\n{file_path}:"
        lines.append(file_header)
        current_chars += len(file_header)

        # Functions (show public ones first)
        functions = file_data.get("functions", [])
        public_funcs = [f for f in functions if f.get("is_public", True)]
        private_funcs = [f for f in functions if not f.get("is_public", True)]

        for func in public_funcs[:5]:  # Limit to 5 public functions per file
            sig = format_function_signature(func)
            line = f"  - {sig} [line {func['line']}]"
            lines.append(line)
            current_chars += len(line)

        # Show 1-2 private functions if they match keywords
        for func in private_funcs[:2]:
            func_name_lower = func["name"].lower()
            if any(kw in func_name_lower for kw in [k.lower() for k in keywords]):
                sig = format_function_signature(func)
                line = f"  - {sig} [line {func['line']}]"
                lines.append(line)
                current_chars += len(line)

        # Classes
        classes = file_data.get("classes", [])
        for cls in classes[:3]:  # Limit to 3 classes per file
            sig = format_class_signature(cls)
            line = f"  - class {sig} [line {cls['line']}]"
            lines.append(line)
            current_chars += len(line)

            # Show key methods
            methods = cls.get("methods", [])
            public_methods = [m for m in methods if m.get("is_public", True)]
            for method in public_methods[:3]:  # Top 3 methods
                line = f"    - {method['name']}() [line {method['line']}]"
                lines.append(line)
                current_chars += len(line)

        # Imports (only if keywords suggest import errors)
        if any(kw in ["import", "module", "undefined", "found"] for kw in [k.lower() for k in keywords]):
            imports = file_data.get("imports", [])
            if imports:
                lines.append("  - imports:")
                for imp in imports[:5]:  # Show first 5 imports
                    if imp.get("type") == "import":
                        line = f"    - import {imp['module']}"
                    else:
                        line = f"    - from {imp['module']} import {imp['name']}"
                    lines.append(line)
                    current_chars += len(line)

    # Add footer
    if not top_files:
        lines.append("\n*No files matched the keywords. Showing general structure would help.*")

    return "\n".join(lines)


def generate_compact_map(index_data: Dict[str, Any], max_files: int = 30) -> str:
    """
    Generate compact repository map showing file structure only.

    Useful for giving LLM a quick overview without keyword filtering.

    Args:
        index_data: Full code index
        max_files: Maximum files to show

    Returns:
        Compact map as string
    """
    if not index_data or "layer_1_quick_nav" not in index_data:
        return "# Repository Structure\n\nNo index available."

    files_data = index_data["layer_1_quick_nav"].get("files", {})

    lines = ["# Repository Structure", ""]

    # Group by directory
    dirs = {}
    for file_path in sorted(files_data.keys())[:max_files]:
        parts = file_path.split("/")
        if len(parts) > 1:
            dir_name = "/".join(parts[:-1])
            file_name = parts[-1]
        else:
            dir_name = "."
            file_name = file_path

        if dir_name not in dirs:
            dirs[dir_name] = []
        dirs[dir_name].append(file_name)

    # Format output
    for dir_name, files in sorted(dirs.items()):
        lines.append(f"{dir_name}/")
        for file_name in files:
            func_count = len(files_data.get(f"{dir_name}/{file_name}", {}).get("functions", []))
            class_count = len(files_data.get(f"{dir_name}/{file_name}", {}).get("classes", []))

            info = []
            if func_count:
                info.append(f"{func_count} funcs")
            if class_count:
                info.append(f"{class_count} classes")

            info_str = f" ({', '.join(info)})" if info else ""
            lines.append(f"  - {file_name}{info_str}")
        lines.append("")

    return "\n".join(lines)
