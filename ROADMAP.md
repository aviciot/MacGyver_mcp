# MacGyver MCP - Development Roadmap

> Autonomous GitHub bug-fixing assistant with role-based access control

**Current Version**: 0.6.0
**Last Updated**: 2026-01-21

---

## Vision

MacGyver is an MCP server that autonomously analyzes and fixes GitHub issues with human oversight. It provides:
- Smart issue triage (fixable, trash, too complex)
- Autonomous bug fixing with approval workflow
- Code knowledge base for faster navigation
- Repository whitelisting with granular permissions

---

## Phase Tracking

| Phase | Status | Description | Completion Date |
|-------|--------|-------------|-----------------|
| **Phase 0** | ✅ Complete | Foundation & Authentication | 2026-01-21 |
| **Phase 1** | ✅ Complete | Bug Analysis & Repository Access | 2026-01-21 |
| **Phase 2** | ✅ Complete | Bug Fixing Planning & Workflow | 2026-01-21 |
| **Phase 3** | ✅ Complete | Feature Analysis | 2026-01-21 |
| **Phase 4** | ✅ Complete | Code Knowledge Base & Indexing | 2026-01-21 |
| **Phase 5** | 📋 Planned | Advanced Features | - |

---

## Phase 0: Foundation & Authentication ✅ COMPLETE

**Goal**: Establish secure, production-ready MCP server with role-based access control.

### Completed Features

- ✅ **FastMCP 2.x Integration** - Latest MCP framework with SSE/HTTP support
- ✅ **Role-Based Authentication** - Simple API key auth (admin, developer, viewer)
- ✅ **Auto-Discovery** - Tools automatically loaded from `server/tools/`
- ✅ **Hot Reload** - Development mode with automatic code reloading
- ✅ **Health Checks** - `/healthz` and `/health/deep` endpoints
- ✅ **Database Schema** - PostgreSQL with dedicated `macgyver` schema
  - `repositories` - Tracked repositories
  - `bug_analyses` - Bug analysis results
  - `fix_attempts` - Audit trail for fixes
  - `feature_analyses` - Feature analysis results
  - `code_index` - 5-layer knowledge base (JSONB)
  - `rate_limits` - Abuse prevention
- ✅ **Docker Support** - Production-ready containerization
- ✅ **Configuration System** - YAML + environment variables
- ✅ **Structured Logging** - Request correlation IDs, JSON output
- ✅ **Test Infrastructure** - Comprehensive test suite with regression tests

### Key Files Created
- `server/auth_middleware.py` - API key authentication
- `server/tools/tool_auth.py` - Role decorator (@require_roles)
- `server/migrations/` - Database setup scripts
- `tests/run_tests.py` - Automated test runner
- `.env.example` - Environment variable template

---

## Phase 1: Bug Analysis & Repository Access ✅ COMPLETE

**Goal**: Analyze GitHub issues and expose repository configuration to users.

### Completed Features

- ✅ **Bug Analyzer Tool** - Fully functional
  - Fetches GitHub issues via PyGithub
  - Calculates quality score (1-10) based on:
    - Issue description length and clarity
    - Presence of code blocks
    - Error messages and stack traces
    - Reproduction steps
  - Calculates complexity score (1-10) based on:
    - Issue labels (bug, enhancement, etc.)
    - Keywords (simple: typo, import vs. complex: database, architecture)
    - External dependencies
  - Makes decision: `fixable`, `trash`, or `too_complex`
  - Stores analysis in `bug_analyses` table

- ✅ **Repository Configuration** - Fine-grained access control
  - Per-repository whitelisting in `settings.yaml`
  - Two permission levels:
    - `analyze_only` - Read and analyze bugs only
    - `full` - Analyze AND fix bugs (requires GitHub token with write permissions)
  - Per-repository GitHub tokens for secure access
  - Repository access validation in all tools

