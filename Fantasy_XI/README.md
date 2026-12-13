# Fantasy XI – Python-Based Fantasy Cricket Team Management and Scoring System

A complete desktop GUI application built with **Python 3**, **Tkinter / ttk**, and **SQLite3** for creating, validating, saving, evaluating, and ranking fantasy cricket teams.

---

## Features

- **Manage Teams Menu & Shortcuts**
  - **New Team (`Ctrl+N`)**: Create a uniquely named team, warn on unsaved changes, and reset selections and points (`1000` available, `0` used).
  - **Open Team (`Ctrl+O`)**: Load any previously saved team from SQLite for viewing or editing.
  - **Save Team (`Ctrl+S`)**: Validate the 11-player squad composition and 1000-point budget, prevent accidental overwrites, and persist to SQLite.
  - **Evaluate Team (`Ctrl+E`)**: Select any saved team and match (`Match1`), compute individual batting, bowling, fielding, and total team fantasy points, and store evaluation results persistently.
  - **Leaderboard (`Ctrl+L`)**: View ranked evaluated teams sorted by highest score (with tie-aware ranking) and a visual score comparison bar chart.
- **Player Statistics Popup**: Inspect career statistics (`stats` table) and match-by-match performance (`match` table) for any player.
- **Automatic SQLite Initialization**: Automatically creates `fantasy_xi.db` with `stats`, `"match"`, and `teams` tables and seeds the 15 supplied player records once.

---

## Project Structure

```text
Fantasy_XI/
├── main.py
├── requirements.txt
├── README.md
├── database/
│   ├── __init__.py
│   ├── db_connection.py
│   ├── create_tables.py
│   └── seed_data.py
├── models/
│   ├── __init__.py
│   ├── player.py
│   ├── team.py
│   └── match.py
├── services/
│   ├── __init__.py
│   ├── player_service.py
│   ├── scoring_service.py
│   ├── team_service.py
│   └── leaderboard_service.py
├── gui/
│   ├── __init__.py
│   ├── theme.py
│   ├── main_window.py
│   ├── team_selection.py
│   ├── manage_teams.py
│   ├── evaluate_team.py
│   └── leaderboard.py
├── assets/
└── tests/
    ├── __init__.py
    ├── test_scoring.py
    └── test_team_validation.py
```

---

## Setup & Execution

### Prerequisites

- **Python 3.10+** (includes `tkinter`, `ttk`, `sqlite3`, and `unittest` in the standard library)

### 1. Navigate to the Project Folder

```powershell
cd "c:\Users\NIKITA KASHYAP\Desktop\cricket management\Fantasy_XI"
```

### 2. Install Dependencies

No external packages are required, though you can run the standard `pip` command to verify:

```powershell
pip install -r requirements.txt
```

### 3. Run the Application

```powershell
python main.py
```

### 4. Run Automated Tests

```powershell
python -m unittest discover -s tests -v
```

---

## Team Composition & Budget Rules

- **Total Players**: Exactly `11`
- **Maximum Budget**: `1000` points
- **Required Composition**:
  - Batsmen (`BAT`): `4`
  - Bowlers (`BOW` / `BWL`): `3`
  - All-rounders (`AR`): `3`
  - Wicket-keeper (`WK`): `1`
- Duplicate player selections and exceeding category or budget limits are prevented with clear popup messages.

---

## Fantasy Scoring Rules

- **Batting**:
  - `1` point for every `2` runs scored (`runs // 2`)
  - `+5` points for a half-century (`50–99`), OR `+10` points for a century (`100+`)
  - `+2` points for Strike Rate between `80` and `100` (inclusive), OR `+4` points for Strike Rate `> 100`
  - `+1` point per four, `+2` points per six
- **Bowling**:
  - `10` points per wicket
  - `+5` points for `3–4` wickets, OR `+10` points for `5+` wickets
  - Economy rate (`Runs Given / (Balls Bowled / 6)`): `< 2.0` (`+10`), `2.0 <= econ < 3.5` (`+7`), `3.5 <= econ <= 4.5` (`+4`)
  - No maiden-over points awarded
- **Fielding**:
  - `10` points each per catch, stumping, and run out

---

## Notes on Seed Dataset & UI Categories

- The supplied 15-player dataset in `database/seed_data.py` is preserved verbatim without inventing or altering player statistics.
- In the database `stats` table, bowlers use the category code `BWL`, whereas the UI radio buttons and selection counters display `BOW` (e.g., `Bowlers (BOW)`). `models/player.py` normalizes `BOW` ↔ `BWL` seamlessly so database records remain authoritative while the UI stays consistent with the specification.
- Certain player `ctg` assignments in the supplied seed dataset (such as `Umesh` and `Bumrah` marked `WK`, `Dhoni` marked `BAT`, and `Dhawan`/`Ashwin`/`Bhuvneshwar`/`Kartick` marked `AR`) are preserved exactly as provided in the assignment seed data.
