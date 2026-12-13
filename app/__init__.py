"""
Cafeteria Management and Sales System.

This package contains the desktop application implementation,
including configuration, database access, models, repositories,
services, utilities, and the PySide6 user interface.

Application entry point:
    app.main
"""

from app.config.settings import (
    APP_NAME,
    APP_VERSION,
)


__all__ = [
    "APP_NAME",
    "APP_VERSION",
]