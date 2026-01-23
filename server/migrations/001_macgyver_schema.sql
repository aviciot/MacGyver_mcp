-- MacGyver MCP Schema
-- ==================
-- Dedicated schema for MacGyver tracking: bug analyses, fixes, features, and rate limits

-- Create dedicated schema for MacGyver
CREATE SCHEMA IF NOT EXISTS macgyver;

-- Set search path
SET search_path TO macgyver;

-- ===========================================
-- REPOSITORIES TABLE
-- ===========================================
CREATE TABLE IF NOT EXISTS repositories (
    id SERIAL PRIMARY KEY,
    owner VARCHAR(255) NOT NULL,
    name VARCHAR(255) NOT NULL,
    full_name VARCHAR(511) NOT NULL UNIQUE,
    github_url TEXT,
    default_branch VARCHAR(100) DEFAULT 'main',
    last_indexed_at TIMESTAMP,
    index_version VARCHAR(50),
    enabled BOOLEAN DEFAULT true,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_repositories_full_name ON repositories(full_name);
CREATE INDEX idx_repositories_enabled ON repositories(enabled);

-- ===========================================
-- CODE INDEX TABLE (5-layer knowledge base)
-- ===========================================
CREATE TABLE IF NOT EXISTS code_index (
    id SERIAL PRIMARY KEY,
    repository_id INTEGER REFERENCES repositories(id) ON DELETE CASCADE,
    layer VARCHAR(50) NOT NULL,  -- quick_nav, components, dependencies, patterns, history
    content JSONB NOT NULL,
    version VARCHAR(50),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    UNIQUE(repository_id, layer)
);

CREATE INDEX idx_code_index_repo ON code_index(repository_id);
CREATE INDEX idx_code_index_layer ON code_index(layer);

-- ===========================================
-- BUG ANALYSES TABLE
-- ===========================================
CREATE TABLE IF NOT EXISTS bug_analyses (
    id SERIAL PRIMARY KEY,
    repository_id INTEGER REFERENCES repositories(id) ON DELETE CASCADE,
    issue_number INTEGER NOT NULL,
    issue_url TEXT,
    decision VARCHAR(50) NOT NULL,  -- fixable, trash, too_complex, needs_info
    confidence DECIMAL(3,2),
    quality_score DECIMAL(3,1),
    complexity_score DECIMAL(3,1),
    complexity_reason TEXT,
    summary TEXT,
    requires_setup BOOLEAN DEFAULT false,
    analyzed_by VARCHAR(255),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    UNIQUE(repository_id, issue_number)
);

CREATE INDEX idx_bug_analyses_repo ON bug_analyses(repository_id);
CREATE INDEX idx_bug_analyses_decision ON bug_analyses(decision);
CREATE INDEX idx_bug_analyses_issue ON bug_analyses(repository_id, issue_number);

-- ===========================================
-- FIX ATTEMPTS TABLE (Audit trail)
-- ===========================================
CREATE TABLE IF NOT EXISTS fix_attempts (
    id SERIAL PRIMARY KEY,
    bug_analysis_id INTEGER REFERENCES bug_analyses(id) ON DELETE CASCADE,
    repository_id INTEGER REFERENCES repositories(id) ON DELETE CASCADE,
    issue_number INTEGER NOT NULL,
    status VARCHAR(50) NOT NULL,  -- pending, running, success, failed
    branch_name VARCHAR(255),
    pr_url TEXT,
    pr_number INTEGER,
    tests_passed BOOLEAN,
    time_taken_seconds INTEGER,
    error_message TEXT,
    approved_by VARCHAR(255),
    started_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    completed_at TIMESTAMP,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_fix_attempts_repo ON fix_attempts(repository_id);
CREATE INDEX idx_fix_attempts_status ON fix_attempts(status);
CREATE INDEX idx_fix_attempts_issue ON fix_attempts(repository_id, issue_number);

-- ===========================================
-- FEATURE ANALYSES TABLE
-- ===========================================
CREATE TABLE IF NOT EXISTS feature_analyses (
    id SERIAL PRIMARY KEY,
    repository_id INTEGER REFERENCES repositories(id) ON DELETE CASCADE,
    issue_number INTEGER NOT NULL,
    issue_url TEXT,
    feasibility VARCHAR(50) NOT NULL,  -- feasible, not_feasible, needs_clarification
    feasibility_score DECIMAL(3,2),
    effort_estimate VARCHAR(50),  -- small, medium, large, xl
    estimated_days INTEGER,
    high_level_design TEXT,
    affected_components JSONB,
    new_files_needed JSONB,
    modified_files JSONB,
    risks JSONB,
    recommendation VARCHAR(50),  -- proceed, decline, needs_discussion
    analyzed_by VARCHAR(255),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    UNIQUE(repository_id, issue_number)
);

CREATE INDEX idx_feature_analyses_repo ON feature_analyses(repository_id);
CREATE INDEX idx_feature_analyses_feasibility ON feature_analyses(feasibility);

-- ===========================================
-- RATE LIMITS TABLE (Abuse prevention)
-- ===========================================
CREATE TABLE IF NOT EXISTS rate_limits (
    id SERIAL PRIMARY KEY,
    user_identifier VARCHAR(255) NOT NULL,
    action_type VARCHAR(50) NOT NULL,  -- analyze_bug, fix_bug, analyze_feature
    count INTEGER DEFAULT 1,
    window_start TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    last_action_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    UNIQUE(user_identifier, action_type, window_start)
);

CREATE INDEX idx_rate_limits_user ON rate_limits(user_identifier);
CREATE INDEX idx_rate_limits_action ON rate_limits(action_type);
CREATE INDEX idx_rate_limits_window ON rate_limits(window_start);

-- ===========================================
-- FUNCTIONS: Auto-update timestamps
-- ===========================================
CREATE OR REPLACE FUNCTION update_updated_at_column()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = CURRENT_TIMESTAMP;
    RETURN NEW;
END;
$$ language 'plpgsql';

-- Apply to tables
CREATE TRIGGER update_repositories_updated_at
    BEFORE UPDATE ON repositories
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

CREATE TRIGGER update_code_index_updated_at
    BEFORE UPDATE ON code_index
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

-- ===========================================
-- VIEWS: Quick stats
-- ===========================================
CREATE OR REPLACE VIEW bug_stats AS
SELECT
    r.full_name,
    COUNT(*) as total_analyses,
    SUM(CASE WHEN ba.decision = 'fixable' THEN 1 ELSE 0 END) as fixable,
    SUM(CASE WHEN ba.decision = 'trash' THEN 1 ELSE 0 END) as trash,
    SUM(CASE WHEN ba.decision = 'too_complex' THEN 1 ELSE 0 END) as too_complex,
    AVG(ba.confidence) as avg_confidence,
    AVG(ba.quality_score) as avg_quality,
    AVG(ba.complexity_score) as avg_complexity
FROM repositories r
LEFT JOIN bug_analyses ba ON r.id = ba.repository_id
GROUP BY r.full_name;

CREATE OR REPLACE VIEW fix_stats AS
SELECT
    r.full_name,
    COUNT(*) as total_fixes,
    SUM(CASE WHEN fa.status = 'success' THEN 1 ELSE 0 END) as successful,
    SUM(CASE WHEN fa.status = 'failed' THEN 1 ELSE 0 END) as failed,
    SUM(CASE WHEN fa.tests_passed THEN 1 ELSE 0 END) as tests_passed,
    AVG(fa.time_taken_seconds) as avg_time_seconds
FROM repositories r
LEFT JOIN fix_attempts fa ON r.id = fa.repository_id
WHERE fa.status IN ('success', 'failed')
GROUP BY r.full_name;

-- ===========================================
-- GRANT PRIVILEGES TO MACGYVER USER
-- ===========================================
GRANT USAGE ON SCHEMA macgyver TO macgyver;
GRANT ALL PRIVILEGES ON ALL TABLES IN SCHEMA macgyver TO macgyver;
GRANT ALL PRIVILEGES ON ALL SEQUENCES IN SCHEMA macgyver TO macgyver;

-- Grant for future tables
ALTER DEFAULT PRIVILEGES IN SCHEMA macgyver
    GRANT ALL PRIVILEGES ON TABLES TO macgyver;

ALTER DEFAULT PRIVILEGES IN SCHEMA macgyver
    GRANT ALL PRIVILEGES ON SEQUENCES TO macgyver;

-- Success message
SELECT 'MacGyver dedicated schema created successfully!' as message;
