"""Player and match data access service."""

from pathlib import Path
from typing import Dict, List, Optional, Sequence, Union

from database.db_connection import get_connection
from models.match import MatchPerformance
from models.player import Player, normalize_db_category


def _row_to_player(row) -> Player:
    return Player(
        id=row["id"],
        player=row["player"],
        matches=row["matches"],
        runs=row["runs"],
        hundreds=row["100s"],
        fifties=row["50s"],
        value=row["value"],
        ctg=row["ctg"],
    )


def _row_to_match_performance(row) -> MatchPerformance:
    return MatchPerformance(
        match_id=row["match_id"],
        match_name=row["match_name"],
        player=row["player"],
        scored=row["scored"],
        faced=row["faced"],
        fours=row["fours"],
        sixes=row["sixes"],
        bowled=row["bowled"],
        maiden=row["maiden"],
        given=row["given"],
        wkts=row["wkts"],
        catches=row["catches"],
        stumping=row["stumping"],
        ro=row["ro"],
    )


def get_all_players(db_path: Optional[Union[str, Path]] = None) -> List[Player]:
    """Fetch all players ordered by name."""
    conn = get_connection(db_path)
    try:
        rows = conn.execute(
            'SELECT id, player, matches, runs, "100s", "50s", value, ctg '
            "FROM stats ORDER BY id ASC;"
        ).fetchall()
        return [_row_to_player(row) for row in rows]
    finally:
        conn.close()


def get_players_by_category(
    category: str, db_path: Optional[Union[str, Path]] = None
) -> List[Player]:
    """Fetch players matching the given category (supports BOW/BWL normalization)."""
    db_cat = normalize_db_category(category)
    conn = get_connection(db_path)
    try:
        rows = conn.execute(
            'SELECT id, player, matches, runs, "100s", "50s", value, ctg '
            "FROM stats WHERE UPPER(ctg) = ? ORDER BY player ASC;",
            (db_cat,),
        ).fetchall()
        return [_row_to_player(row) for row in rows]
    finally:
        conn.close()


def get_player_by_id(
    player_id: int, db_path: Optional[Union[str, Path]] = None
) -> Optional[Player]:
    """Fetch a single player by primary key ID."""
    conn = get_connection(db_path)
    try:
        row = conn.execute(
            'SELECT id, player, matches, runs, "100s", "50s", value, ctg '
            "FROM stats WHERE id = ?;",
            (player_id,),
        ).fetchone()
        return _row_to_player(row) if row else None
    finally:
        conn.close()


def get_players_by_ids(
    player_ids: Sequence[int], db_path: Optional[Union[str, Path]] = None
) -> List[Player]:
    """Fetch players by a sequence of IDs while preserving the input order."""
    if not player_ids:
        return []
    placeholders = ",".join("?" for _ in player_ids)
    conn = get_connection(db_path)
    try:
        rows = conn.execute(
            'SELECT id, player, matches, runs, "100s", "50s", value, ctg '
            f"FROM stats WHERE id IN ({placeholders});",
            tuple(player_ids),
        ).fetchall()
        by_id = {row["id"]: _row_to_player(row) for row in rows}
        return [by_id[pid] for pid in player_ids if pid in by_id]
    finally:
        conn.close()


def get_player_match_performances(
    player_name: str, db_path: Optional[Union[str, Path]] = None
) -> List[MatchPerformance]:
    """Fetch all match performance rows for a given player."""
    conn = get_connection(db_path)
    try:
        rows = conn.execute(
            """
            SELECT match_id, match_name, player, scored, faced, fours, sixes,
                   bowled, maiden, given, wkts, catches, stumping, ro
            FROM "match"
            WHERE player = ?
            ORDER BY match_id ASC;
            """,
            (player_name,),
        ).fetchall()
        return [_row_to_match_performance(row) for row in rows]
    finally:
        conn.close()


def get_all_matches(db_path: Optional[Union[str, Path]] = None) -> List[str]:
    """Return distinct match names ordered by match_id."""
    conn = get_connection(db_path)
    try:
        rows = conn.execute(
            'SELECT DISTINCT match_name FROM "match" ORDER BY match_id ASC;'
        ).fetchall()
        return [row["match_name"] for row in rows]
    finally:
        conn.close()


def get_match_performance_map(
    match_name: str, db_path: Optional[Union[str, Path]] = None
) -> Dict[str, MatchPerformance]:
    """Return a mapping of player name -> MatchPerformance for the selected match."""
    conn = get_connection(db_path)
    try:
        rows = conn.execute(
            """
            SELECT match_id, match_name, player, scored, faced, fours, sixes,
                   bowled, maiden, given, wkts, catches, stumping, ro
            FROM "match"
            WHERE match_name = ?;
            """,
            (match_name,),
        ).fetchall()
        return {
            row["player"]: _row_to_match_performance(row) for row in rows
        }
    finally:
        conn.close()
