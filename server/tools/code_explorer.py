"""
MacGyver MCP - Code Explorer Tool
==================================
Free-form code exploration with natural language questions.
Uses code index + LLM to intelligently answer questions about code.
"""

from mcp_app import mcp
from tools.tool_auth import require_roles
from tools.bug_analyzer import check_repository_access, get_github_client_for_repo
from tools.code_index import load_code_index
from config import get_config
from utils.smart_keyword_extractor import get_keyword_extractor
import logging
import json
import re
import asyncio

logger = logging.getLogger(__name__)
config = get_config()

# Debug flags from config
DEBUG_SEARCH = config.get('debug.trace_code_search', False)
DEBUG_PERF = config.get('debug.trace_performance', False)
DEBUG_GITHUB = config.get('debug.trace_github_api', False)


def extract_search_terms(question: str) -> list:
    """Extract potential search terms from a natural language question."""
    # Remove common question words
    stop_words = {
        'what', 'where', 'when', 'how', 'why', 'who', 'which', 'does', 'do',
        'is', 'are', 'can', 'could', 'would', 'should', 'the', 'a', 'an',
        'in', 'on', 'at', 'to', 'for', 'of', 'with', 'from', 'by', 'about',
        'this', 'that', 'these', 'those', 'i', 'you', 'we', 'they', 'it',
        'find', 'show', 'tell', 'explain', 'describe', 'understand'
    }

    # Extract words
    words = re.findall(r'\b\w+\b', question.lower())

    # Filter out stop words and short words
    search_terms = [w for w in words if w not in stop_words and len(w) > 3]

    # Return unique terms
    return list(set(search_terms))[:5]  # Max 5 terms


def calculate_confidence(relevance_score: int, num_search_terms: int) -> dict:
    """
    Calculate confidence score for a match.

    Returns:
        {
            "percentage": int (0-100),
            "level": str ("low", "medium", "high", "very_high")
        }
    """
    # Max possible score per term: name(10) + params(5) + decorators(3) = 18
    max_possible = num_search_terms * 18

    # Calculate percentage
    percentage = min(100, int((relevance_score / max(max_possible, 1)) * 100))

    # Determine confidence level
    if percentage >= 70:
        level = "very_high"
    elif percentage >= 50:
        level = "high"
    elif percentage >= 30:
        level = "medium"
    else:
        level = "low"

    return {
        "percentage": percentage,
        "level": level
    }


