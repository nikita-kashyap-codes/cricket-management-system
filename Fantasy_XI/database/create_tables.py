"""Database schema creation for Fantasy XI."""

import sqlite3


def create_tables(conn: sqlite3.Connection) -> None:
    """Create the required stats, match, and teams tables if they do not exist."""
    cursor = conn.cursor()

    cursor.execute(
        """
        CREATE TABLE IF NOT EXISTS stats (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            player TEXT NOT NULL UNIQUE,
            matches INTEGER NOT NULL DEFAULT 0,
            runs INTEGER NOT NULL DEFAULT 0,
            "100s" INTEGER NOT NULL DEFAULT 0,
            "50s" INTEGER NOT NULL DEFAULT 0,
            value INTEGER NOT NULL DEFAULT 0,
            ctg TEXT NOT NULL
        );
        """
    )

    cursor.execute(
        """
        CREATE TABLE IF NOT EXISTS "match" (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            match_id INTEGER NOT NULL,
            match_name TEXT NOT NULL,
            player TEXT NOT NULL,
            scored INTEGER NOT NULL DEFAULT 0,
            faced INTEGER NOT NULL DEFAULT 0,
            fours INTEGER NOT NULL DEFAULT 0,
            sixes INTEGER NOT NULL DEFAULT 0,
            bowled INTEGER NOT NULL DEFAULT 0,
            maiden INTEGER NOT NULL DEFAULT 0,
            given INTEGER NOT NULL DEFAULT 0,
            wkts INTEGER NOT NULL DEFAULT 0,
            catches INTEGER NOT NULL DEFAULT 0,
            stumping INTEGER NOT NULL DEFAULT 0,
            ro INTEGER NOT NULL DEFAULT 0,
            UNIQUE (match_id, player),
            FOREIGN KEY (player) REFERENCES stats(player)
                ON UPDATE CASCADE
                ON DELETE CASCADE
        );
        """
    )

    cursor.execute(
        """
        CREATE TABLE IF NOT EXISTS teams (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL UNIQUE,
            players TEXT NOT NULL,
            value INTEGER NOT NULL DEFAULT 0,
            total_score INTEGER DEFAULT NULL,
            selected_match TEXT DEFAULT NULL
        );
        """
    )
