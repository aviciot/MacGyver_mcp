"""
Template MCP Server - Starlette Application
===========================================
MCP server with authentication middleware and auto-discovery
"""

import os
import sys

# Add parent directory to path to allow imports from sibling directories
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import signal
import logging
import importlib
import pkgutil
import warnings

from starlette.applications import Starlette
from starlette.middleware.cors import CORSMiddleware
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.responses import JSONResponse, PlainTextResponse
import uvicorn

from config import get_config
from mcp_app import mcp

# Initialize logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Load configuration
config = get_config()

# Validate configuration (fail fast if misconfigured)
from utils.config_validator import validate_config
validate_config(config)

# ========================================
# AUTO-DISCOVERY CONFIGURATION
# ========================================
AUTO_DISCOVER = os.getenv("AUTO_DISCOVER", "true").lower() in ("1", "true", "yes", "on")

# ========================================
# MODULE LOADING HELPERS
# ========================================
def import_submodules(pkg_name: str):
    """Auto-import all submodules in a package (tools/resources/prompts)."""
    try:
        pkg = __import__(pkg_name)
        for _, modname, ispkg in pkgutil.iter_modules(pkg.__path__):
            if not ispkg and not modname.startswith('_'):
                full_name = f"{pkg_name}.{modname}"
                importlib.import_module(full_name)
                logger.info(f"✅ Loaded: {full_name}")
    except Exception as e:
        logger.error(f"❌ Failed to load {pkg_name}: {e}")

def safe_import(name: str):
    """Static import (fallback when AUTO_DISCOVER disabled)."""
    try:
        module = __import__(name, fromlist=["*"])
        logger.info(f"✅ Imported: {name}")
        return module
    except Exception as e:
        logger.exception(f"❌ Failed to import: {name}: {e}")
        raise

# ========================================
# GRACEFUL SHUTDOWN
# ========================================
def _graceful_shutdown(*_):
    logger.info("🛑 Received shutdown signal, stopping gracefully...")
    sys.exit(0)

for sig in (signal.SIGINT, signal.SIGTERM):
    signal.signal(sig, _graceful_shutdown)

# ========================================
# STARTUP BANNER
# ========================================
logger.info("=" * 80)
logger.info("🚀 Template MCP Server - Starting Up")
logger.info("=" * 80)
logger.info(f"📦 Version: {config.get('server.version', '1.0.0')}")
logger.info(f"🌐 Port: {os.getenv('MCP_PORT', config.get('server.port', 8000))}")

# Authentication status
auth_enabled = config.is_authentication_enabled()
auth_icon = "✅" if auth_enabled else "❌"
logger.info(f"🔐 Authentication: {auth_icon} {'Enabled' if auth_enabled else 'Disabled'}")

# Debug settings
debug_config = config.get('debug', {})
if debug_config:
    logger.info("🐛 Debug Settings:")
    logger.info(f"   trace_code_search: {debug_config.get('trace_code_search', False)}")
    logger.info(f"   trace_performance: {debug_config.get('trace_performance', False)}")
    logger.info(f"   trace_github_api: {debug_config.get('trace_github_api', False)}")
    logger.info(f"   trace_indexing: {debug_config.get('trace_indexing', False)}")

logger.info("-" * 80)

# ========================================
# AUTO-DISCOVER MODULES
# ========================================
if AUTO_DISCOVER:
    logger.info("🔍 Auto-discovery enabled - loading all tools/resources/prompts...")
    for pkg in ("tools", "resources", "prompts"):
        import_submodules(pkg)
else:
    logger.info("📦 Using static imports...")
    for pkg in ("tools", "resources", "prompts"):
        safe_import(pkg)

logger.info("-" * 80)
logger.info("📡 MCP Server: Ready")
logger.info("=" * 80)

# ========================================
# BUILD ASGI APP
# ========================================
os.environ["PYTHONUNBUFFERED"] = "1"
warnings.filterwarnings("ignore", category=DeprecationWarning)

from contextlib import asynccontextmanager

