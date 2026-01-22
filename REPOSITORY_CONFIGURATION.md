# MacGyver MCP - Repository Configuration

> **Security Feature:** MacGyver only works on specifically configured repositories

---

## Overview

MacGyver uses a **repository whitelist** to control which GitHub repos it can access. This prevents unauthorized analysis or fixes on random repositories.

### Two Permission Levels:

1. **`analyze_only`** - Read-only (can analyze bugs, cannot fix)
2. **`full`** - Read + Write (can analyze AND fix bugs)

---

## Configuration File

Edit: `server/config/settings.yaml`

```yaml
macgyver:
  allowed_repositories:
    # Example 1: Full access (analyze + fix)
    - repository: "aviciot/mcp_db_performance_v2"
      permissions: "full"
      description: "Main MCP project - full access"

    # Example 2: Analyze only (no fixes)
    - repository: "facebook/react"
      permissions: "analyze_only"
      description: "React - analysis only, no fixes"

    # Example 3: Another analyze-only repo
    - repository: "microsoft/vscode"
      permissions: "analyze_only"
      description: "VS Code - read-only analysis"
```

---

## How It Works

### When You Ask MacGyver to Analyze:

```
"Analyze issue #123 from facebook/react"
```

**MacGyver checks:**
1. Is `facebook/react` in allowed_repositories? ✅
2. Does it have `analyze_only` or `full` permission? ✅
3. Allow the analysis ✅

### When You Ask MacGyver to Fix:

```
"Fix issue #123 from facebook/react"
```

**MacGyver checks:**
1. Is `facebook/react` in allowed_repositories? ✅
2. Does it have `full` permission? ❌ (only has `analyze_only`)
3. **BLOCKED** ❌

**Error message:**
```
Repository 'facebook/react' is analyze-only. Cannot fix bugs.
```

---

## Access Scenarios

### Scenario 1: Repository Not Configured

**You ask:**
```
"Analyze issue #1 from some/random-repo"
```

**MacGyver responds:**
```
❌ Error: repository_not_allowed
Message: Repository 'some/random-repo' is not in allowed list.
         Contact admin to add it.
```

### Scenario 2: Analyze-Only Repository

**You ask:**
```
"Analyze issue #100 from facebook/react"
```

**MacGyver responds:**
```
✅ Success: Analysis complete
Quality: 8/10
Complexity: 5/10
Decision: fixable
```

**Then you ask:**
```
"Fix issue #100 from facebook/react"
```

**MacGyver responds:**
```
❌ Error: repository_not_allowed
Message: Repository 'facebook/react' is analyze-only. Cannot fix bugs.
```

### Scenario 3: Full Access Repository

**You ask:**
```
"Analyze issue #50 from aviciot/mcp_db_performance_v2"
```

**MacGyver responds:**
```
✅ Success: Analysis complete
Quality: 9/10
Complexity: 4/10
Decision: fixable
```

**Then you ask:**
```
"Fix issue #50 from aviciot/mcp_db_performance_v2"
```

**MacGyver responds:**
```
✅ Success: Fix in progress
PR created: https://github.com/aviciot/mcp_db_performance_v2/pull/51
```

---

## Adding Repositories

### Step 1: Edit Configuration

Edit `server/config/settings.yaml`:

```yaml
macgyver:
  allowed_repositories:
    # Add your repository here
    - repository: "your-org/your-repo"
      permissions: "full"  # or "analyze_only"
      description: "Your project description"
```

### Step 2: Restart MacGyver

```bash
cd macgyver_mcp
docker-compose restart
```

### Step 3: Verify

Check logs:
```bash
docker logs macgyver_mcp | grep "allowed_repositories"
```

---

## Permission Types

### `analyze_only`

**What MacGyver CAN do:**
- ✅ Read GitHub issues
- ✅ Analyze quality and complexity
- ✅ Provide recommendations
- ✅ Save analysis to database