async def search_index_for_question(index_data: dict, question: str) -> list:
    """Search the code index for relevant code based on question."""
    if DEBUG_SEARCH:
        logger.info(f"🔍 [SEARCH] Starting search for question: '{question}'")

    # Use smart keyword extractor (hybrid: rules + LLM fallback + auto-learning)
    extractor = await get_keyword_extractor()
    search_terms = await extractor.extract_keywords(question)

    if DEBUG_SEARCH:
        logger.info(f"🔍 [SEARCH] Extracted {len(search_terms)} search terms: {search_terms}")

    if not search_terms:
        if DEBUG_SEARCH:
            logger.warning(f"🔍 [SEARCH] No search terms extracted from question")
        return []

    matches = []
    layer1 = index_data.get("layer_1_quick_nav", {})
    files = layer1.get("files", {})

    if DEBUG_SEARCH:
        logger.info(f"🔍 [SEARCH] Searching through {len(files)} indexed files...")

    files_searched = 0
    functions_scanned = 0
    classes_scanned = 0

    for file_path, file_data in files.items():
        files_searched += 1
        file_matches = 0

        # Search functions
        for func in file_data.get("functions", []):
            functions_scanned += 1
            func_name_lower = func["name"].lower()
            func_params = " ".join(func.get("params", [])).lower()

            # Check if any search term matches
            relevance_score = 0
            matches_detail = []

            for term in search_terms:
                if term in func_name_lower:
                    relevance_score += 10
                    matches_detail.append(f"name:{term}(+10)")
                if term in func_params:
                    relevance_score += 5
                    matches_detail.append(f"param:{term}(+5)")
                # Check decorators
                for dec in func.get("decorators", []):
                    if term in dec.lower():
                        relevance_score += 3
                        matches_detail.append(f"decorator:{term}(+3)")

            if relevance_score > 0:
                file_matches += 1
                confidence = calculate_confidence(relevance_score, len(search_terms))
                match = {
                    "type": "function",
                    "name": func["name"],
                    "file": file_path,
                    "line": func["line"],
                    "params": func["params"],
                    "relevance": relevance_score,
                    "confidence": confidence
                }
                matches.append(match)
                if DEBUG_SEARCH:
                    logger.debug(f"  ✅ Match: {func['name']} in {file_path} (score={relevance_score}, {', '.join(matches_detail)})")

        # Search classes
        for cls in file_data.get("classes", []):
            classes_scanned += 1
            cls_name_lower = cls["name"].lower()
            methods_str = " ".join([m["name"] for m in cls.get("methods", [])]).lower()

            relevance_score = 0
            matches_detail = []

            for term in search_terms:
                if term in cls_name_lower:
                    relevance_score += 10
                    matches_detail.append(f"class:{term}(+10)")
                if term in methods_str:
                    relevance_score += 3
                    matches_detail.append(f"method:{term}(+3)")

            if relevance_score > 0:
                file_matches += 1
                confidence = calculate_confidence(relevance_score, len(search_terms))
                match = {
                    "type": "class",
                    "name": cls["name"],
                    "file": file_path,
                    "line": cls["line"],
                    "methods": [m["name"] for m in cls.get("methods", [])],
                    "relevance": relevance_score,
                    "confidence": confidence
                }
                matches.append(match)
                if DEBUG_SEARCH:
                    logger.debug(f"  ✅ Match: {cls['name']} (class) in {file_path} (score={relevance_score}, {', '.join(matches_detail)})")

        if file_matches > 0 and DEBUG_SEARCH:
            logger.debug(f"  📄 {file_path}: {file_matches} matches")

    # Sort by relevance
    matches.sort(key=lambda x: x["relevance"], reverse=True)

    if DEBUG_SEARCH:
        logger.info(f"🔍 [SEARCH] Scanned {files_searched} files, {functions_scanned} functions, {classes_scanned} classes")
        logger.info(f"🔍 [SEARCH] Found {len(matches)} total matches, returning top 10")

        if matches:
            logger.info(f"🔍 [SEARCH] Top 3 matches:")
            for i, m in enumerate(matches[:3], 1):
                logger.info(f"    {i}. {m['name']} ({m['type']}) in {m['file']}:{m['line']} [score={m['relevance']}]")

    return matches[:10]  # Top 10 matches


def read_code_snippet(repository: str, file_path: str, line: int, context_lines: int = 10) -> str:
    """Read code snippet from GitHub."""
    try:
        github_client = get_github_client_for_repo(repository)
        repo = github_client.get_repo(repository)

        # Get file content
        file_content = repo.get_contents(file_path)
        code_lines = file_content.decoded_content.decode('utf-8').split('\n')

        # Calculate range
        start = max(0, line - context_lines - 1)
        end = min(len(code_lines), line + context_lines)

        # Build snippet with line numbers
        snippet_lines = []
        for i in range(start, end):
            marker = ">>>" if i == line - 1 else "   "
            snippet_lines.append(f"{marker} {i+1:4d} | {code_lines[i]}")

        return "\n".join(snippet_lines)

    except Exception as e:
        logger.error(f"Error reading code: {e}")
        return f"[Could not read code: {e}]"


