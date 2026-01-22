"""
MacGyver MCP - Authentication Middleware
========================================
Simple API key-based authentication with role-based access control.
"""

from typing import Optional, Dict, Any
from config import get_config
import logging

logger = logging.getLogger(__name__)


class AuthMiddleware:
    """Simple API key authentication with roles."""

    def __init__(self):
        self.config = get_config()
        self._load_api_keys()

    def _load_api_keys(self):
        """Load API keys from config."""
        self.api_keys = {}
        keys_config = self.config.get('security.api_keys', [])

        for key_config in keys_config:
            token = key_config.get('token')
            role = key_config.get('role')
            name = key_config.get('name', 'Unknown')

            if token and role:
                self.api_keys[token] = {
                    'role': role,
                    'name': name
                }

        logger.info(f"✅ Loaded {len(self.api_keys)} API keys")

    def authenticate(self, token: str) -> Optional[Dict[str, Any]]:
        """
        Authenticate API token.

        Args:
            token: API token from Authorization header

        Returns:
            User info dict with role, or None if invalid
        """
        if not token:
            return None

        user_info = self.api_keys.get(token)

        if user_info:
            logger.debug(f"✅ Authenticated: {user_info['name']} (role: {user_info['role']})")
            return user_info

        logger.warning(f"❌ Invalid token: {token[:10]}...")
        return None


# Singleton instance
_auth_middleware = None


def get_auth_middleware() -> AuthMiddleware:
    """Get singleton auth middleware instance."""
    global _auth_middleware
    if _auth_middleware is None:
        _auth_middleware = AuthMiddleware()
    return _auth_middleware
