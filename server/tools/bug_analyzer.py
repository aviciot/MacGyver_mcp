"""
MacGyver MCP - Bug Analysis Tool
================================
Analyzes GitHub issues to determine fixability, complexity, and confidence.
"""

from mcp_app import mcp
from typing import Dict, Any, Optional
from tools.tool_auth import require_roles
import os
from github import Github

# Default global token (fallback)
default_github_token = os.getenv("GITHUB_TOKEN")


def get_github_client_for_repo(repository: str) -> Optional[Github]:
    """
    Get GitHub client with appropriate token for the repository.

    Args:
        repository: Repository in format 'owner/repo'

    Returns:
        Github client instance or None if no token available
    """
    from config import get_config
    config = get_config()

    allowed_repos = config.get('macgyver.allowed_repositories', [])

    # Find repository config
    for repo_config in allowed_repos:
        if repo_config.get('repository') == repository:
            # Use repository-specific token if provided
            repo_token = repo_config.get('github_token')
            if repo_token:
                return Github(repo_token)

    # Fall back to default global token
    if default_github_token:
        return Github(default_github_token)

    return None


def check_repository_access(repository: str, action: str = "analyze") -> Dict[str, Any]:
    """
    Check if repository is in the allowed list and has required permissions.

    Args:
        repository: Repository in format 'owner/repo'
        action: 'analyze' or 'fix'

    Returns:
        Dict with 'allowed' (bool), 'message' (str), 'github_token' (optional)
    """
    from config import get_config
    config = get_config()

    allowed_repos = config.get('macgyver.allowed_repositories', [])

    # If no repositories configured, block everything
    if not allowed_repos:
        return {
            "allowed": False,
            "message": "No repositories configured. Admin must add repositories to settings.yaml"
        }

    # Check if repository is in the list
    for repo_config in allowed_repos:
        if repo_config.get('repository') == repository:
            permissions = repo_config.get('permissions', 'analyze_only')
            github_token = repo_config.get('github_token')

            # Check if token is configured for full access repos
            if permissions == "full" and not github_token and not default_github_token:
                return {
                    "allowed": False,
                    "message": f"Repository {repository} requires github_token with WRITE permissions"
                }

            # Check action permissions
            if action == "analyze":
                # Analyze allowed for both permissions
                return {
                    "allowed": True,
                    "permissions": permissions,
                    "github_token": github_token,
                    "message": f"Repository allowed with {permissions} permissions"
                }
            elif action == "fix":
                # Fix only allowed for 'full' permissions
                if permissions == "full":
                    return {
                        "allowed": True,
                        "permissions": permissions,
                        "github_token": github_token,
                        "message": "Repository allowed for fixes"
                    }
                else:
                    return {
                        "allowed": False,
                        "permissions": permissions,
                        "message": f"Repository {repository} is analyze-only. Cannot fix bugs."
                    }

    # Repository not found in list
    return {
        "allowed": False,
        "message": f"Repository '{repository}' is not in allowed list. Contact admin to add it."
    }


def calculate_quality_score(issue_body: str, issue_title: str) -> float:
    """Calculate quality score for an issue (1-10 scale)."""
    score = 5.0

    if len(issue_title) < 10:
        score -= 1.5

    if not issue_body or len(issue_body) < 50:
        score -= 2.0
    elif len(issue_body) < 100:
        score -= 1.0

    if "```" in issue_body:
        score += 1.0

    if "error" in issue_body.lower() or "exception" in issue_body.lower():
        score += 0.5

    if "steps" in issue_body.lower() or "reproduce" in issue_body.lower():
        score += 1.0

    trash_phrases = ["doesn't work", "not working", "broken", "help"]
    if any(phrase in issue_body.lower() for phrase in trash_phrases):
        score -= 1.5

    return max(1.0, min(10.0, score))


def calculate_complexity_score(issue_body: str, issue_labels: list, affected_files_count: int = 0) -> tuple:
    """Calculate complexity score (1-10 scale). Returns (score, reason)."""
    score = 5.0
    reason = "Medium complexity"

    if "bug" in [l.lower() for l in issue_labels]:
        score -= 1.0
    if "enhancement" in [l.lower() for l in issue_labels]:
        score += 1.0

    simple_keywords = ["import", "typo", "missing", "undefined"]
    complex_keywords = ["database", "migration", "architecture", "refactor"]
    very_complex_keywords = ["setup", "docker", "external service"]

    body_lower = issue_body.lower()

    if any(kw in body_lower for kw in simple_keywords):
        score -= 1.5
        reason = "Simple fix (import/typo/config)"

    if any(kw in body_lower for kw in complex_keywords):
        score += 2.0
        reason = "Complex (multi-file or architecture change)"

    if any(kw in body_lower for kw in very_complex_keywords):
        score += 3.0
        reason = "Very complex (requires setup/external services)"

    # Adjust based on number of affected files (if known from index)
    if affected_files_count > 5:
        score += 1.5
        reason = f"Complex (affects {affected_files_count} files)"
    elif affected_files_count > 2:
        score += 0.5

    return (max(1.0, min(10.0, score)), reason)


