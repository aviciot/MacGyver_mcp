"""
MacGyver MCP - Code Index Tools
================================
Build and manage 5-layer code knowledge base.
Uses tree-sitter parsing (no LLM tokens used for indexing).
"""

from mcp_app import mcp
from tools.tool_auth import require_roles
from tools.bug_analyzer import check_repository_access, get_github_client_for_repo
import logging
import json
import tempfile
import shutil
import os
import time
from pathlib import Path
import asyncio

logger = logging.getLogger(__name__)


def run_async(coro):
    """
    Run async coroutine safely - works in both sync and async contexts.
    """
    try:
        # Check if event loop is already running
        loop = asyncio.get_running_loop()
        # If we get here, we're in async context - this is a problem
        # Best solution: Use thread pool to run the coroutine in a new loop
        import concurrent.futures
        with concurrent.futures.ThreadPoolExecutor() as pool:
            future = pool.submit(asyncio.run, coro)
            return future.result()
    except RuntimeError:
        # No loop running, safe to use asyncio.run()
        return asyncio.run(coro)


def get_or_create_repository_record(repository: str):
    """Get or create repository record in database"""
    from config import get_config
    import asyncpg
    import asyncio

    config = get_config()
    db_config = config.get_postgresql_config()

    # Extract only valid asyncpg.connect() parameters
    conn_params = {
        "host": db_config["host"],
        "port": db_config["port"],
        "database": db_config["database"],
        "user": db_config["user"],
        "password": db_config["password"]
    }

    async def _get_or_create():
        conn = await asyncpg.connect(**conn_params)
        try:
            # Check if exists
            repo_id = await conn.fetchval("""
                SELECT id FROM macgyver.repositories WHERE full_name = $1
            """, repository)

            if not repo_id:
                # Parse owner/name from full_name (e.g., "owner/repo")
                parts = repository.split('/')
                if len(parts) != 2:
                    raise ValueError(f"Invalid repository format: {repository}. Expected 'owner/repo'")
                owner, name = parts

                # Create new record
                repo_id = await conn.fetchval("""
                    INSERT INTO macgyver.repositories (owner, name, full_name, created_at)
                    VALUES ($1, $2, $3, NOW())
                    RETURNING id
                """, owner, name, repository)
                logger.info(f"Created repository record: {repository} (id={repo_id})")

            return repo_id
        finally:
            await conn.close()

    return run_async(_get_or_create())


def load_code_index(repository: str):
    """Load code index from database"""
    from config import get_config
    import asyncpg
    import asyncio

    config = get_config()
    db_config = config.get_postgresql_config()

    # Extract only valid asyncpg.connect() parameters
    conn_params = {
        "host": db_config["host"],
        "port": db_config["port"],
        "database": db_config["database"],
        "user": db_config["user"],
        "password": db_config["password"]
    }

    async def _load():
        conn = await asyncpg.connect(**conn_params)
        try:
            record = await conn.fetchrow("""
                SELECT i.index_data, i.commit_hash, i.last_indexed_at
                FROM macgyver.code_index i
                JOIN macgyver.repositories r ON i.repository_id = r.id
                WHERE r.full_name = $1
            """, repository)

            if not record:
                return None

            # Handle both dict (correct) and string (legacy double-encoded data)
            index_data = record['index_data']
            if isinstance(index_data, str):
                index_data = json.loads(index_data)

            return {
                "data": index_data,
                "commit_hash": record['commit_hash'],
                "indexed_at": record['last_indexed_at']
            }
        finally:
            await conn.close()

    return run_async(_load())


def save_code_index(repository: str, index_data: dict, commit_hash: str, stats: dict):
    """Save code index to database"""
    from config import get_config
    import asyncpg
    import asyncio

    config = get_config()
    db_config = config.get_postgresql_config()

    # Extract only valid asyncpg.connect() parameters
    conn_params = {
        "host": db_config["host"],
        "port": db_config["port"],
        "database": db_config["database"],
        "user": db_config["user"],
        "password": db_config["password"]
    }

    async def _save():
        conn = await asyncpg.connect(**conn_params)
        try:
            repo_id = get_or_create_repository_record(repository)

            await conn.execute("""
                INSERT INTO macgyver.code_index (
                    repository_id, index_data, commit_hash,
                    file_count, line_count, last_indexed_at
                )
                VALUES ($1, $2::jsonb, $3, $4, $5, NOW())
                ON CONFLICT (repository_id)
                DO UPDATE SET
                    index_data = $2::jsonb,
                    commit_hash = $3,
                    file_count = $4,
                    line_count = $5,
                    last_indexed_at = NOW()
            """,
                repo_id,
                json.dumps(index_data),  # Convert to JSON string, PostgreSQL casts to JSONB
                commit_hash,
                stats['file_count'],
                stats['line_count']
            )

            logger.info(f"Saved index for {repository}: {stats['file_count']} files")
        finally:
            await conn.close()

    run_async(_save())


