# MacGyver MCP 🛠️

> Autonomous GitHub bug-fixing assistant with role-based access control

MacGyver is an MCP (Model Context Protocol) server that analyzes GitHub issues, determines fixability, and (in future phases) autonomously creates pull requests to fix bugs with human oversight.

**Current Version**: 0.3.0 (Phase 1 Complete)

---

## 🎯 What is MacGyver?

MacGyver is your AI assistant for GitHub issue management:

- **Smart Triage**: Analyzes issues to determine if they're fixable, trash, or too complex
- **Quality Scoring**: Rates issue quality (1-10) based on clarity, detail, and structure
- **Complexity Assessment**: Evaluates technical complexity (1-10) from simple typos to architectural changes
- **Repository Whitelisting**: Fine-grained control over which repositories MacGyver can access
- **Permission Levels**: Analyze-only or full access (with autonomous fixing)
- **Role-Based Access**: Three roles (viewer, developer, admin) with appropriate tool access

---

## ✨ Current Features (Phase 0-1 Complete)

### Bug Analysis ✅
- Fetches GitHub issues via API
- Calculates quality score based on:
  - Description clarity and length
  - Code blocks and error messages
  - Reproduction steps
- Calculates complexity score based on:
  - Issue labels and keywords
  - Multi-file changes
  - External dependencies
- Makes decision: `fixable`, `trash`, or `too_complex`
- Configurable quality and complexity thresholds

### Repository Management ✅
- Repository whitelisting in YAML configuration
- Two permission levels:
  - `analyze_only` - Read and analyze only
  - `full` - Analyze AND fix (requires GitHub token with write permissions)
- Per-repository GitHub tokens for secure access
- Tools to expose configuration: `list_allowed_repositories`, `check_repository_access`

### Security & Access Control ✅
- API key authentication
- Three roles with different tool access:
  - **Viewer**: Read-only (knowledge base, repository list)
  - **Developer**: Analyze bugs and features
  - **Admin**: Full access including bug fixes
- Per-tool role restrictions via `@require_roles` decorator
- Rate limiting (configurable per action)

### Infrastructure ✅
- FastMCP 2.x with SSE/HTTP support
- PostgreSQL with dedicated `macgyver` schema (6 tables, 2 views)
- Docker containerization
- Hot reload development mode
- Comprehensive test suite (unit, integration, regression)
- Health checks for monitoring

---

## 🚀 Quick Start

### Prerequisites

- Docker and Docker Compose
- PostgreSQL database (included in docker-compose or use external)
- GitHub personal access token (for analyzing issues)

### 1. Clone and Setup

```bash
git clone <repository-url> macgyver_mcp
cd macgyver_mcp

# Copy environment template
cp .env.example .env
```

### 2. Configure Environment

Edit `.env` and set your tokens:

```bash
# Authentication (CHANGE THESE!)
ADMIN_TOKEN=your_secure_admin_token_here
DEV_TOKEN_1=your_secure_dev_token_here
VIEWER_TOKEN=your_secure_viewer_token_here

# GitHub API
GITHUB_TOKEN=github_pat_YOUR_TOKEN_HERE

# Database
POSTGRES_HOST=localhost
POSTGRES_PORT=5435
POSTGRES_DB=omni
POSTGRES_USER=macgyver
POSTGRES_PASSWORD=macgyver
POSTGRES_SCHEMA=macgyver
```

### 3. Configure Repositories

Edit `server/config/settings.yaml` to whitelist repositories:

```yaml
macgyver:
  allowed_repositories:
    # Full access - can analyze AND fix
    - repository: "owner/repo-name"
      permissions: "full"
      github_token: "github_pat_11A5SKSNA0..."  # Token with write access
      description: "Production repository"

    # Analyze-only - read-only access
    - repository: "owner/other-repo"
      permissions: "analyze_only"
      description: "Analysis only, no fixes"

  filtering:
    quality_threshold: 3.0      # Below this = trash
    complexity_threshold: 7.0   # Above this = too complex

  approval:
    required: true              # Fixes require explicit approval

  rate_limits:
    fixes_per_hour: 5
    analyses_per_hour: 20
```

### 4. Start MacGyver

