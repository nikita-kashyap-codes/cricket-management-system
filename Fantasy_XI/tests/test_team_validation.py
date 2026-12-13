"""Unit and integration tests for team validation, SQLite persistence, and leaderboard."""

from pathlib import Path
import tempfile
import unittest

from database.db_connection import get_connection, initialize_database
from services.leaderboard_service import get_leaderboard
from services.player_service import (
    get_all_matches,
    get_all_players,
    get_players_by_category,
)
from services.team_service import (
    evaluate_and_save_team,
    get_all_teams,
    get_team_by_id,
    save_team,
    validate_add_player,
    validate_complete_team,
)


class TestTeamValidationAndDatabase(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp_dir = tempfile.TemporaryDirectory()
        self.db_path = Path(self._tmp_dir.name) / "test_fantasy_xi.db"
        initialize_database(self.db_path)

    def tearDown(self) -> None:
        self._tmp_dir.cleanup()

    def test_seed_data_inserted_once_with_exact_count(self) -> None:
        players = get_all_players(self.db_path)
        self.assertEqual(len(players), 15)
        # Re-initializing must not duplicate seed records
        initialize_database(self.db_path)
        self.assertEqual(len(get_all_players(self.db_path)), 15)
        self.assertEqual(get_all_matches(self.db_path), ["Match1"])

    def test_bow_category_normalizes_to_bwl(self) -> None:
        bowlers = get_players_by_category("BOW", self.db_path)
        self.assertEqual(len(bowlers), 4)
        self.assertTrue(all(p.ctg == "BWL" for p in bowlers))

    def _build_valid_eleven(self):
        # 4 BAT (360) + 3 BWL (250) + 3 AR (235) + 1 WK (60) = 905 <= 1000
        bats = [p for p in get_players_by_category("BAT", self.db_path) if p.player != "Kohli"][:4]
        bowls = [p for p in get_players_by_category("BOW", self.db_path) if p.player != "Axar"][:3]
        ars = [p for p in get_players_by_category("AR", self.db_path) if p.player != "Ashwin"][:3]
        wks = [p for p in get_players_by_category("WK", self.db_path) if p.player == "Bumrah"][:1]
        return bats + bowls + ars + wks

    def test_duplicate_player_rejected(self) -> None:
        players = get_all_players(self.db_path)
        kohli = next(p for p in players if p.player == "Kohli")
        ok, msg = validate_add_player([kohli], kohli)
        self.assertFalse(ok)
        self.assertEqual(msg, "Your team already contains this player.")

    def test_category_limits_enforced(self) -> None:
        bats = get_players_by_category("BAT", self.db_path)
        ok, msg = validate_add_player(bats[:4], bats[4])
        self.assertFalse(ok)
        self.assertIn("4 batsmen", msg)

        bowls = get_players_by_category("BOW", self.db_path)
        ok, msg = validate_add_player(bowls[:3], bowls[3])
        self.assertFalse(ok)
        self.assertIn("3 bowlers", msg)

        ars = get_players_by_category("AR", self.db_path)
        ok, msg = validate_add_player(ars[:3], ars[3])
        self.assertFalse(ok)
        self.assertIn("3 all-rounders", msg)

        wks = get_players_by_category("WK", self.db_path)
        ok, msg = validate_add_player([wks[0]], wks[1])
        self.assertFalse(ok)
        self.assertEqual(msg, "You can't select more than one wicket-keeper.")

    def test_budget_limit_enforced(self) -> None:
        # Select expensive players exceeding 1000 budget on the 11th player:
        # 4 BAT: Kohli(120)+Yuvraj(100)+Rahane(100)+Rohit(85) = 405
        # 3 BWL: Axar(100)+Kedar(90)+Jadeja(85) = 275
        # 3 AR: Ashwin(100)+Dhawan(85)+Bhuvneshwar(75) = 260
        # Subtotal = 940; adding Umesh (WK, 110) -> 1050 > 1000
        by_name = {p.player: p for p in get_all_players(self.db_path)}
        ten = [
            by_name["Kohli"],
            by_name["Yuvraj"],
            by_name["Rahane"],
            by_name["Rohit"],
            by_name["Axar"],
            by_name["Kedar"],
            by_name["Jadeja"],
            by_name["Ashwin"],
            by_name["Dhawan"],
            by_name["Bhuvneshwar"],
        ]
        ok, msg = validate_add_player(ten, by_name["Umesh"])
        self.assertFalse(ok)
        self.assertEqual(msg, "Your team has exceeded the available points.")

    def test_complete_team_validation_and_save_load_evaluate_leaderboard(self) -> None:
        eleven = self._build_valid_eleven()
        ok, msg = validate_complete_team(eleven)
        self.assertTrue(ok, msg)

        # Incomplete team cannot save
        with self.assertRaises(ValueError):
            save_team("Incomplete", [p.id for p in eleven[:10]], db_path=self.db_path)

        # Save valid team
        saved, _ = save_team(
            "ChampionsXI", [p.id for p in eleven], db_path=self.db_path
        )
        self.assertIsNotNone(saved.id)
        self.assertEqual(saved.value, sum(p.value for p in eleven))

        # Duplicate team name blocked unless updating own team_id
        with self.assertRaises(ValueError):
            save_team("championsxi", [p.id for p in eleven], db_path=self.db_path)

        # Reload from DB
        loaded = get_team_by_id(saved.id, db_path=self.db_path)
        self.assertIsNotNone(loaded)
        self.assertEqual(loaded.player_ids, [p.id for p in eleven])

        # Evaluate and persist
        eval_res = evaluate_and_save_team(saved.id, "Match1", db_path=self.db_path)
        self.assertEqual(eval_res["team_name"], "ChampionsXI")
        self.assertEqual(eval_res["match_name"], "Match1")
        self.assertEqual(len(eval_res["players"]), 11)
        expected_total = sum(item["points"] for item in eval_res["players"])
        self.assertEqual(eval_res["total_score"], expected_total)

        # Save a second team and verify leaderboard sorting & tie-free ranking
        by_name = {p.player: p for p in get_all_players(self.db_path)}
        team2_players = [
            by_name["Kohli"],
            by_name["Yuvraj"],
            by_name["Rahane"],
            by_name["Dhoni"],
            by_name["Pandya"],
            by_name["Jadeja"],
            by_name["Kedar"],
            by_name["Ashwin"],
            by_name["Dhawan"],
            by_name["Kartick"],
            by_name["Bumrah"],
        ]
        saved2, _ = save_team(
            "RoyalStrikers", [p.id for p in team2_players], db_path=self.db_path
        )
        eval2 = evaluate_and_save_team(saved2.id, "Match1", db_path=self.db_path)

        board = get_leaderboard(db_path=self.db_path)
        self.assertEqual(len(board), 2)
        self.assertGreaterEqual(board[0]["total_score"], board[1]["total_score"])
        self.assertEqual(len(get_all_teams(self.db_path)), 2)
        self.assertGreater(eval2["total_score"], 0)

        # Verify tables exist in SQLite directly
        conn = get_connection(self.db_path)
        try:
            tables = {
                row[0]
                for row in conn.execute(
                    "SELECT name FROM sqlite_master WHERE type='table';"
                ).fetchall()
            }
            self.assertTrue({"stats", "match", "teams"}.issubset(tables))
        finally:
            conn.close()


if __name__ == "__main__":
    unittest.main()