@mcp.tool(
    name="ask_about_code",
    description=(
        "Ask natural language questions about code in a repository.\n\n"
        "**Access:** All roles\n"
        "**Parameters:**\n"
        "- repository: Owner/repo format\n"
        "- question: Natural language question about the code\n"
        "**Returns:** Answer with relevant code snippets and explanations\n\n"
        "**Examples:**\n"
        "- 'How is authentication handled?'\n"
        "- 'Where is the database connection established?'\n"
        "- 'What functions handle user feedback?'\n"
        "- 'How does the query caching work?'"
    )
)
@require_roles(['viewer', 'developer', 'admin'])
async def ask_about_code(repository: str, question: str):
    """
    Ask natural language questions about code.
    Uses code index to find relevant code, then provides intelligent answers.
    """
    logger.info(f"❓ ask_about_code: {repository}, question='{question}'")

    # Check repository access
    access_check = check_repository_access(repository, action="analyze")
    if not access_check["allowed"]:
        return {
            "error": "repository_not_allowed",
            "message": access_check["message"]
        }

    # Load index
    index = load_code_index(repository)

    if not index:
        return {
            "error": "not_indexed",
            "message": "Repository not indexed. Use index_repository first.",
            "repository": repository
        }

    index_data = index['data']

    # Get file count for performance metrics
    layer1 = index_data.get("layer_1_quick_nav", {})
    total_files = len(layer1.get("files", {}))

    # Search for relevant code
    import time
    search_start = time.time()
    matches = await search_index_for_question(index_data, question)
    search_elapsed = time.time() - search_start
    if DEBUG_PERF:
        logger.info(f"⏱️  [PERF] Search completed in {search_elapsed:.3f}s")

    if not matches:
        if DEBUG_SEARCH:
            logger.info(f"❌ [RESULT] No matches found for question")
        # Get search terms for debugging
        extractor = await get_keyword_extractor()
        search_terms = await extractor.extract_keywords(question)
        return {
            "question": question,
            "repository": repository,
            "answer": "I couldn't find any code directly related to your question in the index.",
            "suggestion": "Try rephrasing your question or check if the code you're looking for exists in this repository.",
            "search_terms_tried": search_terms
        }

    # Build response with code snippets (fetch top 3 automatically)
    response = {
        "question": question,
        "repository": repository,
        "matches_found": len(matches),
        "relevant_code": []
    }

    if DEBUG_SEARCH:
        logger.info(f"📋 [RESULT] Fetching code snippets for top 3 matches...")

    # Get code snippets for top 3 matches
    for i, match in enumerate(matches[:3], 1):
        snippet_start = time.time()
        if DEBUG_SEARCH:
            logger.info(f"  📥 [{i}/3] Fetching {match['file']}:{match['line']} ({match['name']})...")

        code_snippet = read_code_snippet(
            repository,
            match["file"],
            match["line"],
            context_lines=8
        )

        snippet_elapsed = time.time() - snippet_start
        if DEBUG_PERF:
            logger.info(f"  ✅ [{i}/3] Fetched in {snippet_elapsed:.3f}s")

        response["relevant_code"].append({
            "rank": i,
            "type": match["type"],
            "name": match["name"],
            "file": match["file"],
            "line": match["line"],
            "relevance_score": match["relevance"],
            "confidence": match["confidence"],  # Keep confidence scores!
            "code_snippet": code_snippet,
            "details": {
                "params": match.get("params"),
                "methods": match.get("methods")
            }
        })

    # Build summary
    top_match = matches[0]
    response["summary"] = (
        f"Found {len(matches)} relevant code locations. "
        f"The most relevant is '{top_match['name']}' ({top_match['type']}) "
        f"in {top_match['file']}:{top_match['line']} "
        f"(confidence: {top_match['confidence']['level']})."
    )

    # Calculate context size (how much data we're returning to Claude)
    import json as json_module
    response_json = json_module.dumps(response)
    response_chars = len(response_json)
    # Rough estimate: 1 token ≈ 4 characters for code
    estimated_tokens = response_chars // 4

    # Add performance metrics
    total_elapsed = time.time() - search_start
    response["performance"] = {
        "search_time_seconds": round(search_elapsed, 3),
        "total_time_seconds": round(total_elapsed, 3),
        "files_searched": total_files,
        "matches_found": len(matches),
        "response_size_chars": response_chars,
        "estimated_context_tokens": estimated_tokens,
        "note": "Context tokens = how much Claude needs to read this response"
    }

    if DEBUG_PERF:
        github_time = total_elapsed - search_elapsed
        logger.info(f"⏱️  [PERF] Total time: {total_elapsed:.3f}s (search: {search_elapsed:.3f}s, github: {github_time:.3f}s)")
        logger.info(f"📊 [CONTEXT] Response size: {response_chars:,} chars ≈ {estimated_tokens:,} tokens for Claude to process")

    # Add exploration suggestions
    response["explore_further"] = []

    # Suggest related functions from same file
    same_file_matches = [m for m in matches[1:4] if m["file"] == top_match["file"]]
    if same_file_matches:
        response["explore_further"].append({
            "suggestion": f"Check other related code in {top_match['file']}",
            "items": [f"{m['name']} (line {m['line']})" for m in same_file_matches]
        })

    # Suggest related files
    related_files = list(set([m["file"] for m in matches[1:6]]))
    if related_files:
        response["explore_further"].append({
            "suggestion": "Explore related files",
            "items": related_files
        })

    return response