```bash
# Build and start
docker-compose up -d

# Check logs
docker-compose logs -f

# Verify health
curl http://localhost:8200/healthz
# Expected: OK
```

### 5. Run Tests

```bash
# Run all tests
docker exec macgyver_mcp python tests/run_tests.py

# Run only regression tests (fast)
docker exec macgyver_mcp python tests/run_tests.py --regression

# Run integration tests (requires running server)
docker exec macgyver_mcp python tests/run_tests.py --integration
```

---

## 🔧 Usage

### From Claude Desktop

Add to your `claude_desktop_config.json`:

```json
{
  "mcpServers": {
    "macgyver": {
      "url": "http://localhost:8200/mcp",
      "headers": {
        "Authorization": "Bearer your_admin_token_here"
      }
    }
  }
}
```

Then restart Claude Desktop.

### From MCPJam (Direct Testing)

1. Open MCPJam
2. Connect to: `http://localhost:8200/mcp`
3. Set Authorization header: `Bearer your_admin_token_here`
4. Use available tools

### Example: Analyze a Bug

```
Please analyze bug #123 in repository owner/repo-name
```

MacGyver will:
1. Fetch the GitHub issue
2. Calculate quality and complexity scores
3. Determine if it's fixable, trash, or too complex
4. Return detailed analysis with confidence score

---

## 📚 Available Tools

### All Roles (Viewer, Developer, Admin)

**`list_allowed_repositories`**
- Lists all repositories MacGyver can work with
- Shows permissions and capabilities for each repository
- No parameters required

**`check_repository_access(repository)`**
- Checks if a specific repository is allowed
- Returns permissions and capabilities
- Parameters:
  - `repository` (string): Repository in 'owner/repo' format

**`list_knowledge_base_topics()`**
- Lists available documentation topics
- Returns help topics for learning about MacGyver

**`get_knowledge_base_content(topic)`**
- Reads specific documentation
- Parameters:
  - `topic` (string): Topic name (e.g., "overview", "workflows")

### Developer & Admin Roles

**`analyze_bug(repository, issue_number)`**
- Analyzes a GitHub issue for fixability
- Returns: decision, confidence, quality score, complexity score, summary
- Parameters:
  - `repository` (string): Repository in 'owner/repo' format
  - `issue_number` (int): GitHub issue number
- Stores analysis in database

**`analyze_feature(repository, issue_number)`** *[Coming in Phase 3]*
- Analyzes feature requests for feasibility
- Generates high-level design
- Parameters: same as analyze_bug

### Admin Only

**`fix_bug(repository, issue_number, approved)`** *[Coming in Phase 2]*
- Autonomously fixes a bug and creates pull request
- Requires explicit approval
- Parameters:
  - `repository` (string): Repository in 'owner/repo' format
  - `issue_number` (int): GitHub issue number
  - `approved` (bool): Must be `true` to proceed
- Returns: PR URL and fix details

**`get_code_index(repository, layer)`** *[Coming in Phase 4]*
- Loads code knowledge base for repository
- 5 layers: quick_nav, components, dependencies, patterns, history
- Parameters:
  - `repository` (string): Repository in 'owner/repo' format
  - `layer` (string): Which layer to load (default: "all")

---

## 🏗️ Project Structure

