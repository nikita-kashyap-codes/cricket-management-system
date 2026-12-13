"""Team validation, persistence, and evaluation service."""

from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple, Union

from database.db_connection import get_connection
from models.player import Player, normalize_db_category, to_ui_category
from models.team import Team
from services.player_service import get_match_performance_map, get_players_by_ids
from services.scoring_service import calculate_player_breakdown

MAX_BUDGET = 1000
REQUIRED_TEAM_SIZE = 11
CATEGORY_LIMITS: Dict[str, int] = {
    "BAT": 4,
    "BWL": 3,
    "AR": 3,
    "WK": 1,
}

_CATEGORY_LIMIT_MESSAGES: Dict[str, str] = {
    "BAT": "You can't select more than 4 batsmen.",
    "BWL": "You can't select more than 3 bowlers.",
    "AR": "You can't select more than 3 all-rounders.",
    "WK": "You can't select more than one wicket-keeper.",
}


def _parse_player_ids(raw_players: str) -> List[int]:
    if not raw_players:
        return []
    return [int(part.strip()) for part in raw_players.split(",") if part.strip()]


def _serialize_player_ids(player_ids: Sequence[int]) -> str:
    return ",".join(str(int(pid)) for pid in player_ids)


def _row_to_team(row) -> Team:
    return Team(
        id=row["id"],
        name=row["name"],
        player_ids=_parse_player_ids(row["players"]),
        value=row["value"],
        total_score=row["total_score"],
        selected_match=row["selected_match"],
    )


def count_categories(players: Sequence[Player]) -> Dict[str, int]:
    """Return player counts keyed by UI category codes: BAT, BOW, AR, WK."""
    counts = {"BAT": 0, "BOW": 0, "AR": 0, "WK": 0}
    for player in players:
        ui_cat = to_ui_category(player.ctg)
        if ui_cat in counts:
            counts[ui_cat] += 1
    return counts


def calculate_total_value(players: Sequence[Player]) -> int:
    """Return total point value of the given players."""
    return sum(player.value for player in players)


def validate_add_player(
    current_players: Sequence[Player],
    candidate: Player,
    max_budget: int = MAX_BUDGET,
) -> Tuple[bool, str]:
    """Validate adding a candidate player to the current selection."""
    if any(p.id == candidate.id for p in current_players):
        return False, "Your team already contains this player."

    if len(current_players) >= REQUIRED_TEAM_SIZE:
        return False, f"You cannot select more than {REQUIRED_TEAM_SIZE} players."

    candidate_db_cat = normalize_db_category(candidate.ctg)
    current_in_cat = sum(
        1
        for p in current_players
        if normalize_db_category(p.ctg) == candidate_db_cat
    )
    limit = CATEGORY_LIMITS.get(candidate_db_cat)
    if limit is not None and current_in_cat >= limit:
        message = _CATEGORY_LIMIT_MESSAGES.get(
            candidate_db_cat,
            f"Category limit reached for {candidate_db_cat}.",
        )
        return False, message

    projected_value = calculate_total_value(current_players) + candidate.value
    if projected_value > max_budget:
        return False, "Your team has exceeded the available points."

    return True, ""


def validate_complete_team(
    players: Sequence[Player],
    max_budget: int = MAX_BUDGET,
) -> Tuple[bool, str]:
    """Validate that a team meets the exact 11-player composition and budget."""
    unique_ids = {p.id for p in players}
    if len(unique_ids) != len(players):
        return False, "Your team contains duplicate players."

    if len(players) != REQUIRED_TEAM_SIZE:
        return (
            False,
            "You must select exactly 11 players with the required category composition.",
        )

    db_counts = {cat: 0 for cat in CATEGORY_LIMITS}
    for player in players:
        db_cat = normalize_db_category(player.ctg)
        db_counts[db_cat] = db_counts.get(db_cat, 0) + 1

    for cat, required in CATEGORY_LIMITS.items():
        if db_counts.get(cat, 0) != required:
            return (
                False,
                "You must select exactly 11 players with the required category composition.",
            )

    if calculate_total_value(players) > max_budget:
        return False, "Your team has exceeded the available points."

    return True, ""


def team_name_exists(
    name: str,
    exclude_team_id: Optional[int] = None,
    db_path: Optional[Union[str, Path]] = None,
) -> bool:
    """Check whether a team name already exists in the database (case-insensitive)."""
    cleaned = name.strip()
    if not cleaned:
        return False
    conn = get_connection(db_path)
    try:
        if exclude_team_id is None:
            row = conn.execute(
                "SELECT 1 FROM teams WHERE LOWER(name) = LOWER(?);",
                (cleaned,),
            ).fetchone()
        else:
            row = conn.execute(
                "SELECT 1 FROM teams WHERE LOWER(name) = LOWER(?) AND id != ?;",
                (cleaned, exclude_team_id),
            ).fetchone()
        return row is not None
    finally:
        conn.close()


def get_all_teams(db_path: Optional[Union[str, Path]] = None) -> List[Team]:
    """Return all saved teams ordered by name."""
    conn = get_connection(db_path)
    try:
        rows = conn.execute(
            "SELECT id, name, players, value, total_score, selected_match "
            "FROM teams ORDER BY name ASC;"
        ).fetchall()
        return [_row_to_team(row) for row in rows]
    finally:
        conn.close()