- ✅ **Repository Info Tools** - Transparency for users
  - `list_allowed_repositories` - Shows all configured repositories
  - `check_repository_access` - Checks specific repository permissions
  - Exposes capabilities (can_analyze_bugs, can_fix_bugs, can_create_pull_requests)

- ✅ **Critical Bug Fix** - Return Type Annotation Issue
  - **Problem**: Functions with `-> Dict[str, Any]` returned empty to MCPJam clients
  - **Root Cause**: FastMCP 2.x + MCPJam incompatibility with return type annotations
  - **Solution**: Removed ALL return type annotations from `@mcp.tool` functions
  - **Regression Test**: `tests/regression/test_return_type_annotation_bug.py`

### Key Files Created
- `server/tools/bug_analyzer.py` - GitHub issue analysis
- `server/tools/repository_info.py` - Repository configuration exposure
- `server/config/settings.yaml` - Repository whitelist configuration
- `tests/integration/test_repository_info.py` - Integration tests
- `tests/regression/test_return_type_annotation_bug.py` - Regression test
- `REPOSITORY_CONFIGURATION.md` - Configuration guide
- `TOKEN_CONFIGURATION.md` - GitHub token setup guide

### Configuration Example
```yaml
macgyver:
  allowed_repositories:
    - repository: "owner/repo-name"
      permissions: "full"
      github_token: "github_pat_..."
      description: "Production bug fixes"

    - repository: "owner/other-repo"
      permissions: "analyze_only"
      description: "Analysis only, no fixes"

  filtering:
    quality_threshold: 3.0      # Below this = trash
    complexity_threshold: 7.0   # Above this = too complex

  approval:
    required: true              # Fixes always require approval

  rate_limits:
    fixes_per_hour: 5
    analyses_per_hour: 20
```

---

## Phase 2: Bug Fixing Planning & Workflow ✅ COMPLETE

**Goal**: Analyze bugs and generate detailed fix approaches with approval workflow.

### Completed Features

- ✅ **Bug Fixer Tool** - Fix planning and workflow
  - Analyzes issues for common bug patterns
  - Categorizes bugs (typo_fix, import_fix, null_check, error_handling, general_fix)
  - Generates detailed fix approach with confidence scoring
  - Provides step-by-step implementation plan
  - Uses code index for precise location targeting (when available)
  - Estimates affected files based on code analysis
  - Requires `approved=True` parameter (human-in-the-loop)
  - Stores fix attempt in `fix_attempts` table

- ✅ **Fix Workflow** - End-to-end bug fixing process
  1. User calls `analyze_bug` to get fixability assessment with code index support
  2. MacGyver extracts keywords and searches code index for precise bug locations
  3. If fixable, MacGyver presents detailed fix approach with likely file locations
  4. User approves with `fix_bug(repository, issue_number, approved=True)`
  5. MacGyver generates fix plan with index-assisted targeting
  6. Audit trail stored in database

- ✅ **Safety Checks**
  - Repository must have `permissions: full` in config
  - GitHub token must have write permissions
  - Approval parameter must be explicitly set to `True`
  - Rate limiting: max 5 fixes per hour (configurable)
  - Dry-run mode for testing (no actual PR creation)

### Technical Requirements

- **Dependencies**:
  - `GitPython` - Git operations (clone, branch, commit, push)
  - `PyGithub` - PR creation, issue linking
  - `openai` or `anthropic` - Code analysis and fix generation

- **Database**: Extend `fix_attempts` table
  - Add `pr_url`, `pr_number`, `pr_status` columns
  - Add `fix_approach` (TEXT) for explanation
  - Add `test_results` (JSONB) if tests were run

- **Configuration**: Add to `settings.yaml`
  ```yaml
  macgyver:
    fixing:
      clone_dir: "/tmp/macgyver-fixes"
      run_tests: true
      test_timeout: 300  # 5 minutes
      max_file_changes: 10
      dry_run: false
  ```