```
macgyver_mcp/
├── .env                              # Environment variables (git-ignored)
├── .env.example                      # Environment template
├── docker-compose.yml                # Docker orchestration
├── Dockerfile                        # Container definition
├── ROADMAP.md                        # Development phases and features
├── README.md                         # This file
│
├── server/                           # Python application
│   ├── server.py                     # Starlette app + middleware
│   ├── mcp_app.py                    # FastMCP instance
│   ├── config.py                     # Configuration loader
│   ├── auth_middleware.py            # API key authentication
│   │
│   ├── config/
│   │   └── settings.yaml             # MacGyver configuration
│   │
│   ├── tools/                        # MCP Tools (auto-discovered)
│   │   ├── bug_analyzer.py           # ✅ Bug analysis (fully functional)
│   │   ├── bug_fixer.py              # 🚧 Bug fixing (Phase 2)
│   │   ├── feature_analyzer.py       # 📋 Feature analysis (Phase 3)
│   │   ├── code_index.py             # 📋 Code knowledge base (Phase 4)
│   │   ├── repository_info.py        # ✅ Repository configuration tools
│   │   ├── tool_auth.py              # Role-based access control decorator
│   │   └── help_tools.py             # Knowledge base access
│   │
│   ├── migrations/                   # Database migrations
│   │   ├── 000_create_user.sql       # Creates macgyver user
│   │   └── 001_macgyver_schema.sql   # Creates schema and tables
│   │
│   └── utils/                        # Utility modules
│       ├── import_utils.py           # Tool auto-discovery
│       ├── config_validator.py       # Configuration validation
│       ├── request_logging.py        # Request logging
│       └── rate_limiting.py          # Rate limiting middleware
│
├── tests/                            # Test suite
│   ├── run_tests.py                  # Test runner
│   ├── conftest.py                   # Pytest configuration
│   ├── unit/                         # Unit tests (fast, isolated)
│   ├── integration/                  # Integration tests (MCP protocol)
│   │   ├── test_macgyver.py          # Comprehensive MCP test
│   │   ├── test_macgyver_simple.py   # Simple HTTP test
│   │   └── test_repository_info.py   # Repository info tools test
│   ├── regression/                   # Regression tests (prevent known bugs)
│   │   └── test_return_type_annotation_bug.py
│   └── debug/                        # Debug files (not automated)
│
└── scripts/                          # Utility scripts
    └── setup_database.py             # Database initialization
```

---

## 🧪 Testing

MacGyver has a comprehensive test suite organized by category:

### Regression Tests
**Purpose**: Prevent known bugs from returning.
```bash
python tests/run_tests.py --regression
```

**Current Tests**:
- `test_return_type_annotation_bug.py` - Ensures no tool functions have return type annotations (breaks MCPJam compatibility)

### Integration Tests
**Purpose**: Test MCP protocol, authentication, tool execution.
```bash
python tests/run_tests.py --integration
```

**Current Tests**:
- `test_macgyver_simple.py` - Health, auth, tools, RBAC
- `test_repository_info.py` - Repository configuration tools

### Unit Tests
**Purpose**: Fast, isolated tests for individual components.
```bash
python tests/run_tests.py --unit
```

**Status**: 🚧 To be added in future phases

### Run All Tests
```bash
# All tests
python tests/run_tests.py

# Quick tests (unit + regression, no integration)
python tests/run_tests.py --quick
```

See `tests/README.md` for detailed testing documentation.

---

## 📖 Documentation

- **[ROADMAP.md](ROADMAP.md)** - Development phases, features, and progress
- **[REPOSITORY_CONFIGURATION.md](REPOSITORY_CONFIGURATION.md)** - Repository whitelisting guide
- **[TOKEN_CONFIGURATION.md](TOKEN_CONFIGURATION.md)** - GitHub token setup guide
- **[SETUP_STATUS.md](SETUP_STATUS.md)** - Initial setup and verification guide
- **[tests/README.md](tests/README.md)** - Testing guide and regression testing

---

## 🐛 Known Issues & Workarounds

### Return Type Annotation Bug (FIXED)
**Issue**: Tool functions with `-> Dict[str, Any]` returned empty values to MCPJam clients.

**Root Cause**: FastMCP 2.x incompatibility with return type annotations.

**Solution**: Removed all return type annotations from `@mcp.tool` functions.

**Regression Test**: `tests/regression/test_return_type_annotation_bug.py` ensures this doesn't happen again.

### PostgreSQL Config Warnings (FIXED)
**Issue**: Warnings about missing POSTGRES_* environment variables on startup.

**Root Cause**: Unused `database:` section in settings.yaml from template_mcp.

**Solution**: Removed entire `database:` section. MacGyver uses its own dedicated tables in the `macgyver` schema.

---

## 🗺️ Roadmap

**Phase 0** ✅ Foundation & Authentication
**Phase 1** ✅ Bug Analysis & Repository Access (Current)
**Phase 2** 🚧 Bug Fixing Implementation (In Progress)
**Phase 3** 📋 Feature Analysis
**Phase 4** 📋 Code Knowledge Base
**Phase 5** 📋 Advanced Features (ML, notifications, dashboard)

