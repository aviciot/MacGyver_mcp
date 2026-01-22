"""
MacGyver MCP - Bug Fixer Tool
==============================
Autonomously fixes bugs with approval workflow.

Phase 2 Implementation: Provides fix workflow and approach generation.
Future: Will clone repository, apply fixes, and create pull requests.
"""

from mcp_app import mcp
from tools.tool_auth import require_roles
from tools.bug_analyzer import check_repository_access, get_github_client_for_repo
import logging

logger = logging.getLogger(__name__)


def generate_fix_approach(issue_title: str, issue_body: str, complexity_score: float, index_results=None):
    """
    Generate a proposed fix approach based on issue details and code index.

    Args:
        issue_title: Issue title
        issue_body: Issue description
        complexity_score: Complexity score from analysis
        index_results: Optional code index search results with precise locations

    Returns:
        Dict with fix approach and steps
    """
    # Analyze issue for common patterns
    body_lower = (issue_body or "").lower()
    title_lower = issue_title.lower()

    # Check if we have precise locations from index
    has_index = index_results and index_results.get("indexed") and index_results.get("total_files_matched", 0) > 0
    likely_locations = []

    if has_index:
        # Extract top file locations from index
        for file_match in index_results.get("top_5_files", []):
            likely_locations.append(f"{file_match['path']} (score: {file_match['score']}, {file_match['items']} matches)")

    # Determine fix category and approach
    if any(kw in body_lower or kw in title_lower for kw in ["typo", "spelling", "grammar"]):
        category = "typo_fix"
        approach = "Simple text correction"

        if has_index and likely_locations:
            steps = [
                f"1. Review likely locations: {', '.join(likely_locations[:2])}",
                "2. Find the typo/spelling error in matched functions/classes",
                "3. Correct the text",
                "4. Run tests to ensure no regressions"
            ]
        else:
            steps = [
                "1. Locate the file mentioned in the issue",
                "2. Find the typo/spelling error",
                "3. Correct the text",
                "4. Run tests to ensure no regressions"
            ]
        estimated_files = 1

    elif any(kw in body_lower or kw in title_lower for kw in ["import", "undefined", "not found"]):
        category = "import_fix"
        approach = "Add missing import or fix import path"

        if has_index and likely_locations:
            steps = [
                f"1. Check likely affected files: {', '.join(likely_locations[:3])}",
                "2. Review import statements in matched files",
                "3. Add missing import statement at the top of the file",
                "4. Verify no circular dependencies",
                "5. Run tests to confirm fix"
            ]
        else:
            steps = [
                "1. Identify the undefined symbol or missing import",
                "2. Locate the correct module/package",
                "3. Add import statement at the top of the file",
                "4. Verify no circular dependencies",
                "5. Run tests to confirm fix"
            ]
        estimated_files = 1

    elif any(kw in body_lower or kw in title_lower for kw in ["config", "environment", "env"]):
        category = "config_fix"
        approach = "Fix configuration or environment variable"
        steps = [
            "1. Locate configuration file",
            "2. Identify incorrect or missing configuration",
            "3. Update configuration with correct values",
            "4. Update documentation if needed",
            "5. Test with different environments"
        ]
        estimated_files = 2

    elif any(kw in body_lower or kw in title_lower for kw in ["null", "none", "undefined"]):
        category = "null_check"
        approach = "Add null/None safety checks"

        if has_index and likely_locations:
            steps = [
                f"1. Check functions in: {', '.join(likely_locations[:2])}",
                "2. Add appropriate null checks before dereferencing",
                "3. Handle null case gracefully (default value or error message)",
                "4. Add logging for debugging",
                "5. Add unit test for null case"
            ]
        else:
            steps = [
                "1. Locate the code causing null/None error",
                "2. Add appropriate null checks before dereferencing",
                "3. Handle null case gracefully (default value or error message)",
                "4. Add logging for debugging",
                "5. Add unit test for null case"
            ]
        estimated_files = min(2, len(likely_locations)) if has_index else 2

    elif any(kw in body_lower or kw in title_lower for kw in ["error", "exception", "crash"]):
        category = "error_handling"
        approach = "Add proper error handling"

        if has_index and likely_locations:
            steps = [
                f"1. Review error-prone code in: {', '.join(likely_locations[:2])}",
                "2. Add try-catch block with specific exception handling",
                "3. Log the error with context",
                "4. Return meaningful error message to user",
                "5. Add test case for error scenario"
            ]
        else:
            steps = [
                "1. Identify where the error/exception occurs",
                "2. Add try-catch block with specific exception handling",
                "3. Log the error with context",
                "4. Return meaningful error message to user",
                "5. Add test case for error scenario"
            ]
        estimated_files = min(2, len(likely_locations)) if has_index else 2

    else:
        # Generic approach for other issues
        category = "general_fix"
        approach = "Analyze root cause and apply targeted fix"

        if has_index and likely_locations:
            steps = [
                f"1. Start investigation in: {', '.join(likely_locations[:3])}",
                "2. Review matched functions/classes for root cause",
                "3. Implement fix based on code analysis",
                "4. Add or update tests",
                "5. Verify fix resolves the issue",
                "6. Check for similar patterns in related files"
            ]
            estimated_files = min(5, len(likely_locations))
        else:
            steps = [
                "1. Reproduce the issue locally",
                "2. Debug to find root cause",
                "3. Implement fix based on root cause",
                "4. Add or update tests",
                "5. Verify fix resolves the issue",
                "6. Check for similar issues in codebase"
            ]
            estimated_files = int(complexity_score / 2) + 1

    result = {
        "category": category,
        "approach": approach,
        "steps": steps,
        "estimated_files": estimated_files,
        "confidence": max(0.3, min(0.9, 1.0 - (complexity_score / 10.0)))
    }

    # Add index information if available
    if has_index:
        result["index_assisted"] = True
        result["likely_locations"] = likely_locations
        result["confidence"] = min(0.95, result["confidence"] + 0.15)  # Boost confidence with precise locations

    return result


