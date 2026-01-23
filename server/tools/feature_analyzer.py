"""
MacGyver MCP - Feature Analyzer Tool
====================================
Analyzes feature requests for feasibility and generates high-level designs.

Phase 3 Implementation: Provides feasibility analysis and implementation roadmap.
"""

from mcp_app import mcp
from tools.tool_auth import require_roles
from tools.bug_analyzer import check_repository_access, get_github_client_for_repo
import logging

logger = logging.getLogger(__name__)


def calculate_feature_effort(issue_body: str, issue_title: str, labels: list):
    """
    Estimate effort required for a feature.

    Args:
        issue_body: Feature description
        issue_title: Feature title
        labels: Issue labels

    Returns:
        Tuple of (effort_level, effort_reason)
    """
    body_lower = (issue_body or "").lower()
    title_lower = issue_title.lower()

    # Small effort indicators
    small_keywords = ["button", "text", "label", "color", "style", "tooltip", "placeholder"]
    # Medium effort indicators
    medium_keywords = ["form", "validation", "api", "endpoint", "filter", "search", "sort"]
    # Large effort indicators
    large_keywords = ["authentication", "authorization", "database", "migration", "architecture"]
    # Epic effort indicators
    epic_keywords = ["platform", "integration", "redesign", "rebuild", "refactor entire"]

    # Count matches
    small_count = sum(1 for kw in small_keywords if kw in body_lower or kw in title_lower)
    medium_count = sum(1 for kw in medium_keywords if kw in body_lower or kw in title_lower)
    large_count = sum(1 for kw in large_keywords if kw in body_lower or kw in title_lower)
    epic_count = sum(1 for kw in epic_keywords if kw in body_lower or kw in title_lower)

    # Check for "add" vs "change" - new features are generally larger
    is_new_feature = any(kw in title_lower for kw in ["add", "new", "create"])
    is_modification = any(kw in title_lower for kw in ["update", "change", "modify", "improve"])

    # Estimate effort
    if epic_count > 0 or len(body_lower) > 2000:
        return "epic", "Very large scope affecting multiple systems"
    elif large_count > 0 or (medium_count > 2):
        return "large", "Significant changes to core functionality or data models"
    elif medium_count > 0 or (small_count > 2 and is_new_feature):
        return "medium", "Moderate complexity requiring backend and frontend changes"
    elif small_count > 0 or is_modification:
        return "small", "Simple UI change or configuration update"
    else:
        # Default based on description length
        if len(body_lower) > 1000:
            return "large", "Detailed requirements suggest significant implementation"
        elif len(body_lower) > 300:
            return "medium", "Moderate requirements"
        else:
            return "small", "Limited scope"