def extract_keywords_from_issue(issue_title: str, issue_body: str) -> list:
    """Extract searchable keywords from issue text."""
    import re

    text = f"{issue_title} {issue_body or ''}".lower()

    # Extract quoted identifiers (likely function/class names)
    quoted = re.findall(r'`([^`]+)`', text)

    # Extract camelCase and snake_case identifiers
    identifiers = re.findall(r'\b[a-z_][a-z0-9_]*\b', text)

    # Common bug-related keywords
    bug_keywords = []
    if 'error' in text or 'exception' in text:
        bug_keywords.extend(['error', 'exception', 'raise', 'throw'])
    if 'import' in text or 'module' in text:
        bug_keywords.extend(['import', 'from'])
    if 'function' in text or 'method' in text:
        bug_keywords.extend(['def', 'function', 'method'])

    # Combine and deduplicate
    keywords = list(set(quoted + identifiers[:20] + bug_keywords))

    # Filter out very common words
    stopwords = {'the', 'a', 'an', 'and', 'or', 'but', 'in', 'on', 'at', 'to', 'for', 'of', 'with', 'by', 'from', 'is', 'are', 'was', 'were', 'be', 'been', 'being', 'have', 'has', 'had', 'do', 'does', 'did', 'will', 'would', 'should', 'could', 'may', 'might', 'must', 'can'}
    keywords = [k for k in keywords if k not in stopwords and len(k) > 2]

    return keywords[:15]  # Limit to top 15


def search_index_for_bug_locations(repository: str, keywords: list):
    """Search code index for likely bug locations based on keywords."""
    from tools.code_index import load_code_index

    index = load_code_index(repository)
    if not index:
        return None

    index_data = index['data']
    matches = {
        "files": [],
        "functions": [],
        "classes": [],
        "imports": []
    }

    # Search Layer 1: Functions and classes
    for file_path, file_data in index_data.get("layer_1_quick_nav", {}).get("files", {}).items():
        file_score = 0
        matched_items = []

        # Check functions
        for func in file_data.get("functions", []):
            func_name_lower = func["name"].lower()
            for keyword in keywords:
                if keyword in func_name_lower:
                    file_score += 2
                    matched_items.append({
                        "type": "function",
                        "name": func["name"],
                        "line": func["line"],
                        "params": func.get("params", []),
                        "matched_keyword": keyword
                    })

        # Check classes
        for cls in file_data.get("classes", []):
            cls_name_lower = cls["name"].lower()
            for keyword in keywords:
                if keyword in cls_name_lower:
                    file_score += 2
                    matched_items.append({
                        "type": "class",
                        "name": cls["name"],
                        "line": cls["line"],
                        "methods": [m["name"] for m in cls.get("methods", [])],
                        "matched_keyword": keyword
                    })

        # Check imports (if looking for import errors)
        if any(kw in ['import', 'module', 'undefined', 'found'] for kw in keywords):
            for imp in file_data.get("imports", []):
                for keyword in keywords:
                    if keyword in imp.get("module", "").lower() or keyword in imp.get("name", "").lower():
                        file_score += 1
                        matched_items.append({
                            "type": "import",
                            "module": imp.get("module"),
                            "name": imp.get("name"),
                            "line": imp.get("line"),
                            "matched_keyword": keyword
                        })

        if file_score > 0:
            matches["files"].append({
                "path": file_path,
                "score": file_score,
                "matched_items": matched_items
            })

    # Sort by score
    matches["files"].sort(key=lambda x: x["score"], reverse=True)

    # Extract top functions and classes for quick reference
    for file_match in matches["files"][:5]:
        for item in file_match["matched_items"]:
            if item["type"] == "function":
                matches["functions"].append({
                    "name": item["name"],
                    "file": file_match["path"],
                    "line": item["line"]
                })
            elif item["type"] == "class":
                matches["classes"].append({
                    "name": item["name"],
                    "file": file_match["path"],
                    "line": item["line"]
                })

    return {
        "indexed": True,
        "commit_hash": index['commit_hash'],
        "indexed_at": index['indexed_at'].isoformat(),
        "matches": matches,
        "total_files_matched": len(matches["files"]),
        "top_5_files": [
            {"path": f["path"], "score": f["score"], "items": len(f["matched_items"])}
            for f in matches["files"][:5]
        ]
    }


