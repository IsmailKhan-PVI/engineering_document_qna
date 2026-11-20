"""Security and authentication utilities for production deployment."""

import os
from fastapi import HTTPException, Header, status
from typing import Optional


class AdminKeyAuth:
    """Simple API key authentication for admin endpoints."""

    def __init__(self):
        # Admin key from environment, defaults to a warning key if not set
        self.admin_key = os.getenv("ADMIN_API_KEY", None)
        self.admin_enabled = os.getenv("ADMIN_ENDPOINTS_ENABLED", "false").lower() in ("1", "true", "yes")

    def verify_admin_key(self, x_admin_key: Optional[str] = Header(None)) -> bool:
        """Verify admin API key from request header.

        Args:
            x_admin_key: Admin API key from X-Admin-Key header

        Returns:
            True if key is valid

        Raises:
            HTTPException: If key is missing or invalid
        """
        if not self.admin_enabled:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Admin endpoints are disabled. Set ADMIN_ENDPOINTS_ENABLED=true to enable.",
            )

        if not self.admin_key:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="Admin API key not configured. Set ADMIN_API_KEY environment variable.",
            )

        if not x_admin_key:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Missing X-Admin-Key header",
                headers={"WWW-Authenticate": "ApiKey"},
            )

        if x_admin_key != self.admin_key:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Invalid admin API key",
            )

        return True

    def verify_admin_key_or_raise(self, x_admin_key: Optional[str] = Header(None)) -> str:
        """Verify and return the admin key.

        Args:
            x_admin_key: Admin API key from X-Admin-Key header

        Returns:
            The admin key if valid

        Raises:
            HTTPException: If key is missing or invalid
        """
        self.verify_admin_key(x_admin_key)
        return x_admin_key


# Global auth instance
auth = AdminKeyAuth()
