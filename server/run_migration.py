"""
Run Database Migration - Update Code Index Schema
=================================================
Runs the 002_update_code_index_schema.sql migration
"""

import asyncio
import asyncpg
import os
from pathlib import Path

# Database connection from environment
# Use omni superuser for migrations (has DROP TABLE permission)
POSTGRES_HOST = os.getenv('POSTGRES_HOST', 'host.docker.internal')
POSTGRES_PORT = int(os.getenv('POSTGRES_PORT', '5435'))
POSTGRES_DB = os.getenv('POSTGRES_DB', 'omni')
POSTGRES_USER = os.getenv('MIGRATION_USER', 'omni')  # Use omni for migrations
POSTGRES_PASSWORD = os.getenv('MIGRATION_PASSWORD', 'omni')  # Use omni password


async def run_migration():
    """Run the migration script"""

    # Read migration file (in Docker: /app/migrations/)
    migration_file = Path(__file__).parent / "migrations" / "002_update_code_index_schema.sql"

    with open(migration_file, 'r') as f:
        migration_sql = f.read()

    print(f"Connecting to PostgreSQL at {POSTGRES_HOST}:{POSTGRES_PORT}...")

    # Connect to database
    conn = await asyncpg.connect(
        host=POSTGRES_HOST,
        port=POSTGRES_PORT,
        database=POSTGRES_DB,
        user=POSTGRES_USER,
        password=POSTGRES_PASSWORD
    )

    try:
        print("Running migration: 002_update_code_index_schema.sql")

        # Execute migration
        await conn.execute(migration_sql)

        print("✅ Migration completed successfully!")

        # Verify table structure
        result = await conn.fetch("""
            SELECT column_name, data_type
            FROM information_schema.columns
            WHERE table_schema = 'macgyver'
            AND table_name = 'code_index'
            ORDER BY ordinal_position
        """)

        print("\nNew code_index table structure:")
        for row in result:
            print(f"  - {row['column_name']}: {row['data_type']}")

    finally:
        await conn.close()


if __name__ == "__main__":
    asyncio.run(run_migration())
