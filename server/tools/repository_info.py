"""
MacGyver MCP - Repository Information Tool
===========================================
Lists allowed repositories and their permissions.
"""

from mcp_app import mcp
from typing import Dict, Any, List
from tools.tool_auth import require_roles
import logging

logger = logging.getLogger(__name__)


@mcp.tool(
    name="list_allowed_repositories",
    description=(
        "List all repositories that MacGyver is configured to work with.\n\n"
        "**Access:** All roles\n"
        "**Returns:** List of repositories with permissions and descriptions\n\n"
        "Shows which repositories MacGyver can:\n"
        "- analyze_only: Read and analyze bugs only\n"
        "- full: Analyze and fix bugs (requires approval)"
    )
)
def list_allowed_repositories() :
    """List all allowed repositories and their permissions."""
    logger.info("🔥 list_allowed_repositories called!")

    from config import get_config
    config = get_config()

    logger.info(f"📁 Config loaded from: {config.config_path}")

    allowed_repos = config.get('macgyver.allowed_repositories', [])
    logger.info(f"📊 Found {len(allowed_repos)} repositories in config")

    if not allowed_repos:
        logger.warning("❌ No repositories found in config!")
        result = {
            "status": "no_repositories_configured",
            "message": "No repositories configured. Admin must add repositories to settings.yaml",
            "repositories": [],
            "count": 0
        }
        logger.info(f"📤 Returning empty result: {result}")
        return result

    # Format repository information
    repos_info = []
    for repo_config in allowed_repos:
        repository = repo_config.get('repository', 'unknown')
        permissions = repo_config.get('permissions', 'analyze_only')
        description = repo_config.get('description', 'No description')
        has_token = bool(repo_config.get('github_token'))

        # Determine capabilities
        capabilities = []
        if permissions in ['analyze_only', 'full']:
            capabilities.append('analyze_bugs')
        if permissions == 'full':
            capabilities.append('fix_bugs')
            capabilities.append('create_pull_requests')

        repos_info.append({
            'repository': repository,
            'permissions': permissions,
            'description': description,
            'has_dedicated_token': has_token,
            'capabilities': capabilities
        })

    # Count by permission type
    analyze_only_count = sum(1 for r in repos_info if r['permissions'] == 'analyze_only')
    full_access_count = sum(1 for r in repos_info if r['permissions'] == 'full')

    result = {
        "status": "success",
        "repositories": repos_info,
        "count": len(repos_info),
        "summary": {
            "total": len(repos_info),
            "analyze_only": analyze_only_count,
            "full_access": full_access_count
        }
    }

    logger.info(f"✅ SUCCESS: Returning {len(repos_info)} repositories")
    for repo in repos_info:
        logger.info(f"   - {repo['repository']}: {repo['permissions']}")
    logger.info(f"📤 Full result: {result}")

    return result


@mcp.tool(
    name="check_repository_access",
    description=(
        "Check if a specific repository is allowed and what permissions MacGyver has.\n\n"
        "**Access:** All roles\n"
        "**Parameters:**\n"
        "- repository: Repository in 'owner/repo' format\n"
        "**Returns:** Repository status, permissions, and capabilities"
    )
)
def check_repository_access_tool(repository: str):
    """Check if a specific repository is in the allowed list."""
    from config import get_config
    config = get_config()

    allowed_repos = config.get('macgyver.allowed_repositories', [])

    if not allowed_repos:
        return {
            "status": "not_configured",
            "repository": repository,
            "allowed": False,
            "message": "No repositories configured in MacGyver"
        }

    # Search for repository
    for repo_config in allowed_repos:
        if repo_config.get('repository') == repository:
            permissions = repo_config.get('permissions', 'analyze_only')
            description = repo_config.get('description', 'No description')
            has_token = bool(repo_config.get('github_token'))

            # Determine what user can do
            can_analyze = True
            can_fix = permissions == 'full'

            return {
                "status": "allowed",
                "repository": repository,
                "allowed": True,
                "permissions": permissions,
                "description": description,
                "has_dedicated_token": has_token,
                "capabilities": {
                    "can_analyze_bugs": can_analyze,
                    "can_fix_bugs": can_fix,
                    "can_create_pull_requests": can_fix
                },
                "message": f"Repository allowed with {permissions} permissions"
            }

    # Repository not found
    return {
        "status": "not_allowed",
        "repository": repository,
        "allowed": False,
        "message": f"Repository '{repository}' is not in allowed list. Contact admin to add it.",
        "hint": "Use list_allowed_repositories to see available repositories"
    }
