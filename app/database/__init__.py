"""
Database package for the Cafeteria Management and Sales System.

This package provides the central MariaDB connection utilities
used by repository classes.

Repositories should obtain database connections through this
package rather than creating independent MariaDB connections.
"""

from app.database.connection import (
    DatabaseConnectionError,
    close_connection,
    get_connection,
)


__all__ = [
    "DatabaseConnectionError",
    "get_connection",
    "close_connection",
]