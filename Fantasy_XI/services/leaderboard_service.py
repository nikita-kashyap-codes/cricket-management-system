"""Leaderboard ranking service based on saved team evaluations."""

from pathlib import Path
from typing import Any, Dict, List, Optional, Union

from database.db_connection import get_connection


def get_leaderboard(
    db_path: Optional[Union[str, Path]] = None,
) -> List[Dict[str, Any]]:
    """Return evaluated teams sorted by highest total fantasy points.

    Uses standard competition ranking (1, 1, 3) when scores tie.
    """
    conn = get_connection(db_path)
    try:
        rows = conn.execute(
            """
            SELECT id, name, value, total_score, selected_match
            FROM teams
            WHERE total_score IS NOT NULL
            ORDER BY total_score DESC, name ASC;
            """
        ).fetchall()
    finally:
        conn.close()

    leaderboard: List[Dict[str, Any]] = []
    previous_score: Optional[int] = None
    current_rank = 0

    for index, row in enumerate(rows, start=1):
        score = row["total_score"]
        if previous_score is None or score != previous_score:
            current_rank = index
            previous_score = score
        leaderboard.append(
            {
                "rank": current_rank,
                "team_id": row["id"],
                "team_name": row["name"],
                "value": row["value"],
                "selected_match": row["selected_match"] or "-",
                "total_score": score,
            }
        )

    return leaderboard