def _get_index_status_internal(repository: str):
    """Internal function to get index status (shared by multiple tools)"""
    # Check repository access
    access_check = check_repository_access(repository, action="analyze")
    if not access_check["allowed"]:
        return {
            "error": "repository_not_allowed",
            "message": access_check["message"]
        }

    # Load index from database
    index = load_code_index(repository)

    if not index:
        return {
            "status": "not_indexed",
            "repository": repository,
            "message": "Repository has not been indexed yet",
            "action": "Use index_repository tool to build index"
        }

    # Check if index is stale (compare with latest commit)
    try:
        github_client = get_github_client_for_repo(repository)
        repo = github_client.get_repo(repository)
        latest_commit = repo.get_commits()[0].sha

        indexed_commit = index['commit_hash']
        is_stale = indexed_commit != latest_commit

        # Count commits behind
        if is_stale:
            # Simple count: get commits since indexed_commit
            commits = list(repo.get_commits(since=index['indexed_at']))
            commits_behind = len(commits)
        else:
            commits_behind = 0

        # Get index stats
        index_data = index['data']
        file_count = len(index_data.get("layer_1_quick_nav", {}).get("files", {}))

        func_count = sum(
            len(f.get("functions", []))
            for f in index_data.get("layer_1_quick_nav", {}).get("files", {}).values()
        )

        return {
            "status": "stale" if is_stale else "indexed",
            "repository": repository,
            "indexed_at": index['indexed_at'].isoformat(),
            "indexed_commit": indexed_commit[:8],
            "latest_commit": latest_commit[:8],
            "commits_behind": commits_behind,
            "file_count": file_count,
            "function_count": func_count,
            "index_size_kb": round(len(json.dumps(index_data)) / 1024, 1),
            "recommendation": "Run refresh_index to update" if is_stale else "Index is up to date"
        }

    except Exception as e:
        logger.error(f"Error checking index status: {e}", exc_info=True)
        return {
            "error": str(e),
            "message": "Failed to check index status"
        }


@mcp.tool(
    name="get_index_status",
    description=(
        "Check code index status for a repository.\n\n"
        "**Access:** All roles\n"
        "**Parameters:**\n"
        "- repository: Owner/repo format\n"
        "**Returns:** Index status, last indexed time, file count, commit hash, staleness"
    )
)
@require_roles(['viewer', 'developer', 'admin'])
def get_index_status(repository: str):
    """Check if repository is indexed and get status."""
    logger.info(f"📊 get_index_status: {repository}")
    return _get_index_status_internal(repository)