def generate_implementation_plan(feature_title: str, feature_body: str, effort_level: str):
    """
    Generate high-level implementation plan for a feature.

    Args:
        feature_title: Feature title
        feature_body: Feature description
        effort_level: Estimated effort (small, medium, large, epic)

    Returns:
        Dict with implementation steps and considerations
    """
    body_lower = (feature_body or "").lower()

    # Determine affected components
    affected_components = []
    if any(kw in body_lower for kw in ["ui", "frontend", "button", "form", "page", "display"]):
        affected_components.append("Frontend/UI")
    if any(kw in body_lower for kw in ["api", "backend", "server", "endpoint", "service"]):
        affected_components.append("Backend/API")
    if any(kw in body_lower for kw in ["database", "db", "table", "schema", "migration", "data"]):
        affected_components.append("Database")
    if any(kw in body_lower for kw in ["test", "testing", "qa"]):
        affected_components.append("Testing")
    if any(kw in body_lower for kw in ["docs", "documentation", "readme"]):
        affected_components.append("Documentation")

    if not affected_components:
        affected_components = ["Unknown - needs investigation"]

    # Generate implementation steps based on effort
    if effort_level == "small":
        steps = [
            {"step": 1, "phase": "Design", "description": "Review requirements and existing code", "estimated_hours": 2},
            {"step": 2, "phase": "Implementation", "description": "Implement feature", "estimated_hours": 4},
            {"step": 3, "phase": "Testing", "description": "Write tests and verify functionality", "estimated_hours": 2},
            {"step": 4, "phase": "Review", "description": "Code review and adjustments", "estimated_hours": 1}
        ]
        total_hours = 9

    elif effort_level == "medium":
        steps = [
            {"step": 1, "phase": "Design", "description": "Create detailed design document", "estimated_hours": 4},
            {"step": 2, "phase": "Database", "description": "Design and implement schema changes if needed", "estimated_hours": 6},
            {"step": 3, "phase": "Backend", "description": "Implement backend logic and API endpoints", "estimated_hours": 12},
            {"step": 4, "phase": "Frontend", "description": "Implement UI components and interactions", "estimated_hours": 10},
            {"step": 5, "phase": "Testing", "description": "Write unit, integration, and E2E tests", "estimated_hours": 8},
            {"step": 6, "phase": "Documentation", "description": "Update documentation and API specs", "estimated_hours": 3},
            {"step": 7, "phase": "Review", "description": "Code review, QA, and refinements", "estimated_hours": 5}
        ]
        total_hours = 48

    elif effort_level == "large":
        steps = [
            {"step": 1, "phase": "Planning", "description": "Requirements gathering and technical design", "estimated_hours": 12},
            {"step": 2, "phase": "Architecture", "description": "Design system architecture and data flow", "estimated_hours": 16},
            {"step": 3, "phase": "Database", "description": "Design schema, migrations, and data models", "estimated_hours": 12},
            {"step": 4, "phase": "Backend", "description": "Implement core business logic and services", "estimated_hours": 32},
            {"step": 5, "phase": "API", "description": "Design and implement API endpoints", "estimated_hours": 16},
            {"step": 6, "phase": "Frontend", "description": "Implement UI components and state management", "estimated_hours": 24},
            {"step": 7, "phase": "Integration", "description": "Integrate all components", "estimated_hours": 12},
            {"step": 8, "phase": "Testing", "description": "Comprehensive testing (unit, integration, E2E)", "estimated_hours": 20},
            {"step": 9, "phase": "Documentation", "description": "Complete documentation, API specs, and guides", "estimated_hours": 8},
            {"step": 10, "phase": "Review", "description": "Code review, QA, performance testing, refinements", "estimated_hours": 16}
        ]
        total_hours = 168

    else:  # epic
        steps = [
            {"step": 1, "phase": "Discovery", "description": "Stakeholder interviews and requirements analysis", "estimated_hours": 24},
            {"step": 2, "phase": "Planning", "description": "Break down into smaller features and create roadmap", "estimated_hours": 16},
            {"step": 3, "phase": "Architecture", "description": "Design system architecture, choose technologies", "estimated_hours": 32},
            {"step": 4, "phase": "Prototyping", "description": "Build proof-of-concept for key features", "estimated_hours": 40},
            {"step": 5, "phase": "Phase 1", "description": "Implement first set of features", "estimated_hours": 80},
            {"step": 6, "phase": "Phase 2", "description": "Implement second set of features", "estimated_hours": 80},
            {"step": 7, "phase": "Phase 3", "description": "Implement remaining features", "estimated_hours": 80},
            {"step": 8, "phase": "Integration", "description": "Integrate all phases", "estimated_hours": 32},
            {"step": 9, "phase": "Testing", "description": "Comprehensive testing and QA", "estimated_hours": 40},
            {"step": 10, "phase": "Documentation", "description": "Complete documentation and training materials", "estimated_hours": 24},
            {"step": 11, "phase": "Rollout", "description": "Phased rollout, monitoring, refinements", "estimated_hours": 32}
        ]
        total_hours = 480

    # Generate risk assessment
    risks = []
    if "database" in body_lower or "migration" in body_lower:
        risks.append({
            "risk": "Data migration complexity",
            "level": "high",
            "mitigation": "Plan rollback strategy, test migrations extensively"
        })
    if "authentication" in body_lower or "security" in body_lower:
        risks.append({
            "risk": "Security vulnerabilities",
            "level": "high",
            "mitigation": "Security audit, penetration testing before release"
        })
    if "performance" in body_lower:
        risks.append({
            "risk": "Performance degradation",
            "level": "medium",
            "mitigation": "Load testing, profiling, optimization"
        })
    if effort_level in ["large", "epic"]:
        risks.append({
            "risk": "Scope creep",
            "level": "medium",
            "mitigation": "Lock requirements early, use change control process"
        })

    if not risks:
        risks.append({
            "risk": "Requirements ambiguity",
            "level": "low",
            "mitigation": "Clarify requirements with stakeholders before implementation"
        })

    return {
        "affected_components": affected_components,
        "implementation_steps": steps,
        "total_estimated_hours": total_hours,
        "estimated_days": round(total_hours / 8, 1),
        "risks": risks
    }


