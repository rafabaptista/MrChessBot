import unittest
from unittest.mock import patch

import tests.support  # noqa: F401
from config.strings import text_no_info_found
from general.answer import (
    export_confronts_result,
    export_user_status,
    get_confronts,
    get_game_gif,
    get_game_pgn,
    get_user_status,
    number_of_matches_played,
)


class TestAnswer(unittest.TestCase):
    @patch("general.answer.export_game_pgn", return_value="1. e4 e5")
    @patch("general.answer.get_game_id", return_value="abcd1234")
    def test_get_game_pgn(self, mock_get_game_id, mock_export_game_pgn):
        result = get_game_pgn("https://lichess.org/abcd1234/white")

        mock_get_game_id.assert_called_once_with("https://lichess.org/abcd1234/white")
        mock_export_game_pgn.assert_called_once_with("abcd1234")
        self.assertEqual(result, "1. e4 e5")

    @patch("general.answer.export_game_gif", return_value="https://lichess.org/game/export/gif/abcd1234.gif")
    @patch("general.answer.get_game_id", return_value="abcd1234")
    def test_get_game_gif(self, mock_get_game_id, mock_export_game_gif):
        result = get_game_gif("https://lichess.org/abcd1234")

        mock_get_game_id.assert_called_once_with("https://lichess.org/abcd1234")
        mock_export_game_gif.assert_called_once_with("abcd1234")
        self.assertEqual(result, "https://lichess.org/game/export/gif/abcd1234.gif")

    def test_number_of_matches_played_singular_and_plural(self):
        self.assertEqual(number_of_matches_played(1), "**1** vez.")
        self.assertEqual(number_of_matches_played(0), "**0** vezes.")
        self.assertEqual(number_of_matches_played(5), "**5** vezes.")

    def test_export_confronts_result(self):
        json_users = {"alice": 3.5, "bob": 1.5}
        json_response = {"nbGames": 5, "users": json_users}

        result = export_confronts_result("alice", "bob", json_response, json_users)

        self.assertIn("**alice**", result)
        self.assertIn("**bob**", result)
        self.assertIn("**5** vezes.", result)
        self.assertIn("**alice** [3.5] x [1.5] **bob**", result)

    @patch("general.answer.get_confronts_between_two_players")
    def test_get_confronts_success(self, mock_get_confronts):
        mock_get_confronts.return_value = {
            "nbGames": 1,
            "users": {"alice": 1, "bob": 0},
        }

        result = get_confronts("alice", "bob")

        mock_get_confronts.assert_called_once_with("alice", "bob")
        self.assertIn("**1** vez.", result)
        self.assertIn("**alice** [1] x [0] **bob**", result)

    @patch("general.answer.get_confronts_between_two_players", return_value=None)
    def test_get_confronts_not_found(self, mock_get_confronts):
        result = get_confronts("alice", "bob")

        mock_get_confronts.assert_called_once_with("alice", "bob")
        self.assertEqual(result, text_no_info_found)

    def test_export_user_status(self):
        response = {
            "perfs": {
                "bullet": {"games": 100, "rating": 1500},
                "blitz": {"games": 200, "rating": 1600},
                "rapid": {"games": 50, "rating": 1700},
                "classical": {"games": 20, "rating": 1800},
                "correspondence": {"games": 5, "rating": 1900},
            },
            "count": {
                "all": 375,
                "win": 200,
                "loss": 150,
                "draw": 25,
            },
            "url": "https://lichess.org/@/alice",
        }

        result = export_user_status("alice", response)

        self.assertIn("**alice**", result)
        self.assertIn("**375**", result)
        self.assertIn("200", result)
        self.assertIn("150", result)
        self.assertIn("25", result)
        self.assertIn("1500", result)
        self.assertIn("1600", result)
        self.assertIn("1700", result)
        self.assertIn("1800", result)
        self.assertIn("1900", result)
        self.assertIn("https://lichess.org/@/alice", result)

    @patch("general.answer.get_user_status_response")
    def test_get_user_status_success(self, mock_get_status):
        mock_get_status.return_value = {
            "perfs": {
                "bullet": {"games": 1, "rating": 1500},
                "blitz": {"games": 2, "rating": 1550},
                "rapid": {"games": 3, "rating": 1600},
                "classical": {"games": 4, "rating": 1650},
                "correspondence": {"games": 5, "rating": 1700},
            },
            "count": {"all": 15, "win": 8, "loss": 5, "draw": 2},
            "url": "https://lichess.org/@/bob",
        }

        result = get_user_status("bob")

        mock_get_status.assert_called_once_with("bob")
        self.assertIn("**bob**", result)
        self.assertIn("https://lichess.org/@/bob", result)

    @patch("general.answer.get_user_status_response", return_value=None)
    def test_get_user_status_not_found(self, mock_get_status):
        result = get_user_status("unknown")

        mock_get_status.assert_called_once_with("unknown")
        self.assertEqual(result, text_no_info_found)


if __name__ == "__main__":
    unittest.main()
