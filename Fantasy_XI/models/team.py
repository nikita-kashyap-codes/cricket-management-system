"""Team model for Fantasy XI."""

from dataclasses import dataclass, field
from typing import List, Optional


@dataclass
class Team:
    """Represents a saved fantasy cricket team."""

    id: Optional[int]
    name: str
    player_ids: List[int] = field(default_factory=list)
    value: int = 0
    total_score: Optional[int] = None
    selected_match: Optional[str] = None