**What MacGyver CANNOT do:**
- ❌ Clone the repository
- ❌ Create branches
- ❌ Make code changes
- ❌ Create pull requests
- ❌ Push to GitHub

**Use for:**
- External/public repos you want to learn from
- Repos you don't have write access to
- Testing/evaluation purposes

### `full`

**What MacGyver CAN do:**
- ✅ Everything in `analyze_only` PLUS:
- ✅ Clone the repository
- ✅ Create fix branches
- ✅ Make code changes
- ✅ Run tests
- ✅ Create pull requests
- ✅ Push to GitHub

**Use for:**
- Your own repositories
- Repos where you want automated fixes
- Internal/private repos with write access

---

## Security Best Practices

### 1. Start with `analyze_only`
Always start with `analyze_only` permission for new repos. Upgrade to `full` only after testing.

### 2. Limit Full Access
Only give `full` permission to repos you trust and own.

### 3. Use Separate Tokens
Use different GitHub tokens for:
- **Read-only token** for `analyze_only` repos
- **Write token** for `full` repos (future enhancement)

### 4. Review Regularly
Periodically review your allowed_repositories list and remove unused entries.

### 5. Monitor Database
Check `bug_analyses` table to see which repos are being analyzed:

```sql
SELECT repository, COUNT(*) as analyses
FROM macgyver.bug_analyses
GROUP BY repository
ORDER BY analyses DESC;
```

---

## Configuration Examples

### Example 1: Learning from Open Source

```yaml
macgyver:
  allowed_repositories:
    - repository: "facebook/react"
      permissions: "analyze_only"
      description: "Learn from React issues"

    - repository: "microsoft/vscode"
      permissions: "analyze_only"
      description: "Study VS Code patterns"

    - repository: "vercel/next.js"
      permissions: "analyze_only"
      description: "Next.js issue analysis"
```

### Example 2: Internal Projects Only

```yaml
macgyver:
  allowed_repositories:
    - repository: "mycompany/backend-api"
      permissions: "full"
      description: "Backend API - full automation"

    - repository: "mycompany/frontend-app"
      permissions: "full"
      description: "Frontend - full automation"

    - repository: "mycompany/shared-libs"
      permissions: "analyze_only"
      description: "Shared libs - analysis only"
```

### Example 3: Mixed Permissions

```yaml
macgyver:
  allowed_repositories:
    # Your repos - full access
    - repository: "aviciot/mcp_db_performance_v2"
      permissions: "full"
      description: "Main project"

    - repository: "aviciot/analytics_mcp"
      permissions: "full"
      description: "Analytics MCP"

    # Learning repos - read only
    - repository: "anthropics/anthropic-sdk-python"
      permissions: "analyze_only"
      description: "Study Anthropic patterns"

    - repository: "langchain-ai/langchain"
      permissions: "analyze_only"
      description: "Study LangChain issues"
```

---

## Troubleshooting

### Error: "No repositories configured"

**Problem:** No repositories in allowed_repositories list

**Solution:** Add at least one repository to settings.yaml

### Error: "Repository not in allowed list"

**Problem:** You tried to analyze a repo that's not configured

**Solution:** Add the repository to settings.yaml and restart

### Error: "Repository is analyze-only"

**Problem:** You tried to fix a bug in an `analyze_only` repo

**Solution:** Change permissions to `full` or just use analysis

### Changes Not Applied

**Problem:** Updated settings.yaml but still getting old behavior

**Solution:** Restart MacGyver:
```bash
docker-compose restart
```

---

## Summary

✅ **MacGyver only works on configured repositories**
✅ **Two permission levels: analyze_only and full**
✅ **Whitelist prevents unauthorized access**
✅ **Easy to add/remove repositories**
✅ **Security by default**

**To get started:**
1. Edit `server/config/settings.yaml`
2. Add your repositories
3. Set permissions
4. Restart MacGyver
5. Test with analysis first

**MacGyver will now only work on YOUR configured repos!** 🔒