@mcp.tool(
    name="analyze_bug",
    description=(
        "Analyze a GitHub issue to determine if MacGyver can fix it.\n\n"
        "**Access:** Developer, Admin\n"
        "**Parameters:**\n"
        "- repository: Owner/repo format (e.g., 'aviciot/mcp_db_performance_v2')\n"
        "- issue_number: GitHub issue number\n"
        "**Returns:** Analysis with decision, confidence, complexity, summary"
    )
)
@require_roles(['developer', 'admin'])
def analyze_bug(repository: str, issue_number: int):
    """Analyze GitHub issue for fixability."""
    # Check repository access first
    access_check = check_repository_access(repository, action="analyze")
    if not access_check["allowed"]:
        return {
            "error": "repository_not_allowed",
            "message": access_check["message"],
            "repository": repository
        }

    # Get GitHub client with appropriate token for this repo
    github_client = get_github_client_for_repo(repository)
    if not github_client:
        return {
            "error": "github_not_configured",
            "message": "No GitHub token configured for this repository. Set github_token in settings.yaml or GITHUB_TOKEN environment variable"
        }

    try:
        repo = github_client.get_repo(repository)
        issue = repo.get_issue(issue_number)

        quality_score = calculate_quality_score(issue.body or "", issue.title)

        # Extract keywords and search code index if available
        keywords = extract_keywords_from_issue(issue.title, issue.body or "")
        index_results = search_index_for_bug_locations(repository, keywords)

        # Determine affected files count for complexity calculation
        affected_files_count = 0
        if index_results and index_results.get("indexed"):
            affected_files_count = index_results.get("total_files_matched", 0)

        labels = [label.name for label in issue.labels]
        complexity_score, complexity_reason = calculate_complexity_score(
            issue.body or "", labels, affected_files_count
        )

        from config import get_config
        config = get_config()
        quality_threshold = config.get('macgyver.filtering.quality_threshold', 3.0)
        complexity_threshold = config.get('macgyver.filtering.complexity_threshold', 7.0)

        decision = "fixable"
        confidence = 0.7

        if quality_score < quality_threshold:
            decision = "trash"
            confidence = 0.0
            reason_msg = f"Quality score {quality_score:.1f} below threshold"

        elif complexity_score > complexity_threshold:
            decision = "too_complex"
            confidence = 0.2
            reason_msg = complexity_reason

        else:
            decision = "fixable"
            # Boost confidence if we have index results
            base_confidence = min(1.0, (quality_score / 10.0) * (1.0 - complexity_score / 10.0) + 0.5)
            if index_results and index_results.get("indexed") and affected_files_count > 0:
                confidence = min(0.95, base_confidence + 0.2)  # Boost confidence when we have precise locations
            else:
                confidence = base_confidence
            reason_msg = "Can be fixed autonomously"

        summary = f"Issue #{issue_number}: {issue.title}"

        result = {
            "decision": decision,
            "confidence": round(confidence, 2),
            "quality_score": round(quality_score, 1),
            "complexity_score": round(complexity_score, 1),
            "complexity_reason": complexity_reason,
            "summary": summary,
            "requires_setup": complexity_score >= 8.0,
            "approval_recommended": True,
            "issue_url": issue.html_url,
            "issue_title": issue.title,
            "issue_body": issue.body[:500] if issue.body else ""
        }

        # Add code index results if available
        if index_results and index_results.get("indexed"):
            result["code_index"] = {
                "status": "indexed",
                "commit_hash": index_results["commit_hash"][:8],
                "indexed_at": index_results["indexed_at"],
                "keywords_searched": keywords[:10],
                "files_matched": index_results["total_files_matched"],
                "likely_locations": index_results["top_5_files"]
            }

            # Add top matches for quick reference
            if index_results["matches"]["functions"]:
                result["code_index"]["top_functions"] = index_results["matches"]["functions"][:5]
            if index_results["matches"]["classes"]:
                result["code_index"]["top_classes"] = index_results["matches"]["classes"][:3]

            # Generate repository map for LLM context (Aider-style)
            from utils.repo_map_generator import generate_repository_map
            from tools.code_index import load_code_index

            index = load_code_index(repository)
            if index:
                repo_map = generate_repository_map(
                    index['data'],
                    keywords=keywords,
                    max_tokens=1000,
                    max_files=15
                )
                result["repository_map"] = repo_map
                result["_llm_instructions"] = (
                    "CONTEXT: The repository_map shows relevant code structure.\n"
                    "Use this to understand where the bug likely exists.\n"
                    "Focus on functions and classes that match the issue keywords.\n"
                    "Line numbers are provided for precise targeting."
                )

            result["note"] = "Code index provided precise bug locations. Use repository_map for context."
        else:
            result["code_index"] = {
                "status": "not_indexed",
                "recommendation": "Run index_repository tool to enable precise bug location detection"
            }

        return result

    except Exception as e:
        return {
            "error": str(e),
            "message": "Failed to analyze issue"
        }
