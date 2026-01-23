# MacGyver MCP - GitHub Token Configuration

> **Why each repo needs its own token**

---

## The Simple Explanation

### To ANALYZE bugs (read issues):
- ✅ Needs **READ** permission
- ✅ Any GitHub token works (even public read-only)

### To FIX bugs (make changes):
- ✅ Needs **WRITE** permission
- ✅ Needs token that can:
  - Create branches
  - Make commits
  - Create pull requests
  - Push to the repository

**Different repos = Different permissions = Different tokens needed!**

---

## Example Scenario

### Your Repos (Write Access):

**Repository:** `aviciot/mcp_db_performance_v2`
- You OWN this repo
- MacGyver needs to FIX bugs
- **Needs token with WRITE access**

### External Repos (Read Access):

**Repository:** `facebook/react`
- You DON'T own this repo
- MacGyver can only ANALYZE bugs
- **Needs token with READ access only**

---

## How to Configure

### Step 1: Get GitHub Tokens

#### Token for YOUR repos (WRITE access):

1. Go to: https://github.com/settings/tokens
2. Click "Generate new token (classic)"
3. Name: "MacGyver Write Token"
4. Select scopes:
   - ✅ `repo` (Full control of private repositories)
5. Click "Generate token"
6. Copy the token: `github_pat_11XXXXXXXXXXXXXXXXXXXXXXXXXXXXX`

#### Token for EXTERNAL repos (READ access):

1. Go to: https://github.com/settings/tokens
2. Click "Generate new token (classic)"
3. Name: "MacGyver Read Token"
4. Select scopes:
   - ✅ `public_repo` (Access public repositories only)
5. Click "Generate token"
6. Copy the token: `github_pat_22XXXXXXXXXXXXXXXXXXXXXXXXXXXXX`

---

### Step 2: Add Tokens to `.env`

Edit: `macgyver_mcp/.env`

```bash
# Default token (fallback)
GITHUB_TOKEN=github_pat_default_token_here

# Token with WRITE access to your repos
MCP_DB_PERF_TOKEN=github_pat_11XXXXXXXXXXXXXXXXXXXXXXXXXXXXX

# Token with READ access to public repos
GITHUB_PUBLIC_TOKEN=github_pat_22XXXXXXXXXXXXXXXXXXXXXXXXXXXXX
```

---

### Step 3: Configure Repositories with Tokens

Edit: `server/config/settings.yaml`

```yaml
macgyver:
  allowed_repositories:
    # Your repo - full access with WRITE token
    - repository: "aviciot/mcp_db_performance_v2"
      permissions: "full"
      github_token: "${MCP_DB_PERF_TOKEN}"  # ← Uses WRITE token
      description: "Main project - can analyze and fix"

    # External repo - analyze only with READ token
    - repository: "facebook/react"
      permissions: "analyze_only"
      github_token: "${GITHUB_PUBLIC_TOKEN}"  # ← Uses READ token
      description: "React - analysis only"

    # Another external repo - analyze only
    - repository: "microsoft/vscode"
      permissions: "analyze_only"
      github_token: "${GITHUB_PUBLIC_TOKEN}"  # ← Same READ token
      description: "VS Code - analysis only"
```

---

### Step 4: Restart MacGyver

```bash
cd macgyver_mcp
docker-compose restart
```

---

## Token Requirements by Permission

### `analyze_only` Permission

**What MacGyver does:**
- Reads GitHub issues via API
- No writes to repository

**Token needs:**
- ✅ READ access to issues
- ❌ NO write access needed

**GitHub scopes:**
- `public_repo` (for public repos)
- OR `repo:status`, `repo:invite` (minimal)

**Example:**
```yaml
- repository: "facebook/react"
  permissions: "analyze_only"
  github_token: "${GITHUB_PUBLIC_TOKEN}"  # READ token
```

---

### `full` Permission

**What MacGyver does:**
- Reads GitHub issues
- Clones repository
- Creates fix branch
- Makes commits
- Creates pull request
- Pushes to GitHub

**Token needs:**
- ✅ READ access to repository
- ✅ WRITE access to repository
- ✅ Can create branches
- ✅ Can create pull requests

**GitHub scopes:**
- `repo` (full control)

**Example:**
```yaml
- repository: "aviciot/mcp_db_performance_v2"
  permissions: "full"
  github_token: "${MCP_DB_PERF_TOKEN}"  # WRITE token
```

