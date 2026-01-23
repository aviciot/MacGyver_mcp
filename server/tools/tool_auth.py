"""
MacGyver MCP - Tool Authorization Decorator
===========================================
Simple decorator to restrict tool access by role.
"""

from functools import wraps
from typing import List
import logging

logger = logging.getLogger(__name__)

# Context variable to store current user info
_current_user = None


def set_current_user(user_info: dict):
    """Set current authenticated user."""
    global _current_user
    _current_user = user_info


def get_current_user() -> dict:
    """Get current authenticated user."""
    return _current_user or {'role': 'viewer', 'name': 'Anonymous'}


def require_roles(roles: List[str]):
    """
    Decorator to restrict tool access by role.

    Usage:
        @require_roles(['developer', 'admin'])
        @mcp.tool(name="analyze_bug", description="...")
        def analyze_bug(...):
            ...

    Args:
        roles: List of roles that can access this tool
    """
    def decorator(func):
        @wraps(func)
        def wrapper(*args, **kwargs):
            user = get_current_user()
            user_role = user.get('role', 'viewer')

            # Get function name safely
            func_name = getattr(func, '__name__', getattr(func, 'name', 'unknown'))

            # Admin always has access
            if user_role == 'admin':
                logger.info(f"🔓 Admin access: {user.get('name')} → {func_name}")
                result = func(*args, **kwargs)
                logger.info(f"📤 Tool {func_name} returned: {type(result)}")
                return result

            # Check if user's role is in allowed roles
            if user_role not in roles:
                logger.warning(
                    f"🚫 Access denied: {user.get('name')} (role: {user_role}) "
                    f"tried to access {func_name} (requires: {roles})"
                )
                return {
                    'error': 'insufficient_permissions',
                    'message': f'This tool requires one of these roles: {", ".join(roles)}',
                    'your_role': user_role,
                    'required_roles': roles
                }

            # Access granted
            logger.info(f"✅ Access granted: {user.get('name')} (role: {user_role}) → {func_name}")
            result = func(*args, **kwargs)
            logger.info(f"📤 Tool {func_name} returned: {type(result)}")
            return result

        return wrapper
    return decorator
