"""FIREGUARD AI - Persistence Module

Provides centralized SQLite database management for all Phase 6 persistent storage.
"""

from ml.persistence.database import DatabaseManager, get_database

__all__ = ["DatabaseManager", "get_database"]