---

## Fallback Behavior

If you DON'T specify `github_token` in settings.yaml, MacGyver uses the default `GITHUB_TOKEN` from `.env`:

```yaml
# No token specified - uses default GITHUB_TOKEN
- repository: "some/repo"
  permissions: "analyze_only"
  # No github_token here
```

**This works but is less secure!** Better to use specific tokens per repo.

---

## Security Best Practices

### 1. Separate Tokens for Read/Write

**Bad (risky):**
```bash
# One token with WRITE access to everything
GITHUB_TOKEN=github_pat_WRITE_TOKEN
```

**Good (secure):**
```bash
# Different tokens for different access levels
GITHUB_PUBLIC_TOKEN=github_pat_READ_ONLY
MCP_DB_PERF_TOKEN=github_pat_WRITE_ACCESS
```

### 2. Limit Token Scope

**Bad:** Token with access to ALL your repos
**Good:** Token with access to ONLY specific repos

When creating token, select "Only select repositories" and choose specific repos.

### 3. Rotate Tokens Regularly

Change tokens every 90 days:
```bash
# Old token
MCP_DB_PERF_TOKEN=github_pat_OLD_TOKEN

# New token (after rotation)
MCP_DB_PERF_TOKEN=github_pat_NEW_TOKEN
```

### 4. Never Commit Tokens

❌ Never put actual tokens in settings.yaml
✅ Always use environment variables: `${TOKEN_NAME}`

---

## Complete Example

### `.env` file:
```bash
# Default fallback token
GITHUB_TOKEN=github_pat_default_fallback

# Write token for your internal repos
INTERNAL_REPO_TOKEN=github_pat_WRITE_XXXXXXXX

# Read token for external repos
EXTERNAL_REPO_TOKEN=github_pat_READ_YYYYYYYY

# Another internal project
ANALYTICS_TOKEN=github_pat_WRITE_ZZZZZZZZ
```

### `settings.yaml` file:
```yaml
macgyver:
  allowed_repositories:
    # Internal repo 1 - full access
    - repository: "mycompany/backend-api"
      permissions: "full"
      github_token: "${INTERNAL_REPO_TOKEN}"
      description: "Backend API - full automation"

    # Internal repo 2 - full access
    - repository: "mycompany/analytics"
      permissions: "full"
      github_token: "${ANALYTICS_TOKEN}"
      description: "Analytics - full automation"

    # External repo 1 - read only
    - repository: "facebook/react"
      permissions: "analyze_only"
      github_token: "${EXTERNAL_REPO_TOKEN}"
      description: "Learn from React"

    # External repo 2 - read only
    - repository: "microsoft/vscode"
      permissions: "analyze_only"
      github_token: "${EXTERNAL_REPO_TOKEN}"
      description: "Learn from VS Code"
```

---

## What Happens Without Token?

### Scenario: No token configured

**You ask:**
```
"Analyze issue #123 from facebook/react"
```

**MacGyver responds:**
```
❌ Error: github_not_configured
Message: No GitHub token configured for this repository.
         Set github_token in settings.yaml or GITHUB_TOKEN environment variable
```

### Scenario: Wrong token (no write access)

**You ask:**
```
"Fix issue #50 from aviciot/mcp_db_performance_v2"
```

**MacGyver tries but fails:**
```
❌ Error: permission_denied
Message: GitHub API returned 403 Forbidden.
         Token does not have write access to this repository.
```

---

## Testing Your Tokens

### Test READ token:
```bash
curl -H "Authorization: Bearer github_pat_YOUR_READ_TOKEN" \
  https://api.github.com/repos/facebook/react/issues/28000
```

Should return issue data (200 OK)

### Test WRITE token:
```bash
curl -H "Authorization: Bearer github_pat_YOUR_WRITE_TOKEN" \
  https://api.github.com/repos/aviciot/mcp_db_performance_v2
```

Should return repo data with "permissions": {"admin": true, "push": true}

---

## Summary

✅ **Each repo can have its own token**
✅ **analyze_only repos → READ token**
✅ **full repos → WRITE token**
✅ **Tokens configured in .env, referenced in settings.yaml**
✅ **More secure than one token for everything**

**Why this matters:**
- Different repos need different permissions
- You might not have write access to external repos
- Limits blast radius if token is compromised
- Follow principle of least privilege

**Now MacGyver can safely work with multiple repos with appropriate access levels!** 🔒
