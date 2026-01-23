"""
MacGyver MCP - Database Setup Script
====================================
Initializes PostgreSQL with dedicated macgyver user and schema.
"""

import asyncio
import asyncpg
import os
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()


async def setup_database():
    """Run migration scripts to create MacGyver user and schema."""

    # Database connection details (use postgres superuser for setup)
    host = os.getenv("POSTGRES_HOST", "localhost")
    port = int(os.getenv("POSTGRES_PORT", "5435"))
    database = os.getenv("POSTGRES_DB", "omni")

    # Use postgres superuser for initial setup
    user = os.getenv("SETUP_USER", "omni")
    password = os.getenv("SETUP_PASSWORD", os.getenv("POSTGRES_PASSWORD", "omni123"))

    print(f"🔗 Connecting to PostgreSQL: {host}:{port}/{database}")
    print(f"   User: {user} (for setup)")

    try:
        # Connect to PostgreSQL as superuser
        conn = await asyncpg.connect(
            host=host,
            port=port,
            database=database,
            user=user,
            password=password
        )

        print("✅ Connected to PostgreSQL")

        migrations_dir = Path(__file__).parent.parent / "server" / "migrations"

        # Step 1: Create macgyver user
        user_script = migrations_dir / "000_create_user.sql"

        if user_script.exists():
            print(f"\n📄 Running: {user_script.name}")
            with open(user_script, "r") as f:
                sql = f.read()
            await conn.execute(sql)
            print("✅ MacGyver user created/verified")

        # Step 2: Create macgyver schema
        schema_script = migrations_dir / "001_macgyver_schema.sql"

        print(f"\n📄 Running: {schema_script.name}")
        with open(schema_script, "r") as f:
            sql = f.read()

        await conn.execute(sql)
        print("✅ MacGyver schema created successfully!")

        # Verify tables
        tables = await conn.fetch("""
            SELECT table_name
            FROM information_schema.tables
            WHERE table_schema = 'macgyver'
            ORDER BY table_name
        """)

        print(f"\n📊 Created {len(tables)} tables in macgyver schema:")
        for table in tables:
            print(f"   - {table['table_name']}")

        # Verify user has access
        print(f"\n🔐 Verifying macgyver user permissions...")
        grants = await conn.fetch("""
            SELECT privilege_type
            FROM information_schema.schema_privileges
            WHERE grantee = 'macgyver' AND schema_name = 'macgyver'
        """)

        print(f"   ✅ macgyver user has {len(grants)} privileges on macgyver schema")

        await conn.close()

        print("\n" + "="*60)
        print("✅ DATABASE SETUP COMPLETE!")
        print("="*60)
        print(f"\nConnection details:")
        print(f"  Host: {host}:{port}")
        print(f"  Database: {database}")
        print(f"  Schema: macgyver")
        print(f"  User: macgyver")
        print(f"  Password: macgyver")
        print("\nUpdate your .env file if needed:")
        print("  POSTGRES_USER=macgyver")
        print("  POSTGRES_PASSWORD=macgyver")
        print("  POSTGRES_SCHEMA=macgyver")

    except Exception as e:
        print(f"\n❌ Error: {e}")
        print("\nTroubleshooting:")
        print("  1. Make sure PostgreSQL is running")
        print("  2. Check POSTGRES_HOST, POSTGRES_PORT in .env")
        print("  3. Verify postgres superuser credentials")
        print("  4. Run as: SETUP_USER=postgres SETUP_PASSWORD=your_password python scripts/setup_database.py")
        raise


if __name__ == "__main__":
    asyncio.run(setup_database())
