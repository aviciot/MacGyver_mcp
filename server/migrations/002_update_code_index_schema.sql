-- Update Code Index Schema for Phase 4
-- ======================================
-- Changes the code_index table to store complete 5-layer index in single row

SET search_path TO macgyver;

-- Drop old code_index table (if it has old structure)
DROP TABLE IF EXISTS code_index CASCADE;

-- Create new code_index table with correct structure
CREATE TABLE code_index (
    id SERIAL PRIMARY KEY,
    repository_id INTEGER REFERENCES repositories(id) ON DELETE CASCADE UNIQUE,
    index_data JSONB NOT NULL,           -- Complete 5-layer structure
    commit_hash VARCHAR(255) NOT NULL,   -- Git commit SHA
    file_count INTEGER DEFAULT 0,
    line_count INTEGER DEFAULT 0,
    last_indexed_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_code_index_repository ON code_index(repository_id);
CREATE INDEX idx_code_index_commit ON code_index(commit_hash);
CREATE INDEX idx_code_index_last_indexed ON code_index(last_indexed_at);

-- Trigger for auto-update
CREATE TRIGGER update_code_index_updated_at
    BEFORE UPDATE ON code_index
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

-- Grant privileges
GRANT ALL PRIVILEGES ON code_index TO macgyver;
GRANT ALL PRIVILEGES ON SEQUENCE code_index_id_seq TO macgyver;

-- Success message
SELECT 'Code index schema updated for Phase 4!' as message;
