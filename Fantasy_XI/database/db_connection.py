"""SQLite database connection and initialization helpers."""

from pathlib import Path
import sqlite3
from typing import Optional, Union

from .create_tables import create_tables
from .seed_data import seed_initial_data

DEFAULT_DB_PATH = Path(__file__).resolve().parent.parent / "fantasy_xi.db"


def get_db_path(db_path: Optional[Union[str, Path]] = None) -> Path:
    """Return the resolved SQLite database path."""
    if db_path is None:
        return DEFAULT_DB_PATH
    return Path(db_path)


def get_connection(db_path: Optional[Union[str, Path]] = None) -> sqlite3.Connection:
    """Create and configure a SQLite3 connection."""
    resolved_path = get_db_path(db_path)
    resolved_path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(resolved_path))
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn


def initialize_database(db_path: Optional[Union[str, Path]] = None) -> Path:
    """Ensure database tables exist and initial seed data is populated once."""
    resolved_path = get_db_path(db_path)
    conn = get_connection(resolved_path)
    try:
        create_tables(conn)
        seed_initial_data(conn)
        conn.commit()
    finally:
        conn.close()
    return resolved_path