@mcp.tool(
    name="explore_code_structure",
    description=(
        "Get high-level overview of code structure in a repository.\n\n"
        "**Access:** All roles\n"
        "**Parameters:**\n"
        "- repository: Owner/repo format\n"
        "- focus: Optional focus area (e.g., 'tools', 'api', 'database')\n"
        "**Returns:** Code structure overview with key components"
    )
)
@require_roles(['viewer', 'developer', 'admin'])
def explore_code_structure(repository: str, focus: str = None):
    """
    Get high-level overview of code structure.
    Shows key components, main files, and architecture.
    """
    logger.info(f"🗺️  explore_code_structure: {repository}, focus={focus}")

    # Check repository access
    access_check = check_repository_access(repository, action="analyze")
    if not access_check["allowed"]:
        return {
            "error": "repository_not_allowed",
            "message": access_check["message"]
        }

    # Load index
    index = load_code_index(repository)

    if not index:
        return {
            "error": "not_indexed",
            "message": "Repository not indexed. Use index_repository first.",
            "repository": repository
        }

    index_data = index['data']
    layer1 = index_data.get("layer_1_quick_nav", {})
    files = layer1.get("files", {})

    # Analyze structure
    structure = {
        "repository": repository,
        "total_files": len(files),
        "directories": {},
        "key_components": [],
        "largest_files": [],
        "most_functions": []
    }

    # Group by directory
    for file_path, file_data in files.items():
        # Extract directory
        if '/' in file_path:
            directory = '/'.join(file_path.split('/')[:-1])
        else:
            directory = "root"

        if directory not in structure["directories"]:
            structure["directories"][directory] = {
                "file_count": 0,
                "function_count": 0,
                "class_count": 0
            }

        structure["directories"][directory]["file_count"] += 1
        structure["directories"][directory]["function_count"] += len(file_data.get("functions", []))
        structure["directories"][directory]["class_count"] += len(file_data.get("classes", []))

        # Track largest files
        func_count = len(file_data.get("functions", []))
        class_count = len(file_data.get("classes", []))

        if func_count > 0 or class_count > 0:
            structure["most_functions"].append({
                "file": file_path,
                "functions": func_count,
                "classes": class_count,
                "total": func_count + class_count
            })

    # Sort and limit
    structure["most_functions"].sort(key=lambda x: x["total"], reverse=True)
    structure["most_functions"] = structure["most_functions"][:10]

    # Find key components (files with many classes or key names)
    key_keywords = ['main', 'app', 'server', 'api', 'core', 'base', 'manager', 'controller']

    for file_path, file_data in files.items():
        file_lower = file_path.lower()
        is_key = any(keyword in file_lower for keyword in key_keywords)
        has_many_classes = len(file_data.get("classes", [])) >= 2

        if is_key or has_many_classes:
            structure["key_components"].append({
                "file": file_path,
                "classes": len(file_data.get("classes", [])),
                "functions": len(file_data.get("functions", []))
            })

    # Apply focus filter if provided
    if focus:
        focus_lower = focus.lower()
        structure["filtered_by"] = focus

        # Filter key components
        structure["key_components"] = [
            c for c in structure["key_components"]
            if focus_lower in c["file"].lower()
        ]

        # Filter directories
        structure["directories"] = {
            k: v for k, v in structure["directories"].items()
            if focus_lower in k.lower()
        }

    # Build summary
    total_functions = sum(d["function_count"] for d in structure["directories"].values())
    total_classes = sum(d["class_count"] for d in structure["directories"].values())

    structure["summary"] = (
        f"Repository has {structure['total_files']} files across "
        f"{len(structure['directories'])} directories, "
        f"with {total_functions} functions and {total_classes} classes."
    )

    return structure