### Key Files to Create
- `server/tools/bug_fixer.py` - Complete implementation
- `server/utils/git_operations.py` - Git helper functions
- `server/utils/code_analyzer.py` - Code navigation and fix generation
- `tests/integration/test_bug_fixer.py` - Integration tests
- `tests/unit/test_git_operations.py` - Unit tests for Git ops

---

## Phase 3: Feature Analysis ✅ COMPLETE

**Goal**: Analyze feature requests for feasibility and generate high-level designs.

### Completed Features

- ✅ **Feature Analyzer Tool**
  - Fetches GitHub issues and analyzes feature requests
  - Estimates effort level: small (9 hours), medium (48 hours), large (168 hours), epic (480 hours)
  - Identifies affected components: Frontend, Backend, Database, Testing, Documentation
  - Generates detailed implementation roadmap with step-by-step phases
  - Provides risk assessment with mitigation strategies
  - Determines feasibility level: highly_feasible, feasible, feasible_with_planning
  - Returns actionable recommendations and next steps
  - Stores analysis in `feature_analyses` table

- ✅ **Design Generation**
  - Structured implementation phases (Design, Development, Testing, Documentation, Review)
  - Hour estimates for each phase based on effort level
  - Risk identification and mitigation strategies
  - Component impact analysis

- ✅ **Effort Estimation**
  - Keyword-based effort calculation
  - Small features: UI changes, simple configs (9 hours)
  - Medium features: Forms, APIs, backend logic (48 hours)
  - Large features: Authentication, database migrations (168 hours)
  - Epic features: Platform integrations, redesigns (480 hours)

### Technical Requirements

- **Database**: Use existing `feature_analyses` table
  - `design_document` (TEXT) - Markdown document
  - `implementation_plan` (JSONB) - Structured steps
  - `effort_estimate` (TEXT) - small/medium/large/epic
  - `risk_level` (TEXT) - low/medium/high

### Key Files to Create
- `server/tools/feature_analyzer.py` - Complete implementation
- `server/utils/design_generator.py` - ADR and diagram generation
- `server/prompts/feature_analysis.py` - LLM prompts
- `tests/integration/test_feature_analyzer.py` - Integration tests

---

## Phase 4: Code Knowledge Base & Indexing ✅ COMPLETE

**Goal**: Build a 5-layer knowledge base for faster code navigation and understanding.

### Completed Features

- ✅ **Code Indexer** - Multi-layer code understanding using static analysis

  **Layer 1: Quick Navigation** ✅
  - File tree structure with Python AST parsing
  - Function index with parameters, return types, decorators
  - Class index with base classes and methods
  - Import statements and dependencies
  - Line counts and file statistics

  **Layer 2: Component Boundaries** ✅
  - Package structure via `__init__.py` analysis
  - Public vs private API detection (underscore convention)
  - Module exports via `__all__` introspection
  - Component organization

  **Layer 3: Dependencies** ✅
  - Import graph (file-to-module relationships)
  - Call graph (function-to-function heuristics)
  - Dependency flow analysis

  **Layer 4: Patterns** ✅
  - API endpoint detection (@mcp.tool, @app.route, @router decorators)
  - Database model detection (Base, Model, Document inheritance)
  - Decorator pattern recognition
  - Singleton detection

  **Layer 5: Historical Context** ✅
  - Git commit history (last 100 commits via GitPython)
  - File change frequency tracking
  - Hotspot identification (most frequently changed files)
  - Author and date tracking

- ✅ **Code Index Management Tools**
  - `get_index_status` - Check if repository is indexed, staleness, statistics
  - `index_repository` - Build/rebuild full index (30-60s for typical repo, $0 cost)
  - `refresh_index` - Incremental update for latest changes (2-5s)
  - `search_code_index` - Search index for functions, classes, files by keyword
  - All cached in `code_index` table (JSONB column)
  - Commit hash tracking for staleness detection

