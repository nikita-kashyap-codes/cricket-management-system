"""Player model and category normalization helpers."""

from dataclasses import dataclass

UI_TO_DB_CATEGORY = {
    "BAT": "BAT",
    "BOW": "BWL",
    "BWL": "BWL",
    "AR": "AR",
    "WK": "WK",
}

DB_TO_UI_CATEGORY = {
    "BAT": "BAT",
    "BWL": "BOW",
    "BOW": "BOW",
    "AR": "AR",
    "WK": "WK",
}

CATEGORY_LABELS = {
    "BAT": "Batsmen (BAT)",
    "BOW": "Bowlers (BOW)",
    "AR": "All-rounders (AR)",
    "WK": "Wicket-keeper (WK)",
}


def normalize_db_category(category: str) -> str:
    """Normalize a category string (e.g. 'BOW' or 'BWL') to the DB category code."""
    key = category.strip().upper()
    return UI_TO_DB_CATEGORY.get(key, key)


def to_ui_category(category: str) -> str:
    """Convert a DB category code (e.g. 'BWL') to the UI category label code ('BOW')."""
    key = category.strip().upper()
    return DB_TO_UI_CATEGORY.get(key, key)


@dataclass(frozen=True)
class Player:
    """Represents a cricket player record from the stats table."""

    id: int
    player: str
    matches: int
    runs: int
    hundreds: int
    fifties: int
    value: int
    ctg: str

    @property
    def db_category(self) -> str:
        return normalize_db_category(self.ctg)

    @property
    def ui_category(self) -> str:
        return to_ui_category(self.ctg)