# MacGyver authentication imports
from auth_middleware import get_auth_middleware
from tools.tool_auth import set_current_user

# Knowledge DB initialization
async def init_knowledge_db():
    """Initialize knowledge DB connection (required for admin features and feedback)."""
    from knowledge_db import get_knowledge_db

    logger.info("🔗 Initializing MCP Knowledge DB...")
    db = get_knowledge_db()
    if db.config is None:
        logger.warning("⚠️  MCP knowledge DB: Config loading failed - continuing without knowledge DB")
        return

    success = await db.init()
    if success and db.is_enabled:
        logger.info("✅ MCP knowledge DB connection: SUCCESS")

        # Initialize feedback safety manager with database pool
        try:
            from tools.feedback_safety_db import initialize_safety_manager
            initialize_safety_manager(db.pool)
            logger.info("✅ Feedback safety manager initialized with database storage")
        except Exception as e:
            logger.warning(f"⚠️  Could not initialize feedback safety manager with DB: {e}")

        # Get cache stats for diagnostic info
        try:
            stats = await db.get_cache_stats()
            logger.info(f"   📊 Cache stats: {stats.get('tables_cached', 0)} tables, {stats.get('relationships_cached', 0)} relationships")

            # Warm cache for better performance
            if stats.get('tables_cached', 0) > 0:
                logger.info("🔥 Warming cache with frequently accessed tables...")
                warm_stats = await db.warm_cache_on_startup(top_n=50)
                logger.info(f"   🔥 Cache warmed: {warm_stats.get('warmed', 0)} tables, {warm_stats.get('relationships_warmed', 0)} relationships")
                if warm_stats.get('top_domains'):
                    logger.info(f"   🏷️  Top domains: {', '.join(warm_stats['top_domains'][:5])}")
        except Exception as stats_error:
            logger.warning(f"   ⚠️  Could not get cache stats: {stats_error}")
    else:
        logger.warning("⚠️  MCP knowledge DB connection: FAILED - continuing without knowledge DB")
        status = db.get_connection_status()
        logger.debug(f"   Connection status: {status}")

@asynccontextmanager
async def lifespan(app):
    """Application lifespan manager - runs on startup and shutdown."""
    # Startup: Initialize Keyword Dictionary Cache
    try:
        from utils.smart_keyword_extractor import get_keyword_extractor
        logger.info("🔄 Initializing smart keyword dictionary...")
        extractor = await get_keyword_extractor()
        logger.info(f"✅ Keyword dictionary cached: {len(extractor.tech_terms)} terms loaded")

        # Get stats
        stats = await extractor.get_stats()
        if stats:
            learned = stats.get('learned_from_llm', 0)
            logger.info(f"   📚 Total keywords: {stats.get('total_keywords', 0)}")
            logger.info(f"   🎓 Learned from LLM: {learned} ({stats.get('percentage_learned', 0)}%)")
    except Exception as e:
        logger.warning(f"⚠️  Keyword dictionary initialization failed: {e}")
        logger.warning("   Continuing without keyword cache (will use LLM fallback)")

    yield

    # Shutdown: Close keyword extractor DB pool
    try:
        from utils.smart_keyword_extractor import get_keyword_extractor
        extractor = await get_keyword_extractor()
        await extractor.close()
        logger.info("✅ Keyword extractor cleanup complete")
    except Exception as e:
        logger.debug(f"Keyword extractor cleanup error: {e}")

# Get FastMCP HTTP app
mcp_http_app = mcp.http_app()

# Wrap the MCP lifespan with our own lifespan
@asynccontextmanager
async def combined_lifespan(app):
    """Combined lifespan for both MCP and Knowledge DB."""
    # Start our lifespan
    async with lifespan(app):
        # Start MCP lifespan
        async with mcp_http_app.lifespan(app):
            yield

app = Starlette(lifespan=combined_lifespan)


