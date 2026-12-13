"""Match performance model for Fantasy XI."""

from dataclasses import dataclass


@dataclass(frozen=True)
class MatchPerformance:
    """Represents a player's performance in a specific match."""

    match_id: int
    match_name: str
    player: str
    scored: int
    faced: int
    fours: int
    sixes: int
    bowled: int
    maiden: int
    given: int
    wkts: int
    catches: int
    stumping: int
    ro: int