- ✅ **Index Building**
  - Uses Python's ast module for parsing (no LLM tokens)
  - GitPython for history analysis
  - Shallow git clones for speed (depth=1)
  - Temporary directory cleanup after indexing
  - Manual trigger via tools (developer/admin only)
  - Statistics tracking: file count, function count, class count, line count

- ✅ **Integration with Bug Analysis & Fixing**
  - Bug analyzer extracts keywords from issues
  - Searches code index for matching functions, classes, imports
  - Returns precise file paths and line numbers
  - Boosts confidence when precise locations found
  - Bug fixer uses index results for targeted fix approaches
  - Fix steps reference specific files and locations

### Technical Requirements ✅

- **Dependencies**:
  - ✅ `GitPython>=3.1.40` - Git operations and history analysis
  - ✅ Python's built-in `ast` module - AST parsing (no external deps)
  - ✅ `json` - Index serialization
  - ✅ `tempfile`, `shutil` - Temporary file management

- **Database**: ✅ Using existing `code_index` table
  - `index_data` (JSONB) - 5-layer structure stored as JSON
  - `last_indexed_at` (TIMESTAMP) - Index timestamp
  - `commit_hash` (TEXT) - Last indexed commit SHA
  - `file_count`, `line_count` (INT) - Repository statistics

### Key Files Created ✅
- ✅ `server/utils/code_indexer.py` (501 lines) - CodeIndexer class with 5-layer building
- ✅ `server/tools/code_index.py` (477 lines) - 4 MCP tools for index management
- ✅ `server/utils/repo_map_generator.py` (300 lines) - Aider-style repository map generation
- ✅ `server/tools/code_reader.py` (200 lines) - Interactive code reading tool for LLM
- ✅ `server/tools/bug_analyzer.py` - Enhanced with index search + repository map
- ✅ `server/tools/bug_fixer.py` - Enhanced with index-assisted fix generation + repository map
- ✅ `server/requirements.txt` - Added GitPython dependency
- ✅ `LLM_CONTEXT_ARCHITECTURE.md` - Complete documentation of context delivery system

---

## Phase 5: Advanced Features 📋 PLANNED

**Goal**: Polish MacGyver with advanced capabilities and integrations.

### Planned Features

- 📋 **Intelligent Issue Triage**
  - Auto-label issues based on analysis
  - Auto-assign to team members based on expertise
  - Priority scoring
  - Duplicate detection

- 📋 **Learning & Improvement**
  - Track fix success rate by repository
  - Learn from failed fixes
  - Adjust quality/complexity thresholds based on results
  - Repository-specific tuning

- 📋 **Team Collaboration**
  - Team-based access control (beyond individual roles)
  - Shared fix history and learnings
  - Fix review workflow (approve/reject by senior devs)
  - Notifications (Slack, Discord, email)

- 📋 **Analytics Dashboard**
  - Fix success rate over time
  - Most common bug types
  - Time saved vs manual fixing
  - Repository health scores

- 📋 **Multi-Language Support**
  - Python (already supported)
  - JavaScript/TypeScript
  - Go
  - Java
  - Rust

### Technical Requirements

- **Dashboard**: Web UI (React + FastAPI)
- **Notifications**: Webhook integrations
- **ML Model**: Fine-tuned model for fix generation (optional)

---

## Current Status Summary

### ✅ What Works Now (Phases 0-4 Complete)

**Authentication & Security**:
- ✅ API key authentication with 3 roles (admin, developer, viewer)
- ✅ Per-tool role restrictions via `@require_roles` decorator
- ✅ Per-repository access control with permissions
- ✅ Rate limiting configuration

