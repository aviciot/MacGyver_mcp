"""
MacGyver MCP - Code Reader Tool
================================
Allows LLM to read actual code from GitHub repositories.

Used after index search to understand bug context and generate fixes.
"""

from mcp_app import mcp
from tools.tool_auth import require_roles
from tools.bug_analyzer import check_repository_access, get_github_client_for_repo
import logging
import base64

logger = logging.getLogger(__name__)


def parse_line_range(line_range: str) -> tuple:
    """
    Parse line range string like "100-150" or "100".

    Args:
        line_range: Line range string

    Returns:
        Tuple of (start_line, end_line)
    """
    if not line_range:
        return (None, None)

    if "-" in line_range:
        parts = line_range.split("-")
        try:
            start = int(parts[0])
            end = int(parts[1])
            return (start, end)
        except (ValueError, IndexError):
            return (None, None)
    else:
        try:
            line = int(line_range)
            return (line, line)
        except ValueError:
            return (None, None)


def format_code_with_line_numbers(code: str, start_line: int = 1, highlight_lines: list = None) -> str:
    """
    Format code with line numbers.

    Args:
        code: Source code
        start_line: Starting line number
        highlight_lines: Lines to highlight with >>> marker

    Returns:
        Formatted code with line numbers
    """
    lines = code.split("\n")
    formatted = []

    for i, line in enumerate(lines, start=start_line):
        marker = ">>>" if highlight_lines and i in highlight_lines else "   "
        formatted.append(f"{marker} {i:4d} | {line}")

    return "\n".join(formatted)


@mcp.tool(
    name="read_code",
    description=(
        "Read actual source code from GitHub repository.\\n\\n"
        "**Access:** All roles\\n"
        "**Parameters:**\\n"
        "- repository: Owner/repo format\\n"
        "- file_path: Path from index results (e.g., 'server/tools/bug_analyzer.py')\\n"
        "- line_range: Optional line range like '100-150' or '100' (default: full file)\\n"
        "- context_lines: Lines before/after range to include (default: 10)\\n"
        "**Returns:** Source code with line numbers\\n\\n"
        "**Usage:** After index search finds bug locations, use this to read the actual code.\\n"
        "The LLM can explore the code iteratively to understand bugs before proposing fixes."
    )
)
@require_roles(['viewer', 'developer', 'admin'])
def read_code(repository: str, file_path: str, line_range: str = None, context_lines: int = 10):
    """
    Read source code from GitHub repository.

    This tool allows the LLM to read actual code after the index
    has identified likely bug locations. Essential for understanding
    context before proposing fixes.

    Example usage:
        1. analyze_bug() returns: "likely bug in server/tools/bug_analyzer.py:143"
        2. read_code(repo, "server/tools/bug_analyzer.py", "133-153", context_lines=10)
        3. LLM sees actual code and understands the bug
        4. fix_bug() generates accurate fix
    """
    logger.info(f"📖 read_code: {repository}/{file_path}, range={line_range}")

    # Check repository access
    access_check = check_repository_access(repository, action="analyze")
    if not access_check["allowed"]:
        return {
            "error": "repository_not_allowed",
            "message": access_check["message"]
        }

    # Get GitHub client
    github_client = get_github_client_for_repo(repository)
    if not github_client:
        return {
            "error": "github_not_configured",
            "message": "No GitHub token configured for this repository"
        }

    try:
        # Fetch file from GitHub
        logger.info(f"Fetching {file_path} from {repository}")
        repo = github_client.get_repo(repository)

        # Get file contents
        try:
            file_contents = repo.get_contents(file_path)
        except Exception as e:
            return {
                "error": "file_not_found",
                "message": f"File not found: {file_path}",
                "details": str(e),
                "suggestion": "Check the file_path from index results. It should be relative to repo root."
            }

        # Decode content
        if file_contents.encoding == "base64":
            code = base64.b64decode(file_contents.content).decode("utf-8")
        else:
            code = file_contents.content

        lines = code.split("\n")
        total_lines = len(lines)

        # Parse line range
        start_line, end_line = parse_line_range(line_range)

        if start_line is None:
            # No range specified - return full file
            result_lines = lines
            display_start = 1
            display_end = total_lines
            range_applied = False
        else:
            # Apply line range with context
            start_with_context = max(1, start_line - context_lines)
            end_with_context = min(total_lines, end_line + context_lines)

            # Extract lines (0-indexed)
            result_lines = lines[start_with_context - 1:end_with_context]
            display_start = start_with_context
            display_end = end_with_context
            range_applied = True

            # Highlight requested lines
            highlight_lines = list(range(start_line, end_line + 1))

        # Format with line numbers
        if range_applied:
            formatted_code = format_code_with_line_numbers(
                "\n".join(result_lines),
                start_line=display_start,
                highlight_lines=highlight_lines
            )
        else:
            formatted_code = format_code_with_line_numbers(
                "\n".join(result_lines),
                start_line=1
            )

        result = {
            "repository": repository,
            "file_path": file_path,
            "total_lines": total_lines,
            "showing_lines": f"{display_start}-{display_end}",
            "code": formatted_code,
            "file_url": file_contents.html_url
        }

        if range_applied:
            result["note"] = (
                f"Showing lines {display_start}-{display_end} of {total_lines}. "
                f"Requested lines {start_line}-{end_line} are marked with >>>. "
                f"Context lines: {context_lines} before/after."
            )
        else:
            result["note"] = f"Showing full file ({total_lines} lines)."

        # Add suggestions for iterative exploration
        if total_lines > 100 and not range_applied:
            result["suggestion"] = (
                f"This file has {total_lines} lines. "
                "Consider using line_range parameter to focus on specific sections. "
                "Example: read_code(repository, file_path, '100-150')"
            )

        logger.info(f"✅ Returned {len(result_lines)} lines from {file_path}")

        return result

    except Exception as e:
        logger.error(f"Error reading code: {e}", exc_info=True)
        return {
            "error": str(e),
            "message": "Failed to read code from GitHub",
            "repository": repository,
            "file_path": file_path
        }