@mcp.tool(
    name="analyze_feature",
    description=(
        "Analyze a feature request for feasibility and effort.\n\n"
        "**Access:** Developer, Admin\n"
        "**Parameters:**\n"
        "- repository: Owner/repo format\n"
        "- issue_number: GitHub issue number\n"
        "**Returns:** Feasibility analysis with effort estimate and high-level design\n\n"
        "**Phase 3**: Provides detailed feasibility analysis and implementation roadmap."
    )
)
@require_roles(['developer', 'admin'])
def analyze_feature(repository: str, issue_number: int):
    """
    Analyze feature request for feasibility.

    Phase 3 Implementation:
    - Fetches feature request from GitHub
    - Estimates effort level (small, medium, large, epic)
    - Generates high-level implementation plan
    - Identifies affected components
    - Provides risk assessment
    - Returns step-by-step roadmap
    """
    logger.info(f"🔍 analyze_feature called: {repository} issue #{issue_number}")

    # Check repository access
    access_check = check_repository_access(repository, action="analyze")
    if not access_check["allowed"]:
        logger.warning(f"❌ Repository access denied: {repository}")
        return {
            "error": "repository_not_allowed",
            "message": access_check["message"],
            "repository": repository
        }

    # Get GitHub client
    github_client = get_github_client_for_repo(repository)
    if not github_client:
        return {
            "error": "github_not_configured",
            "message": "No GitHub token configured for this repository. Set github_token in settings.yaml or GITHUB_TOKEN environment variable"
        }

    try:
        # Fetch issue
        logger.info(f"📥 Fetching issue #{issue_number} from {repository}")
        repo = github_client.get_repo(repository)
        issue = repo.get_issue(issue_number)

        # Check if it's actually a feature request
        labels = [label.name.lower() for label in issue.labels]
        is_feature = any(kw in labels for kw in ["enhancement", "feature", "feature request", "improvement"])

        # Estimate effort
        effort_level, effort_reason = calculate_feature_effort(
            issue.body or "",
            issue.title,
            labels
        )

        # Generate implementation plan
        implementation_plan = generate_implementation_plan(
            issue.title,
            issue.body or "",
            effort_level
        )

        logger.info(f"✅ Feature analysis complete: {effort_level} effort")

        # Determine feasibility
        if effort_level == "epic":
            feasibility = "feasible_with_planning"
            feasibility_note = "This is a large initiative requiring careful planning and phased implementation"
        elif effort_level == "large":
            feasibility = "feasible"
            feasibility_note = "Significant effort required but straightforward implementation"
        else:
            feasibility = "highly_feasible"
            feasibility_note = "Well-scoped feature with clear implementation path"

        return {
            "status": "analyzed",
            "phase": "3",
            "repository": repository,
            "issue_number": issue_number,
            "issue_title": issue.title,
            "issue_url": issue.html_url,
            "is_feature_request": is_feature,
            "feasibility": {
                "level": feasibility,
                "note": feasibility_note
            },
            "effort": {
                "level": effort_level,
                "reason": effort_reason,
                "estimated_hours": implementation_plan["total_estimated_hours"],
                "estimated_days": implementation_plan["estimated_days"]
            },
            "affected_components": implementation_plan["affected_components"],
            "implementation_plan": implementation_plan["implementation_steps"],
            "risks": implementation_plan["risks"],
            "recommendations": [
                "Break down large features into smaller, manageable issues",
                "Create proof-of-concept for risky components first",
                "Get stakeholder approval before significant implementation",
                "Consider iterative development with MVPs",
                "Plan for testing and documentation time"
            ],
            "next_steps": [
                "1. Review and refine requirements with stakeholders",
                "2. Break down into sub-issues if effort is large or epic",
                "3. Create technical design document",
                "4. Get team consensus on approach",
                "5. Begin implementation following the roadmap"
            ]
        }

    except Exception as e:
        logger.error(f"❌ Error analyzing feature: {e}", exc_info=True)
        return {
            "error": str(e),
            "message": "Failed to analyze feature request",
            "repository": repository,
            "issue_number": issue_number
        }
