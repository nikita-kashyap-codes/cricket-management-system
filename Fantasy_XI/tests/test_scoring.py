"""Unit tests for the Fantasy XI scoring calculation engine."""

import unittest

from models.match import MatchPerformance
from services.scoring_service import (
    calculate_batting_points,
    calculate_bowling_points,
    calculate_fielding_points,
    calculate_player_points,
    calculate_team_points,
)


class TestBattingPoints(unittest.TestCase):
    def test_zero_balls_faced_no_division_by_zero(self) -> None:
        self.assertEqual(calculate_batting_points(0, 0, 0, 0), 0)

    def test_integer_division_for_odd_runs(self) -> None:
        # 49 runs -> 24 pts; SR = 49/75 * 100 = 65.33 -> 0; 3 fours -> 3
        self.assertEqual(calculate_batting_points(49, 75, 3, 0), 27)

    def test_half_century_and_strike_rate_above_100(self) -> None:
        # 56 runs -> 28 + 5 (fifty) + 4 (SR=124.44 > 100) + 3 (4s) + 2 (1 six) = 42
        self.assertEqual(calculate_batting_points(56, 45, 3, 1), 42)

    def test_century_does_not_stack_half_century(self) -> None:
        # Kohli: 102 runs -> 51 + 10 (century only) + 4 (SR=104.08 > 100) + 8 + 4 = 77
        self.assertEqual(calculate_batting_points(102, 98, 8, 2), 77)

    def test_strike_rate_boundary_80_and_100_inclusive(self) -> None:
        # 40 off 50 -> SR=80.0 (+2); 20 + 2 = 22
        self.assertEqual(calculate_batting_points(40, 50, 0, 0), 22)
        # 40 off 40 -> SR=100.0 (+2); 20 + 2 = 22
        self.assertEqual(calculate_batting_points(40, 40, 0, 0), 22)


class TestBowlingPoints(unittest.TestCase):
    def test_zero_balls_bowled_no_division_by_zero(self) -> None:
        self.assertEqual(calculate_bowling_points(0, 0, 0), 0)

    def test_economy_brackets_and_wickets(self) -> None:
        # < 2.0 econ: 60 balls (10 overs), 15 runs (econ 1.5), 1 wkt -> 10 + 10 = 20
        self.assertEqual(calculate_bowling_points(60, 15, 1), 20)
        # 2.0 <= econ < 3.5: 60 balls (10 overs), 20 runs (econ 2.0), 0 wkts -> 7
        self.assertEqual(calculate_bowling_points(60, 20, 0), 7)
        # 3.5 <= econ <= 4.5: 60 balls (10 overs), 45 runs (econ 4.5), 6 wkts
        # 6*10 + 10 (5+ wkt bonus, not stacked with 3-wkt) + 4 (econ 4.5) = 74
        self.assertEqual(calculate_bowling_points(60, 45, 6), 74)
        # > 4.5 econ: 54 balls (9 overs), 50 runs (econ 5.56), 4 wkts
        # 4*10 + 5 (3+ wkt bonus) + 0 = 45
        self.assertEqual(calculate_bowling_points(54, 50, 4), 45)


class TestFieldingAndTotals(unittest.TestCase):
    def test_fielding_points(self) -> None:
        self.assertEqual(calculate_fielding_points(3, 2, 0), 50)
        self.assertEqual(calculate_fielding_points(1, 0, 1), 20)

    def test_player_and_team_points(self) -> None:
        kohli = MatchPerformance(
            match_id=1,
            match_name="Match1",
            player="Kohli",
            scored=102,
            faced=98,
            fours=8,
            sixes=2,
            bowled=0,
            maiden=0,
            given=0,
            wkts=0,
            catches=0,
            stumping=0,
            ro=1,
        )
        dhoni = {
            "scored": 56,
            "faced": 45,
            "fours": 3,
            "sixes": 1,
            "bowled": 0,
            "given": 0,
            "wkts": 0,
            "catches": 3,
            "stumping": 2,
            "ro": 0,
        }
        # Kohli: 77 bat + 10 field = 87
        self.assertEqual(calculate_player_points(kohli), 87)
        # Dhoni: 42 bat + 50 field = 92
        self.assertEqual(calculate_player_points(dhoni), 92)
        self.assertEqual(calculate_team_points([kohli, dhoni]), 179)


if __name__ == "__main__":
    unittest.main()
