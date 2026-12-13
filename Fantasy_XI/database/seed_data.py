"""Initial player and match seed data for Fantasy XI."""

import sqlite3
from typing import List, Tuple

# Columns in exact order:
# player, scored, faced, fours, sixes, bowled, maiden, given, wkts,
# catches, stumping, ro, value, matches, runs, 100s, 50s, ctg
SEED_PLAYERS: List[Tuple] = [
    ("Kohli", 102, 98, 8, 2, 0, 0, 0, 0, 0, 0, 1, 120, 189, 8257, 28, 43, "BAT"),
    ("Yuvraj", 12, 20, 1, 0, 48, 0, 36, 1, 0, 0, 0, 100, 86, 3589, 10, 21, "BAT"),
    ("Rahane", 49, 75, 3, 0, 0, 0, 0, 0, 1, 0, 0, 100, 158, 5435, 11, 31, "BAT"),
    ("Dhawan", 32, 35, 4, 0, 0, 0, 0, 0, 0, 0, 0, 85, 25, 565, 2, 1, "AR"),
    ("Dhoni", 56, 45, 3, 1, 0, 0, 0, 0, 3, 2, 0, 75, 78, 2573, 3, 19, "BAT"),
    ("Axar", 8, 4, 2, 0, 48, 2, 35, 1, 0, 0, 0, 100, 67, 208, 0, 0, "BWL"),
    ("Pandya", 42, 36, 3, 3, 30, 0, 25, 0, 1, 0, 0, 75, 70, 77, 0, 0, "BWL"),
    ("Jadeja", 18, 10, 1, 1, 60, 3, 50, 2, 1, 0, 1, 85, 16, 1, 0, 0, "BWL"),
    ("Kedar", 65, 60, 7, 0, 24, 0, 24, 0, 0, 0, 0, 90, 111, 675, 0, 1, "BWL"),
    ("Ashwin", 23, 42, 3, 0, 60, 2, 45, 6, 0, 0, 0, 100, 136, 1914, 0, 10, "AR"),
    ("Umesh", 0, 0, 0, 0, 54, 0, 50, 4, 1, 0, 0, 110, 296, 9496, 10, 64, "WK"),
    ("Bumrah", 0, 0, 0, 0, 60, 2, 49, 1, 0, 0, 0, 60, 73, 1365, 0, 8, "WK"),
    ("Bhuvneshwar", 15, 12, 2, 0, 60, 1, 46, 2, 0, 0, 0, 75, 17, 289, 0, 2, "AR"),
    ("Rohit", 46, 65, 5, 1, 0, 0, 0, 0, 1, 0, 0, 85, 304, 8701, 14, 52, "BAT"),
    ("Kartick", 29, 42, 3, 0, 0, 0, 0, 0, 2, 0, 1, 75, 11, 111, 0, 0, "AR"),
]


def seed_initial_data(conn: sqlite3.Connection) -> bool:
    """Insert initial player stats and match records only once.

    Returns True if seed rows were inserted, False if data already existed.
    """
    cursor = conn.cursor()
    existing = cursor.execute("SELECT COUNT(*) FROM stats;").fetchone()[0]
    if existing > 0:
        return False

    stats_rows = [
        (row[0], row[13], row[14], row[15], row[16], row[12], row[17])
        for row in SEED_PLAYERS
    ]
    cursor.executemany(
        """
        INSERT INTO stats (player, matches, runs, "100s", "50s", value, ctg)
        VALUES (?, ?, ?, ?, ?, ?, ?);
        """,
        stats_rows,
    )

    match_rows = [
        (
            1,
            "Match1",
            row[0],
            row[1],
            row[2],
            row[3],
            row[4],
            row[5],
            row[6],
            row[7],
            row[8],
            row[9],
            row[10],
            row[11],
        )
        for row in SEED_PLAYERS
    ]
    cursor.executemany(
        """
        INSERT INTO "match" (
            match_id, match_name, player, scored, faced, fours, sixes,
            bowled, maiden, given, wkts, catches, stumping, ro
        )
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?);
        """,
        match_rows,
    )
    return True