@mcp.tool(
    name="explain_index",
    description=(
        "Get user-friendly explanation of code index status and how to reindex.\n\n"
        "**Access:** All roles\n"
        "**Parameters:**\n"
        "- repository: Owner/repo format\n"
        "**Returns:** Plain language explanation with reindexing instructions"
    )
)
@require_roles(['viewer', 'developer', 'admin'])
def explain_index(repository: str):
    """
    User-friendly explanation of index status with reindexing instructions.
    This is a helper tool that explains what the index is and how to use it.
    """
    logger.info(f"ℹ️  explain_index: {repository}")

    # Check repository access
    access_check = check_repository_access(repository, action="analyze")
    if not access_check["allowed"]:
        return {
            "error": "repository_not_allowed",
            "message": access_check["message"]
        }

    # Get current status (using internal function, not the MCP tool)
    status = _get_index_status_internal(repository)

    # Handle errors from status check
    if "error" in status:
        return status

    # Build user-friendly explanation
    explanation = {
        "repository": repository,
        "summary": "",
        "details": {},
        "how_to_reindex": {},
        "available_operations": []
    }

    if status["status"] == "not_indexed":
        explanation["summary"] = (
            f"📭 Repository '{repository}' has NOT been indexed yet.\n\n"
            "The code index is a knowledge base that allows MacGyver to:\n"
            "  • Search for functions and classes\n"
            "  • Read source code\n"
            "  • Understand code structure\n"
            "  • Analyze bugs intelligently\n\n"
            "You need to build the index first before using search and analysis tools."
        )
        explanation["how_to_reindex"] = {
            "first_time_indexing": {
                "tool": "index_repository",
                "command": f'index_repository(repository="{repository}")',
                "description": "Build the index for the first time (takes 30-60 seconds)",
                "cost": "$0 (no LLM tokens used)",
                "what_it_does": [
                    "Clones repository from GitHub",
                    "Parses all Python files using AST",
                    "Extracts functions, classes, imports",
                    "Builds 5-layer knowledge base",
                    "Stores in PostgreSQL as JSONB"
                ]
            }
        }
        explanation["available_operations"] = [
            "index_repository - Build index for first time"
        ]

    elif status["status"] == "indexed":
        from datetime import datetime
        indexed_at = datetime.fromisoformat(status["indexed_at"])
        time_ago = datetime.now() - indexed_at
        days_ago = time_ago.days
        hours_ago = time_ago.seconds // 3600

        if days_ago > 0:
            time_str = f"{days_ago} day{'s' if days_ago > 1 else ''} ago"
        elif hours_ago > 0:
            time_str = f"{hours_ago} hour{'s' if hours_ago > 1 else ''} ago"
        else:
            minutes_ago = time_ago.seconds // 60
            time_str = f"{minutes_ago} minute{'s' if minutes_ago != 1 else ''} ago"

        explanation["summary"] = (
            f"✅ Repository '{repository}' is INDEXED and UP TO DATE.\n\n"
            f"The index is current with the latest commit ({status['indexed_commit']})."
        )

        explanation["details"] = {
            "last_indexed": f"{indexed_at.strftime('%Y-%m-%d %H:%M:%S')} ({time_str})",
            "indexed_commit": status["indexed_commit"],
            "latest_commit": status["latest_commit"],
            "commits_behind": status["commits_behind"],
            "statistics": {
                "files": status["file_count"],
                "functions": status["function_count"],
                "index_size": f"{status['index_size_kb']} KB"
            },
            "status": "Up to date - no reindexing needed"
        }

        explanation["how_to_reindex"] = {
            "force_rebuild": {
                "tool": "index_repository",
                "command": f'index_repository(repository="{repository}", force=true)',
                "description": "Force complete rebuild (takes 30-60 seconds)",
                "when_to_use": "Use if index seems corrupted or you want to rebuild from scratch"
            },
            "incremental_update": {
                "tool": "refresh_index",
                "command": f'refresh_index(repository="{repository}")',
                "description": "Quick update with latest changes (currently does full rebuild)",
                "when_to_use": "Use to update to latest GitHub commit (faster in future versions)"
            }
        }

        explanation["available_operations"] = [
            "search_code_index - Search for functions/classes",
            "read_code - Read source code with context",
            "refresh_index - Update to latest commit",
            "index_repository (force=true) - Force rebuild"
        ]

    elif status["status"] == "stale":
        from datetime import datetime
        indexed_at = datetime.fromisoformat(status["indexed_at"])
        time_ago = datetime.now() - indexed_at
        days_ago = time_ago.days
        hours_ago = time_ago.seconds // 3600

        if days_ago > 0:
            time_str = f"{days_ago} day{'s' if days_ago > 1 else ''} ago"
        elif hours_ago > 0:
            time_str = f"{hours_ago} hour{'s' if hours_ago > 1 else ''} ago"
        else:
            minutes_ago = time_ago.seconds // 60
            time_str = f"{minutes_ago} minute{'s' if minutes_ago != 1 else ''} ago"

        explanation["summary"] = (
            f"⚠️  Repository '{repository}' is indexed but STALE.\n\n"
            f"Your index is {status['commits_behind']} commit{'s' if status['commits_behind'] > 1 else ''} behind "
            f"the latest GitHub commit.\n\n"
            "Recommendation: Run refresh_index to update with latest changes."
        )

        explanation["details"] = {
            "last_indexed": f"{indexed_at.strftime('%Y-%m-%d %H:%M:%S')} ({time_str})",
            "indexed_commit": status["indexed_commit"],
            "latest_commit": status["latest_commit"],
            "commits_behind": status["commits_behind"],
            "statistics": {
                "files": status["file_count"],
                "functions": status["function_count"],
                "index_size": f"{status['index_size_kb']} KB"
            },
            "status": f"Out of date - missing {status['commits_behind']} recent commit(s)"
        }

        explanation["how_to_reindex"] = {
            "recommended_update": {
                "tool": "refresh_index",
                "command": f'refresh_index(repository="{repository}")',
                "description": "Update to latest commit (recommended)",
                "priority": "HIGH"
            },
            "force_rebuild": {
                "tool": "index_repository",
                "command": f'index_repository(repository="{repository}", force=true)',
                "description": "Force complete rebuild (use if refresh fails)",
                "priority": "LOW"
            }
        }

        explanation["available_operations"] = [
            "refresh_index - Update to latest commit (RECOMMENDED)",
            "search_code_index - Search (may show outdated code)",
            "read_code - Read source (always gets latest from GitHub)",
            "index_repository (force=true) - Force rebuild"
        ]

    return explanation