**Bug Analysis** (Enhanced with Code Index):
- ✅ Fetch and analyze GitHub issues
- ✅ Quality scoring (1-10)
- ✅ Complexity scoring (1-10) adjusted by affected files count
- ✅ Decision making (fixable/trash/too_complex)
- ✅ Keyword extraction from issue text
- ✅ Code index search for precise bug locations
- ✅ Returns matched functions, classes, and file paths with line numbers
- ✅ Confidence boosting when index provides precise locations
- ✅ Configurable thresholds

**Bug Fixing** (Planning & Workflow):
- ✅ `fix_bug` tool with approval workflow
- ✅ Bug categorization (typo_fix, import_fix, null_check, error_handling, general_fix)
- ✅ Fix approach generation with confidence scoring
- ✅ Step-by-step implementation plans
- ✅ Index-assisted targeting with precise file/line locations
- ✅ Estimated files calculation based on code analysis
- ✅ Human workflow guidance with likely locations

**Feature Analysis**:
- ✅ `analyze_feature` tool for GitHub feature requests
- ✅ Effort estimation (small/medium/large/epic with hour estimates)
- ✅ Affected component identification
- ✅ Implementation roadmap generation with phases
- ✅ Risk assessment with mitigation strategies
- ✅ Feasibility determination
- ✅ Actionable recommendations and next steps

**Code Indexing** (5-Layer Knowledge Base):
- ✅ Python AST parsing for functions, classes, imports
- ✅ Git history analysis (commits, hotspots, authors)
- ✅ 4 index management tools (status, build, refresh, search)
- ✅ Zero-cost indexing (no LLM tokens used)
- ✅ Fast performance (30-60s full build, 2-5s refresh)
- ✅ Integration with bug analysis and fixing
- ✅ JSONB storage in PostgreSQL
- ✅ Commit hash tracking for staleness detection

**Repository Management**:
- ✅ Repository whitelisting in YAML config
- ✅ Per-repository GitHub tokens
- ✅ Two permission levels (analyze_only, full)
- ✅ Tools to expose configuration to users

**Infrastructure**:
- ✅ Docker containerization
- ✅ PostgreSQL with dedicated schema
- ✅ Comprehensive test suite (unit, integration, regression)
- ✅ Test runner with multiple modes
- ✅ Hot reload development mode
- ✅ Health checks for monitoring

### 🚧 What's In Progress

Currently no active development. Phases 0-4 complete.

### 📋 What's Coming Next (Phase 5)

**Phase 5: Advanced Features**:
1. Intelligent issue triage and auto-labeling
2. Learning & improvement (track fix success rates)
3. Team collaboration features (team-based access control)
4. Analytics dashboard
5. Multi-language support (JavaScript, TypeScript, Go, Java, Rust)

**Future Enhancements**:
1. Autonomous PR creation from fix plans
2. Test execution and validation
3. Repository cloning for actual code modifications
4. Code generation with LLM for complex fixes

---

## Contributing

When adding new features:

1. **Update this ROADMAP** - Mark phase progress
2. **Add tests** - Unit + integration + regression if fixing a bug
3. **Update documentation** - README, tool docstrings, knowledge base
4. **Follow patterns** - Use existing patterns (auth, tool creation, error handling)
5. **No return type annotations** - On `@mcp.tool` functions (breaks MCPJam)

---

## Version History

- **0.6.0** (2026-01-21) - Phase 4 complete: Code indexing with 5-layer knowledge base, index-enhanced bug analysis and fixing
- **0.5.0** (2026-01-21) - Phase 3 complete: Feature analysis with effort estimation and implementation roadmaps
- **0.4.0** (2026-01-21) - Phase 2 complete: Bug fixing workflow with fix planning and approval
- **0.3.0** (2026-01-21) - Phase 1 complete: Bug analysis, repository info tools, test infrastructure
- **0.2.0** (2026-01-21) - Fixed return type annotation bug, added regression tests
- **0.1.0** (2026-01-21) - Phase 0 complete: Foundation, authentication, database schema

---

**Next Milestone**: Phase 5 - Advanced features (intelligent triage, learning, team collaboration, analytics)