def get_team_by_id(
    team_id: int, db_path: Optional[Union[str, Path]] = None
) -> Optional[Team]:
    """Fetch a saved team by its primary key ID."""
    conn = get_connection(db_path)
    try:
        row = conn.execute(
            "SELECT id, name, players, value, total_score, selected_match "
            "FROM teams WHERE id = ?;",
            (team_id,),
        ).fetchone()
        return _row_to_team(row) if row else None
    finally:
        conn.close()


def get_team_by_name(
    name: str, db_path: Optional[Union[str, Path]] = None
) -> Optional[Team]:
    """Fetch a saved team by its name (case-insensitive)."""
    conn = get_connection(db_path)
    try:
        row = conn.execute(
            "SELECT id, name, players, value, total_score, selected_match "
            "FROM teams WHERE LOWER(name) = LOWER(?);",
            (name.strip(),),
        ).fetchone()
        return _row_to_team(row) if row else None
    finally:
        conn.close()


def save_team(
    name: str,
    player_ids: Sequence[int],
    team_id: Optional[int] = None,
    allow_overwrite: bool = False,
    db_path: Optional[Union[str, Path]] = None,
) -> Tuple[Team, str]:
    """Validate and persist a fantasy team to SQLite."""
    cleaned_name = name.strip()
    if not cleaned_name:
        raise ValueError("Team name cannot be empty.")

    players = get_players_by_ids(player_ids, db_path=db_path)
    if len(players) != len(player_ids):
        raise ValueError("One or more selected players were not found in the database.")

    is_valid, error_msg = validate_complete_team(players)
    if not is_valid:
        raise ValueError(error_msg)

    total_value = calculate_total_value(players)
    serialized_ids = _serialize_player_ids([p.id for p in players])

    conn = get_connection(db_path)
    try:
        existing_with_name = conn.execute(
            "SELECT id, name FROM teams WHERE LOWER(name) = LOWER(?);",
            (cleaned_name,),
        ).fetchone()

        if existing_with_name is not None:
            existing_id = existing_with_name["id"]
            if team_id is None:
                if not allow_overwrite:
                    raise ValueError(
                        f"Team '{existing_with_name['name']}' already exists. "
                        "Use Open Team to edit it or choose a different name."
                    )
                team_id = existing_id
            elif existing_id != team_id:
                raise ValueError(
                    f"Another team named '{existing_with_name['name']}' already exists."
                )

        if team_id is None:
            cursor = conn.execute(
                "INSERT INTO teams (name, players, value) VALUES (?, ?, ?);",
                (cleaned_name, serialized_ids, total_value),
            )
            saved_id = cursor.lastrowid
            action_msg = f"Team '{cleaned_name}' saved successfully."
        else:
            conn.execute(
                "UPDATE teams SET name = ?, players = ?, value = ? WHERE id = ?;",
                (cleaned_name, serialized_ids, total_value, team_id),
            )
            saved_id = team_id
            action_msg = f"Team '{cleaned_name}' updated successfully."

        conn.commit()
        row = conn.execute(
            "SELECT id, name, players, value, total_score, selected_match "
            "FROM teams WHERE id = ?;",
            (saved_id,),
        ).fetchone()
        return _row_to_team(row), action_msg
    finally:
        conn.close()


def evaluate_and_save_team(
    team_id: int,
    match_name: str,
    db_path: Optional[Union[str, Path]] = None,
) -> Dict[str, Any]:
    """Evaluate a saved team against a match and persist the total score."""
    if not match_name or not match_name.strip():
        raise ValueError("Please select a match to evaluate.")

    team = get_team_by_id(team_id, db_path=db_path)
    if team is None:
        raise ValueError("Selected team was not found.")

    players = get_players_by_ids(team.player_ids, db_path=db_path)
    is_valid, error_msg = validate_complete_team(players)
    if not is_valid:
        raise ValueError(error_msg)

    match_map = get_match_performance_map(match_name.strip(), db_path=db_path)
    if not match_map:
        raise ValueError(f"No performance records found for '{match_name}'.")

    player_results: List[Dict[str, Any]] = []
    total_score = 0

    for player in players:
        perf = match_map.get(player.player)
        if perf is None:
            breakdown = {"batting": 0, "bowling": 0, "fielding": 0, "total": 0}
        else:
            breakdown = calculate_player_breakdown(perf)

        total_score += breakdown["total"]
        player_results.append(
            {
                "id": player.id,
                "player": player.player,
                "category": to_ui_category(player.ctg),
                "batting": breakdown["batting"],
                "bowling": breakdown["bowling"],
                "fielding": breakdown["fielding"],
                "points": breakdown["total"],
            }
        )

    conn = get_connection(db_path)
    try:
        conn.execute(
            "UPDATE teams SET total_score = ?, selected_match = ? WHERE id = ?;",
            (total_score, match_name.strip(), team.id),
        )
        conn.commit()
    finally:
        conn.close()

    return {
        "team_id": team.id,
        "team_name": team.name,
        "match_name": match_name.strip(),
        "total_score": total_score,
        "players": player_results,
    }