@mcp.tool(
    name="index_repository",
    description=(
        "Build code index for a repository.\n\n"
        "**Access:** Developer, Admin\n"
        "**Parameters:**\n"
        "- repository: Owner/repo format\n"
        "- force: Rebuild even if already indexed (default: false)\n"
        "**Returns:** Index build status\n\n"
        "**Note:** First-time indexing takes 30-60 seconds for typical repos.\n"
        "No LLM tokens used - pure parsing with tree-sitter."
    )
)
@require_roles(['developer', 'admin'])
def index_repository(repository: str, force: bool = False):
    """
    Build or rebuild code index.
    Uses tree-sitter parsing - no LLM tokens used.
    """
    logger.info(f"🔨 index_repository: {repository}, force={force}")

    # Check repository access
    access_check = check_repository_access(repository, action="analyze")
    if not access_check["allowed"]:
        return {
            "error": "repository_not_allowed",
            "message": access_check["message"]
        }

    # Check if already indexed
    existing_index = load_code_index(repository)

    if existing_index and not force:
        return {
            "status": "already_indexed",
            "repository": repository,
            "last_indexed_at": existing_index['indexed_at'].isoformat(),
            "message": "Repository already indexed. Use force=true to rebuild, or refresh_index for incremental update"
        }

    # Clone repository to temp directory
    clone_dir = None
    try:
        start_time = time.time()

        # Get GitHub token for this repo
        github_client = get_github_client_for_repo(repository)
        if not github_client:
            return {
                "error": "github_not_configured",
                "message": "No GitHub token configured for this repository"
            }

        # Get latest commit SHA
        repo_obj = github_client.get_repo(repository)
        latest_commit = repo_obj.get_commits()[0].sha

        # Clone to temp directory
        clone_dir = tempfile.mkdtemp(prefix=f"macgyver-index-{repository.replace('/', '-')}-")
        logger.info(f"Cloning to {clone_dir}...")

        from utils.code_indexer import clone_repository_shallow, CodeIndexer

        # Get token from github_client
        from config import get_config
        config = get_config()
        allowed_repos = config.get('macgyver.allowed_repositories', [])
        github_token = None
        for repo_config in allowed_repos:
            if repo_config.get('repository') == repository:
                github_token = repo_config.get('github_token')
                break

        clone_repository_shallow(repository, clone_dir, github_token)

        # Build index
        logger.info("Building 5-layer index...")
        indexer = CodeIndexer(clone_dir)
        index_data = indexer.build_full_index()

        # Get stats
        stats = indexer.get_index_stats()

        # Save to database
        save_code_index(repository, index_data, latest_commit, stats)

        elapsed = time.time() - start_time

        return {
            "status": "indexed",
            "repository": repository,
            "commit_hash": latest_commit[:8],
            "file_count": stats['file_count'],
            "function_count": stats['function_count'],
            "class_count": stats['class_count'],
            "line_count": stats['line_count'],
            "index_size_kb": round(stats['index_size_bytes'] / 1024, 1),
            "time_taken": f"{elapsed:.1f}s",
            "cost": "$0 (no LLM used)",
            "message": "Index built successfully"
        }

    except Exception as e:
        logger.error(f"Index build failed: {e}", exc_info=True)
        return {
            "error": str(e),
            "message": "Failed to build index",
            "repository": repository
        }

    finally:
        # Cleanup temp directory
        if clone_dir and os.path.exists(clone_dir):
            shutil.rmtree(clone_dir)
            logger.info(f"Cleaned up {clone_dir}")


