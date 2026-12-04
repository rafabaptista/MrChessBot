import unittest
from unittest.mock import MagicMock, patch

import requests

import tests.support  # noqa: F401
from config.strings import text_match_not_found
from model.arena import Arena
from model.swiss import Swiss
from network.api.lichess import lichess
from network.api.lichess.http import (
    chess_pgn_header,
    http_crosstable,
    http_export_game_gif,
    http_get_game_pgn,
    http_get_user,
    http_post_new_arena_tournament,
    http_post_new_swiss_tournament,
    http_post_team,
    json_header,
    json_header_post_with_authorization_bot,
)
from util.constants import arena_tournament_link

REQUEST_ERRORS = (
    requests.exceptions.HTTPError("http error"),
    requests.exceptions.ConnectionError("connection error"),
    requests.exceptions.Timeout("timeout"),
    requests.exceptions.RequestException("generic error"),
)


def _mock_response(status_code=200, text="", json_data=None):
    response = MagicMock()
    response.status_code = status_code
    response.text = text
    response.json.return_value = json_data
    response.raise_for_status.return_value = None
    return response


class TestLichessApi(unittest.TestCase):
    @patch("network.api.lichess.lichess.requests.get")
    def test_export_game_pgn_success(self, mock_get):
        mock_get.return_value = _mock_response(text="[Event \"Casual\"]\n1. e4 e5")

        result = lichess.export_game_pgn("abcd1234")

        mock_get.assert_called_once_with(
            f"{http_get_game_pgn}abcd1234",
            headers=chess_pgn_header,
            timeout=5,
        )
        self.assertEqual(result, '[Event "Casual"]\n1. e4 e5')

    @patch("network.api.lichess.lichess.requests.get")
    def test_export_game_pgn_handles_request_errors(self, mock_get):
        for err in REQUEST_ERRORS:
            with self.subTest(error=type(err).__name__):
                mock_get.side_effect = err
                self.assertEqual(lichess.export_game_pgn("abcd1234"), text_match_not_found)

    def test_export_game_gif(self):
        self.assertEqual(
            lichess.export_game_gif("abcd1234"),
            f"{http_export_game_gif}abcd1234.gif",
        )

    def test_handle_url_game(self):
        self.assertEqual(
            lichess.handle_url_game('"https://lichess.org/abcd1234/white"'),
            "abcd1234/white",
        )
        self.assertEqual(
            lichess.handle_url_game("http://lichess.org/xyz98765"),
            "xyz98765",
        )
        self.assertEqual(
            lichess.handle_url_game("lichess.org/efgh5678#20"),
            "efgh5678#20",
        )

    def test_get_game_id(self):
        self.assertEqual(lichess.get_game_id("https://lichess.org/abcd1234/black"), "abcd1234")
        self.assertEqual(lichess.get_game_id('"https://lichess.org/12345678extra"'), "12345678")

    @patch("network.api.lichess.lichess.requests.get")
    def test_get_confronts_between_two_players_success(self, mock_get):
        payload = {"users": {"alice": 2, "bob": 1}, "nbGames": 3}
        mock_get.return_value = _mock_response(json_data=payload)

        result = lichess.get_confronts_between_two_players("alice", "bob")

        mock_get.assert_called_once_with(
            f"{http_crosstable}alice/bob",
            headers=json_header,
            timeout=5,
        )
        self.assertEqual(result, payload)

    @patch("network.api.lichess.lichess.requests.get")
    def test_get_confronts_between_two_players_handles_errors(self, mock_get):
        for err in REQUEST_ERRORS:
            with self.subTest(error=type(err).__name__):
                mock_get.side_effect = err
                self.assertIsNone(lichess.get_confronts_between_two_players("alice", "bob"))

    @patch("network.api.lichess.lichess.requests.get")
    def test_get_user_status_response_success(self, mock_get):
        payload = {"id": "alice", "perfs": {"blitz": {"games": 10, "rating": 1500}}}
        mock_get.return_value = _mock_response(json_data=payload)

        result = lichess.get_user_status_response("alice")

        mock_get.assert_called_once_with(
            f"{http_get_user}alice",
            headers=json_header,
            timeout=5,
        )
        self.assertEqual(result, payload)

    @patch("network.api.lichess.lichess.requests.get")
    def test_get_user_status_response_handles_errors(self, mock_get):
        for err in REQUEST_ERRORS:
            with self.subTest(error=type(err).__name__):
                mock_get.side_effect = err
                self.assertIsNone(lichess.get_user_status_response("alice"))

    @patch("network.api.lichess.lichess.requests.post")
    def test_create_swiss_tournament_success(self, mock_post):
        swiss = Swiss(title="Swiss 1", description="Desc", clock=600, increment=5, hour=20, minute=0, rounds=5, interval=30)
        swiss.team_id = "chess-team"
        swiss.starts_at = 1700000000000
        payload = {"id": "sw999", "status": "created"}
        mock_post.return_value = _mock_response(status_code=200, json_data=payload)

        result = lichess.create_swiss_tournament(swiss)

        mock_post.assert_called_once_with(
            f"{http_post_new_swiss_tournament}chess-team",
            headers=json_header_post_with_authorization_bot,
            data={
                "name": "Swiss 1",
                "description": "Desc",
                "clock.limit": 600,
                "clock.increment": 5,
                "nbRounds": 5,
                "startsAt": 1700000000000,
                "roundInterval": 30,
            },
            timeout=5,
        )
        self.assertEqual(result, payload)

    @patch("network.api.lichess.lichess.requests.post")
    def test_create_swiss_tournament_non_200_returns_none(self, mock_post):
        swiss = Swiss(title="Swiss 1")
        mock_post.return_value = _mock_response(status_code=201, json_data={"id": "sw999"})

        self.assertIsNone(lichess.create_swiss_tournament(swiss))

    @patch("network.api.lichess.lichess.requests.post")
    def test_create_swiss_tournament_handles_errors(self, mock_post):
        swiss = Swiss(title="Swiss 1")
        for err in REQUEST_ERRORS:
            with self.subTest(error=type(err).__name__):
                mock_post.side_effect = err
                self.assertIsNone(lichess.create_swiss_tournament(swiss))

    @patch("network.api.lichess.lichess.requests.post")
    def test_send_message_to_team_success(self, mock_post):
        mock_post.return_value = _mock_response(status_code=200)

        result = lichess.send_message_to_team("Hello team!")

        mock_post.assert_called_once_with(
            http_post_team,
            headers=json_header_post_with_authorization_bot,
            data={"message": "Hello team!"},
            timeout=5,
        )
        self.assertEqual(result, "OK")

    @patch("network.api.lichess.lichess.requests.post")
    def test_send_message_to_team_non_200_returns_none(self, mock_post):
        mock_post.return_value = _mock_response(status_code=202)

        self.assertIsNone(lichess.send_message_to_team("Hello team!"))

    @patch("network.api.lichess.lichess.requests.post")
    def test_send_message_to_team_handles_errors(self, mock_post):
        for err in REQUEST_ERRORS:
            with self.subTest(error=type(err).__name__):
                mock_post.side_effect = err
                self.assertIsNone(lichess.send_message_to_team("Hello team!"))

    @patch("network.api.lichess.lichess.requests.post")
    def test_create_arena_tournament_success(self, mock_post):
        arena = Arena(title="Arena 1", description="Desc", clock=3, increment=2, hour=20, minute=0, duration=60)
        arena.team_id = "chess-team"
        arena.starts_at = 1700000000000
        mock_post.return_value = _mock_response(status_code=200, json_data={"id": "ar777"})

        result = lichess.create_arena_tournament(arena)

        mock_post.assert_called_once_with(
            http_post_new_arena_tournament,
            headers=json_header_post_with_authorization_bot,
            data={
                "name": "Arena 1",
                "description": "Desc",
                "clockTime": 3,
                "clockIncrement": 2,
                "minutes": 60,
                "startDate": 1700000000000,
                "conditions.teamMember.teamId": "chess-team",
            },
            timeout=5,
        )
        self.assertEqual(result, f"{arena_tournament_link}ar777")

    @patch("network.api.lichess.lichess.requests.post")
    def test_create_arena_tournament_non_200_returns_none(self, mock_post):
        arena = Arena(title="Arena 1")
        mock_post.return_value = _mock_response(status_code=201, json_data={"id": "ar777"})

        self.assertIsNone(lichess.create_arena_tournament(arena))

    @patch("network.api.lichess.lichess.requests.post")
    def test_create_arena_tournament_handles_errors(self, mock_post):
        arena = Arena(title="Arena 1")
        for err in REQUEST_ERRORS:
            with self.subTest(error=type(err).__name__):
                mock_post.side_effect = err
                self.assertIsNone(lichess.create_arena_tournament(arena))


if __name__ == "__main__":
    unittest.main()