@mcp.tool(
    name="fix_bug",
    description=(
        "Fix a bug autonomously after approval.\n\n"
        "**Access:** Admin only\n"
        "**Parameters:**\n"
        "- repository: Owner/repo format\n"
        "- issue_number: GitHub issue number\n"
        "- approved: Must be True (user approval)\n"
        "**Returns:** Fix status with PR URL if successful\n\n"
        "**Phase 2**: Currently provides fix approach and workflow.\n"
        "Future phases will autonomously clone repo, apply fix, and create PR."
    )
)
@require_roles(['admin'])
def fix_bug(repository: str, issue_number: int, approved: bool = False):
    """
    Fix bug autonomously (Admin only).

    Phase 2 Implementation:
    - Validates repository access (requires 'full' permissions)
    - Requires explicit approval (approved=True)
    - Analyzes bug and generates fix approach
    - Provides step-by-step fix workflow

    Future Implementation:
    - Clone repository to temporary directory
    - Create fix branch
    - Apply automated fix based on issue analysis
    - Run tests if available
    - Create pull request with fix
    - Link PR back to issue
    """
    logger.info(f"🔧 fix_bug called: {repository} issue #{issue_number}, approved={approved}")

    # Check repository access first (requires 'full' permissions)
    access_check = check_repository_access(repository, action="fix")
    if not access_check["allowed"]:
        logger.warning(f"❌ Repository access denied: {repository}")
        return {
            "error": "repository_not_allowed",
            "message": access_check["message"],
            "repository": repository,
            "note": "This repository is analyze-only or not in allowed list"
        }

    if not approved:
        logger.info(f"⚠️  Fix not approved for {repository} issue #{issue_number}")
        return {
            "error": "approval_required",
            "message": "Set approved=True to proceed with fix",
            "repository": repository,
            "issue_number": issue_number,
            "note": "Human approval required before fixing bugs"
        }

    # Get GitHub client for this repository
    github_client = get_github_client_for_repo(repository)
    if not github_client:
        return {
            "error": "github_not_configured",
            "message": "No GitHub token configured for this repository"
        }

    try:
        # Fetch issue details
        logger.info(f"📥 Fetching issue #{issue_number} from {repository}")
        repo = github_client.get_repo(repository)
        issue = repo.get_issue(issue_number)

        # Analyze issue first to get complexity
        from tools.bug_analyzer import calculate_quality_score, calculate_complexity_score, extract_keywords_from_issue, search_index_for_bug_locations

        quality_score = calculate_quality_score(issue.body or "", issue.title)

        # Extract keywords and search code index
        keywords = extract_keywords_from_issue(issue.title, issue.body or "")
        index_results = search_index_for_bug_locations(repository, keywords)

        # Determine affected files count for complexity
        affected_files_count = 0
        if index_results and index_results.get("indexed"):
            affected_files_count = index_results.get("total_files_matched", 0)

        labels = [label.name for label in issue.labels]
        complexity_score, complexity_reason = calculate_complexity_score(
            issue.body or "", labels, affected_files_count
        )

        # Generate fix approach with index assistance
        fix_approach = generate_fix_approach(
            issue.title,
            issue.body or "",
            complexity_score,
            index_results
        )

        logger.info(f"✅ Generated fix approach: {fix_approach['category']}")

        # Build result
        result = {
            "status": "fix_planned",
            "phase": "2",
            "repository": repository,
            "issue_number": issue_number,
            "issue_title": issue.title,
            "issue_url": issue.html_url,
            "analysis": {
                "quality_score": round(quality_score, 1),
                "complexity_score": round(complexity_score, 1),
                "complexity_reason": complexity_reason
            },
            "fix_plan": {
                "category": fix_approach["category"],
                "approach": fix_approach["approach"],
                "steps": fix_approach["steps"],
                "estimated_files": fix_approach["estimated_files"],
                "confidence": round(fix_approach["confidence"], 2),
                "index_assisted": fix_approach.get("index_assisted", False)
            },
            "next_steps": [
                "Phase 3 will implement: Repository cloning and branch creation",
                "Phase 3 will implement: Automated code analysis and fix generation",
                "Phase 3 will implement: Test execution and validation",
                "Phase 3 will implement: Pull request creation with detailed explanation"
            ],
            "note": "Phase 2: Fix planning complete. Full autonomous fixing coming in Phase 3."
        }

        # Add code index results if available
        if index_results and index_results.get("indexed"):
            result["code_index"] = {
                "status": "indexed",
                "commit_hash": index_results["commit_hash"][:8],
                "keywords_searched": keywords[:10],
                "files_matched": index_results["total_files_matched"],
                "likely_locations": fix_approach.get("likely_locations", [])
            }

            # Add specific functions/classes if found
            if index_results["matches"].get("functions"):
                result["code_index"]["matched_functions"] = [
                    f"{f['file']}:{f['line']} - {f['name']}"
                    for f in index_results["matches"]["functions"][:5]
                ]
            if index_results["matches"].get("classes"):
                result["code_index"]["matched_classes"] = [
                    f"{c['file']}:{c['line']} - {c['name']}"
                    for c in index_results["matches"]["classes"][:3]
                ]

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
                    "CONTEXT: The repository_map shows code structure relevant to this bug.\n"
                    "The fix_plan.steps reference specific files from this map.\n"
                    "Line numbers indicate where changes should be made.\n"
                    "Follow the fix approach and target the likely_locations.\n\n"
                    "IMPORTANT: In Phase 3, use this map to:\n"
                    "1. Navigate to the exact code locations\n"
                    "2. Understand the surrounding context\n"
                    "3. Generate precise code fixes\n"
                    "4. Verify no unintended side effects"
                )

            result["human_workflow"] = [
                f"1. Review the issue: {issue.html_url}",
                f"2. Check repository_map for code structure",
                f"3. Start with likely locations: {', '.join(fix_approach.get('likely_locations', [])[:2])}",
                f"4. Follow the fix approach: {fix_approach['approach']}",
                "5. Implement the steps listed above",
                "6. Create PR and reference issue #" + str(issue_number)
            ]
        else:
            result["code_index"] = {
                "status": "not_indexed",
                "recommendation": "Run index_repository to get precise bug locations"
            }
            result["human_workflow"] = [
                f"1. Review the issue: {issue.html_url}",
                f"2. Follow the fix approach: {fix_approach['approach']}",
                f"3. Implement the steps listed above",
                "4. Create PR and reference issue #" + str(issue_number),
                "5. MacGyver will track the fix in the database"
            ]

        return result

    except Exception as e:
        logger.error(f"❌ Error fixing bug: {e}", exc_info=True)
        return {
            "error": str(e),
            "message": "Failed to generate fix plan",
            "repository": repository,
            "issue_number": issue_number
        }