# ========================================
# MACGYVER AUTHENTICATION MIDDLEWARE
# ========================================
class MacGyverAuthMiddleware(BaseHTTPMiddleware):
    """
    MacGyver authentication middleware.
    Validates API token and sets user context with role.
    """

    def __init__(self, app):
        super().__init__(app)
        self.auth = get_auth_middleware()

    async def dispatch(self, request, call_next):
        # Skip auth for health check and info endpoints
        if request.url.path in ["/healthz", "/health", "/health/deep", "/version", "/_info"]:
            return await call_next(request)

        # Check if authentication is enabled
        if not config.get('security.authentication.enabled', False):
            logger.debug("Authentication disabled - allowing request")
            return await call_next(request)

        # Extract token from Authorization header
        auth_header = request.headers.get("Authorization")
        if not auth_header:
            logger.warning("❌ Missing Authorization header")
            return JSONResponse(
                {"error": "missing_auth", "message": "Authorization header required"},
                status_code=401
            )

        # Support both "Bearer TOKEN" and "TOKEN" formats
        token = auth_header
        if auth_header.startswith("Bearer "):
            token = auth_header[7:]

        # Authenticate token
        user_info = self.auth.authenticate(token)
        if not user_info:
            logger.warning(f"❌ Invalid token: {token[:10]}...")
            return JSONResponse(
                {"error": "invalid_token", "message": "Invalid API token"},
                status_code=403
            )

        # Set user context for this request
        set_current_user(user_info)

        # Log authenticated request
        logger.info(
            f"✅ {user_info['name']} (role: {user_info['role']}) → {request.url.path}"
        )

        # Process request
        response = await call_next(request)
        return response


# Add MacGyver auth middleware if enabled
if config.get('security.authentication.enabled', False):
    app.add_middleware(MacGyverAuthMiddleware)
    logger.info("✅ MacGyver authentication middleware enabled")
else:
    logger.warning("⚠️  MacGyver authentication middleware DISABLED")

# Add request logging middleware
from utils.request_logging import RequestLoggingMiddleware
app.add_middleware(RequestLoggingMiddleware)
logger.info("Request logging middleware enabled")

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ========================================
# SIMPLE ENDPOINTS
# ========================================

async def health_check(request):
    """Health check endpoint"""
    return PlainTextResponse("OK")


async def version_info(request):
    """Version information endpoint"""
    return JSONResponse({
        "name": config.get('mcp.name', 'template-mcp'),
        "version": config.get('server.version', '1.0.0'),
        "status": "running"
    })


async def deep_health_check(request):
    """
    Deep health check - checks dependencies
    
    Returns 200 if all dependencies are healthy, 503 otherwise
    """
    health = {
        "status": "healthy",
        "checks": {
            "server": "ok"
        }
    }
    
    # Add database health check if you have DB
    # try:
    #     from db.connector import db
    #     if await db.health_check():
    #         health["checks"]["database"] = "ok"
    #     else:
    #         health["checks"]["database"] = "unhealthy"
    #         health["status"] = "unhealthy"
    # except Exception as e:
    #     health["checks"]["database"] = f"error: {str(e)}"
    #     health["status"] = "unhealthy"
    
    status_code = 200 if health["status"] == "healthy" else 503
    return JSONResponse(health, status_code=status_code)


# ========================================
# ROUTES
# ========================================
app.add_route("/healthz", health_check, methods=["GET"])
app.add_route("/health", health_check, methods=["GET"])
app.add_route("/health/deep", deep_health_check, methods=["GET"])
app.add_route("/version", version_info, methods=["GET"])

# ========================================
# MOUNT FASTMCP HTTP APP
# ========================================
# Mount FastMCP at root
app.mount("/", mcp_http_app)

logger.info("✅ FastMCP mounted at /")

# ========================================
# MAIN
# ========================================
if __name__ == "__main__":
    port = int(os.getenv('MCP_PORT', config.get('server.port', 8000)))
    host = config.get('server.host', '0.0.0.0')
    
    uvicorn.run(
        app,
        host=host,
        port=port,
        log_level="info"
    )
