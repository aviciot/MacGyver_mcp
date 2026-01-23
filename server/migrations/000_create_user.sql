-- MacGyver MCP - Create Dedicated User
-- =====================================
-- Creates dedicated PostgreSQL user for MacGyver MCP

-- Create dedicated user
DO $$
BEGIN
    IF NOT EXISTS (SELECT FROM pg_user WHERE usename = 'macgyver') THEN
        CREATE USER macgyver WITH PASSWORD 'macgyver';
        RAISE NOTICE 'Created user: macgyver';
    ELSE
        RAISE NOTICE 'User macgyver already exists';
    END IF;
END
$$;

-- Grant necessary privileges
GRANT CONNECT ON DATABASE mcp_db_performance TO macgyver;
GRANT USAGE ON SCHEMA macgyver TO macgyver;
GRANT ALL PRIVILEGES ON SCHEMA macgyver TO macgyver;

-- Success message
SELECT 'MacGyver dedicated user created successfully!' as message;
