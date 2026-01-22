#!/usr/bin/env python3
"""
Standalone Script: Create Keyword Dictionary Table
===================================================
Creates the keyword_dictionary table in macgyver schema.
Can be run independently without starting the full MCP server.

Usage:
    python create_keyword_dictionary.py
"""

import asyncio
import asyncpg
import os
import sys
from pathlib import Path

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent))

from config import get_config

async def create_keyword_dictionary():
    """Create keyword_dictionary table with seed data"""

    print("=" * 70)
    print("MacGyver MCP - Keyword Dictionary Setup")
    print("=" * 70)
    print()

    # Load config
    config = get_config()
    pg_config = config.get_postgresql_config()

    # Connection details
    host = pg_config.get('host', 'localhost')
    port = pg_config.get('port', 5432)
    database = pg_config.get('database', 'omni')
    user = pg_config.get('user', 'macgyver')
    password = pg_config.get('password', 'macgyver')

    print(f"📡 Connecting to PostgreSQL...")
    print(f"   Host: {host}:{port}")
    print(f"   Database: {database}")
    print(f"   User: {user}")
    print()

    try:
        # Connect to database
        conn = await asyncpg.connect(
            host=host,
            port=port,
            database=database,
            user=user,
            password=password
        )

        print("✅ Connected successfully!")
        print()

        # Check if table already exists
        exists = await conn.fetchval("""
            SELECT EXISTS (
                SELECT FROM information_schema.tables
                WHERE table_schema = 'macgyver'
                AND table_name = 'keyword_dictionary'
            )
        """)

        if exists:
            print("⚠️  Table 'macgyver.keyword_dictionary' already exists!")
            response = input("Do you want to DROP and recreate it? (yes/no): ")
            if response.lower() not in ['yes', 'y']:
                print("❌ Aborted. Table not modified.")
                await conn.close()
                return

            print("🗑️  Dropping existing table...")
            await conn.execute("DROP TABLE IF EXISTS macgyver.keyword_dictionary CASCADE")
            print("✅ Table dropped!")
            print()

        # Read SQL migration file
        sql_file = Path(__file__).parent.parent.parent / "pg_mcp" / "postgres-init" / "011_keyword_dictionary.sql"

        if not sql_file.exists():
            print(f"❌ SQL file not found: {sql_file}")
            await conn.close()
            return

        print(f"📄 Reading SQL from: {sql_file.name}")
        sql_content = sql_file.read_text()

        # Execute SQL (split by semicolon and execute each statement)
        print("🔧 Executing SQL statements...")
        print()

        # Filter out comments and empty lines
        statements = []
        for line in sql_content.split('\n'):
            line = line.strip()
            if line and not line.startswith('--') and not line.startswith('\\echo'):
                statements.append(line)

        sql_to_execute = ' '.join(statements)

        # Split by semicolon for individual execution
        for statement in sql_to_execute.split(';'):
            statement = statement.strip()
            if statement:
                try:
                    await conn.execute(statement)
                except Exception as e:
                    # Some statements might fail (like CREATE IF NOT EXISTS), that's ok
                    if "already exists" not in str(e):
                        print(f"   ⚠️  Warning: {e}")

        print("✅ SQL executed successfully!")
        print()

        # Get statistics
        stats = await conn.fetchrow("""
            SELECT
                COUNT(*) as total_keywords,
                COUNT(*) FILTER (WHERE learned_from_llm = true) as learned_keywords,
                COUNT(*) FILTER (WHERE category = 'database') as databases,
                COUNT(*) FILTER (WHERE category = 'language') as languages,
                COUNT(*) FILTER (WHERE category = 'framework') as frameworks,
                COUNT(*) FILTER (WHERE category = 'tool') as tools,
                COUNT(*) FILTER (WHERE category = 'concept') as concepts
            FROM macgyver.keyword_dictionary
        """)

        print("📊 Dictionary Statistics:")
        print(f"   Total Keywords: {stats['total_keywords']}")
        print(f"   - Databases: {stats['databases']}")
        print(f"   - Languages: {stats['languages']}")
        print(f"   - Frameworks: {stats['frameworks']}")
        print(f"   - Tools: {stats['tools']}")
        print(f"   - Concepts: {stats['concepts']}")
        print(f"   - Learned from LLM: {stats['learned_keywords']}")
        print()

        # Show sample keywords
        sample = await conn.fetch("""
            SELECT keyword, category
            FROM macgyver.keyword_dictionary
            ORDER BY category, keyword
            LIMIT 10
        """)

        print("📝 Sample Keywords:")
        for row in sample:
            print(f"   - {row['keyword']} ({row['category']})")
        print(f"   ... and {stats['total_keywords'] - len(sample)} more")
        print()

        await conn.close()

        print("=" * 70)
        print("✅ Keyword Dictionary Setup Complete!")
        print("=" * 70)
        print()
        print("Next Steps:")
        print("1. Restart MacGyver MCP server to load keywords into cache")
        print("2. Keywords will be used for smart code search")
        print("3. System will learn new keywords from LLM fallback queries")
        print()

    except asyncpg.PostgresError as e:
        print(f"❌ Database error: {e}")
        sys.exit(1)
    except Exception as e:
        print(f"❌ Unexpected error: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    asyncio.run(create_keyword_dictionary())