See [ROADMAP.md](ROADMAP.md) for detailed phase plans.

---

## 🤝 Contributing

### Adding New Tools

1. Create `server/tools/your_tool.py`
2. Use the correct decorator pattern:
   ```python
   from mcp_app import mcp
   from tools.tool_auth import require_roles

   @mcp.tool(
       name="your_tool_name",
       description="Clear description of what this tool does"
   )
   @require_roles(['admin'])  # or ['developer', 'admin'], etc.
   def your_tool(param: str):  # NO return type annotation!
       """Tool implementation."""
       return {"result": "value"}
   ```
3. **CRITICAL**: Do NOT add return type annotations (breaks MCPJam)
4. Add tests: `tests/integration/test_your_tool.py`
5. Update ROADMAP.md with progress

### Adding Regression Tests

When you fix a bug:

1. Create `tests/regression/test_<bug_name>.py`
2. Document the bug in the file docstring (problem, root cause, solution)
3. Write a test that would have caught the bug
4. Ensure the test passes with your fix

See `tests/README.md` for detailed guidelines.

---

## 📊 Database Schema

MacGyver uses a dedicated PostgreSQL schema with the following tables:

**`repositories`** - Tracked repositories
- `id`, `full_name`, `last_analyzed_at`, `analysis_count`, `fix_count`

**`bug_analyses`** - Bug analysis results
- `id`, `repository_id`, `issue_number`, `decision`, `confidence`, `quality_score`, `complexity_score`, `summary`, `analyzed_at`

**`fix_attempts`** - Audit trail for fixes
- `id`, `analysis_id`, `status`, `pr_url`, `fix_approach`, `created_at`, `completed_at`, `error_message`

**`feature_analyses`** - Feature analysis results (Phase 3)
- `id`, `repository_id`, `issue_number`, `feasibility`, `effort_estimate`, `design_document`, `analyzed_at`

**`code_index`** - 5-layer knowledge base (Phase 4)
- `id`, `repository_id`, `index_data` (JSONB), `last_indexed_at`, `commit_hash`

**`rate_limits`** - Abuse prevention
- `id`, `user_identifier`, `action`, `count`, `window_start`

**Views**:
- `bug_stats` - Analysis statistics by repository
- `fix_stats` - Fix success rates

---

## 🔐 Security

### Authentication
- API key-based authentication
- Three roles: viewer, developer, admin
- Per-tool role restrictions
- Rate limiting per action type

### Repository Access
- Whitelist-only access (no repository = no access)
- Two permission levels: analyze_only, full
- Per-repository GitHub tokens (not shared across repos)
- Explicit approval required for bug fixes

### GitHub Tokens
- Use fine-grained personal access tokens
- Minimum required permissions:
  - **Analyze-only repos**: Read access to issues
  - **Full access repos**: Read + Write access to code, PRs, issues

---

## 📞 Support

### Troubleshooting

**Connection refused**:
```bash
# Check MacGyver is running
docker ps | grep macgyver_mcp

# Check logs
docker logs macgyver_mcp

# Verify health endpoint
curl http://localhost:8200/healthz
```

**Authentication errors**:
```bash
# Verify tokens in .env
cat .env | grep TOKEN

# Restart after changing tokens
docker-compose restart
```

**Tool not found**:
```bash
# Check server logs for tool loading errors
docker logs macgyver_mcp | grep "Loading tools"

# Verify tool files exist
ls server/tools/
```

### Getting Help

1. Check [ROADMAP.md](ROADMAP.md) for feature status
2. Review logs: `docker logs macgyver_mcp`
3. Run tests: `docker exec macgyver_mcp python tests/run_tests.py`
4. Check GitHub issues in your repository

---

## 📝 License

MIT License - See LICENSE file for details.

---

## 🙏 Acknowledgments

Built with:
- [FastMCP](https://github.com/jlowin/fastmcp) - MCP framework
- [PyGithub](https://github.com/PyGithub/PyGithub) - GitHub API client
- [PostgreSQL](https://www.postgresql.org/) - Database
- [Starlette](https://www.starlette.io/) - ASGI framework

---

**MacGyver MCP** - Your autonomous GitHub assistant 🛠️