@mcp.tool(
    name="get_keyword_dictionary_stats",
    description=(
        "View smart keyword dictionary statistics.\\n\\n"
        "**Access:** All roles\\n"
        "**Returns:** Dictionary statistics including:\\n"
        "- Total keywords cached\\n"
        "- Keywords learned from LLM\\n"
        "- Most used keywords\\n"
        "- Statistics by category\\n\\n"
        "**Purpose:** Monitor self-learning system performance"
    )
)
@require_roles(['viewer', 'developer', 'admin'])
async def get_keyword_dictionary_stats():
    """
    Get statistics about the smart keyword dictionary.

    Shows:
    - Total keywords in cache
    - How many were learned from LLM
    - Most used keywords
    - Category breakdown
    """
    logger.info("📊 get_keyword_dictionary_stats")

    try:
        extractor = await get_keyword_extractor()
        stats = await extractor.get_stats()

        if not stats:
            return {
                "error": "no_stats",
                "message": "Keyword dictionary statistics not available. Table may not exist.",
                "suggestion": "Run create_keyword_dictionary.py to initialize the table"
            }

        # Build summary
        total = stats['total_keywords']
        learned = stats['learned_from_llm']
        learned_pct = stats['percentage_learned']

        summary = (
            f"Smart Keyword Dictionary Statistics\\n"
            f"{'=' * 50}\\n\\n"
            f"📚 Total Keywords: {total}\\n"
            f"🎓 Learned from LLM: {learned} ({learned_pct}%)\\n"
            f"📊 Total Usage: {stats['total_usage']:,} searches\\n"
            f"🕐 Last Activity: {stats['last_activity'] or 'Never'}\\n\\n"
            f"By Category:\\n"
        )

        for cat in stats['by_category']:
            summary += f"  • {cat['category']}: {cat['count']} keywords ({cat['uses']:,} uses)\\n"

        summary += f"\\nTop 10 Most Used Keywords:\\n"
        for i, kw in enumerate(stats['top_keywords'][:10], 1):
            learned_tag = " 🎓" if kw['learned'] else ""
            summary += f"  {i}. {kw['keyword']}: {kw['uses']:,} uses ({kw['category']}){learned_tag}\\n"

        summary += (
            f"\\nPerformance Insights:\\n"
            f"  • Cache hit rate: ~{100 - learned_pct:.1f}%\\n"
            f"  • LLM fallback: ~{learned_pct:.1f}% of queries\\n"
            f"  • Cost optimization: System gets cheaper over time\\n"
        )

        return {
            "status": "success",
            "statistics": stats,
            "summary": summary
        }

    except Exception as e:
        logger.error(f"❌ Failed to get keyword dictionary stats: {e}")
        return {
            "error": "stats_failed",
            "message": str(e),
            "suggestion": "Check if keyword_dictionary table exists in macgyver schema"
        }
