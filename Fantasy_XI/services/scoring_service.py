"""Fantasy cricket point calculation engine (independent of GUI/DB)."""

from typing import Any, Dict, Iterable, Mapping, Union

from models.match import MatchPerformance

PerformanceLike = Union[MatchPerformance, Mapping[str, Any]]


def _extract_field(performance: PerformanceLike, key: str, default: int = 0) -> int:
    if isinstance(performance, Mapping):
        value = performance.get(key, default)
    else:
        value = getattr(performance, key, default)
    return int(value or 0)


def calculate_batting_points(
    scored: int, faced: int, fours: int, sixes: int
) -> int:
    """Calculate fantasy batting points for a player's innings.

    Rules:
    - 1 point per 2 runs (integer division)
    - +5 for half-century (50-99), OR +10 for century (100+)
    - +2 for strike rate between 80 and 100 inclusive, OR +4 for > 100
    - +1 per four, +2 per six
    """
    runs = max(0, int(scored))
    balls = max(0, int(faced))
    num_fours = max(0, int(fours))
    num_sixes = max(0, int(sixes))

    points = runs // 2

    if runs >= 100:
        points += 10
    elif runs >= 50:
        points += 5

    if balls > 0:
        strike_rate = (runs / balls) * 100.0
        if 80.0 <= strike_rate <= 100.0:
            points += 2
        elif strike_rate > 100.0:
            points += 4

    points += num_fours * 1
    points += num_sixes * 2
    return points


def calculate_bowling_points(bowled: int, given: int, wkts: int) -> int:
    """Calculate fantasy bowling points for a player's bowling spell.

    Rules:
    - 10 points per wicket
    - +5 for 3-4 wickets, OR +10 for 5 or more wickets
    - Economy rate (Runs Given / (Balls Bowled / 6)):
      < 2.0 -> +10; 2.0 <= econ < 3.5 -> +7; 3.5 <= econ <= 4.5 -> +4
    - No maiden-over points awarded
    """
    balls = max(0, int(bowled))
    runs_given = max(0, int(given))
    wickets = max(0, int(wkts))

    points = wickets * 10

    if wickets >= 5:
        points += 10
    elif wickets >= 3:
        points += 5

    if balls > 0:
        overs = balls / 6.0
        economy = runs_given / overs
        if economy < 2.0:
            points += 10
        elif 2.0 <= economy < 3.5:
            points += 7
        elif 3.5 <= economy <= 4.5:
            points += 4

    return points


def calculate_fielding_points(catches: int, stumping: int, ro: int) -> int:
    """Calculate fantasy fielding points (10 per catch, stumping, or run out)."""
    num_catches = max(0, int(catches))
    num_stumping = max(0, int(stumping))
    num_ro = max(0, int(ro))
    return (num_catches + num_stumping + num_ro) * 10


def calculate_player_breakdown(performance: PerformanceLike) -> Dict[str, int]:
    """Return batting, bowling, fielding, and total fantasy points for a player."""
    batting = calculate_batting_points(
        scored=_extract_field(performance, "scored"),
        faced=_extract_field(performance, "faced"),
        fours=_extract_field(performance, "fours"),
        sixes=_extract_field(performance, "sixes"),
    )
    bowling = calculate_bowling_points(
        bowled=_extract_field(performance, "bowled"),
        given=_extract_field(performance, "given"),
        wkts=_extract_field(performance, "wkts"),
    )
    fielding = calculate_fielding_points(
        catches=_extract_field(performance, "catches"),
        stumping=_extract_field(performance, "stumping"),
        ro=_extract_field(performance, "ro"),
    )
    return {
        "batting": batting,
        "bowling": bowling,
        "fielding": fielding,
        "total": batting + bowling + fielding,
    }


def calculate_player_points(performance: PerformanceLike) -> int:
    """Calculate total fantasy points for a single player's match performance."""
    return calculate_player_breakdown(performance)["total"]


def calculate_team_points(performances: Iterable[PerformanceLike]) -> int:
    """Calculate total fantasy points for a collection of player performances."""
    return sum(calculate_player_points(perf) for perf in performances)