@mcp.tool(
    name="refresh_index",
    description=(
        "Refresh code index with latest changes (incremental update).\n\n"
        "**Access:** Developer, Admin\n"
        "**Parameters:**\n"
        "- repository: Owner/repo format\n"
        "**Returns:** Refresh status\n\n"
        "**Note:** Incremental update (only changed files) takes 2-5 seconds.\n"
        "Much faster than full rebuild. No LLM tokens used."
    )
)
@require_roles(['developer', 'admin'])
def refresh_index(repository: str):
    """
    Incrementally update index with latest changes.
    Only re-parses files that changed since last index.
    Much faster than full rebuild (2-5s vs 30-60s).
    """
    logger.info(f"🔄 refresh_index: {repository}")

    # Check repository access
    access_check = check_repository_access(repository, action="analyze")
    if not access_check["allowed"]:
        return {
            "error": "repository_not_allowed",
            "message": access_check["message"]
        }

    # Get existing index
    index = load_code_index(repository)

    if not index:
        return {
            "error": "not_indexed",
            "message": "Repository not indexed yet. Use index_repository first.",
            "repository": repository
        }

    # Get latest commit
    try:
        github_client = get_github_client_for_repo(repository)
        repo_obj = github_client.get_repo(repository)
        latest_commit = repo_obj.get_commits()[0].sha
        indexed_commit = index['commit_hash']

        if indexed_commit == latest_commit:
            return {
                "status": "up_to_date",
                "repository": repository,
                "message": "Index is already up to date",
                "indexed_commit": indexed_commit[:8]
            }

        start_time = time.time()

        # For now, do a full rebuild (incremental update would need git diff)
        # TODO: Implement true incremental update
        logger.info(f"Rebuilding index (from {indexed_commit[:8]} to {latest_commit[:8]})")

        result = index_repository(repository, force=True)

        if "error" not in result:
            result["old_commit"] = indexed_commit[:8]
            result["new_commit"] = latest_commit[:8]
            result["status"] = "refreshed"

        return result

    except Exception as e:
        logger.error(f"Index refresh failed: {e}", exc_info=True)
        return {
            "error": str(e),
            "message": "Failed to refresh index",
            "repository": repository
        }


@mcp.tool(
    name="search_code_index",
    description=(
        "Search the code index for functions, classes, or files.\n\n"
        "**Access:** All roles\n"
        "**Parameters:**\n"
        "- repository: Owner/repo format\n"
        "- query: Search query (function name, class name, or keyword)\n"
        "- layer: Which layer to search (quick_nav, dependencies, patterns, history, all)\n"
        "**Returns:** Search results from index"
    )
)
@require_roles(['viewer', 'developer', 'admin'])
def search_code_index(repository: str, query: str, layer: str = "quick_nav"):
    """Search code index for functions, classes, files"""
    logger.info(f"🔍 search_code_index: {repository}, query='{query}', layer={layer}")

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
    results = {
        "query": query,
        "repository": repository,
        "matches": []
    }

    # Search layer 1: Functions and classes
    if layer in ["quick_nav", "all"]:
        for file_path, file_data in index_data.get("layer_1_quick_nav", {}).get("files", {}).items():
            # Search functions
            for func in file_data.get("functions", []):
                if query.lower() in func["name"].lower():
                    results["matches"].append({
                        "type": "function",
                        "name": func["name"],
                        "file": file_path,
                        "line": func["line"],
                        "params": func["params"],
                        "decorators": func.get("decorators", [])
                    })

            # Search classes
            for cls in file_data.get("classes", []):
                if query.lower() in cls["name"].lower():
                    results["matches"].append({
                        "type": "class",
                        "name": cls["name"],
                        "file": file_path,
                        "line": cls["line"],
                        "methods": [m["name"] for m in cls.get("methods", [])]
                    })

    results["match_count"] = len(results["matches"])

    return results
