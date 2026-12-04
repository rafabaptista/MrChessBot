import unittest
from datetime import datetime
from unittest.mock import patch

import discord

import tests.support  # noqa: F401
from general.team import team_tournaments
from model.arena import Arena
from model.swiss import Swiss
from model.tournament import Tournament


def _fixed_datetime_class(fixed_now: datetime):
    class FixedDateTime(datetime):
        @classmethod
        def now(cls, tz=None):
            return fixed_now

    return FixedDateTime


class TestTeamTournaments(unittest.TestCase):
    @patch("general.team.team_tournaments.create_arena_tournament", return_value="https://lichess.org/tournament/abc123")
    @patch("general.team.team_tournaments.get_tournament_start_time", return_value=1700000000000)
    def test_create_tournament_arena_success(self, mock_start_time, mock_create_arena):
        arena = Arena(title="Blitz Night", description="Fun", clock=3, increment=2, hour=24, minute=5, duration=90)

        result = team_tournaments.create_tournament_arena(arena)

        self.assertEqual(arena.team_id, team_tournaments.bot_team_id)
        self.assertEqual(arena.starts_at, 1700000000000)
        mock_start_time.assert_called_once_with(arena)
        mock_create_arena.assert_called_once_with(arena)
        self.assertEqual(
            result,
            "[Arena] Blitz Night (3+2) - 90m - 00:05 (GMT-3):\nhttps://lichess.org/tournament/abc123",
        )

    @patch("general.team.team_tournaments.create_arena_tournament", return_value=None)
    @patch("general.team.team_tournaments.get_tournament_start_time", return_value=1700000000000)
    def test_create_tournament_arena_failure(self, _mock_start_time, _mock_create_arena):
        arena = Arena(title="Blitz Night", clock=3, increment=2, hour=20, minute=0, duration=60)

        result = team_tournaments.create_tournament_arena(arena)

        self.assertIn("Não foi possível criar o torneio Blitz Night hoje.", result)

    @patch("general.team.team_tournaments.create_tournament_arena", return_value="created-arena")
    def test_create_arena_tournament_with_params_valid(self, mock_create_arena):
        result = team_tournaments.create_arena_tournament_with_params(
            "Blitz Cup, Weekly cup, 3, 2, 60, 20, 30"
        )

        self.assertEqual(result, "created-arena")
        created = mock_create_arena.call_args[0][0]
        self.assertIsInstance(created, Arena)
        self.assertEqual(created.title, "Blitz Cup")
        self.assertEqual(created.description, "Weekly cup")
        self.assertEqual(created.clock, 3)
        self.assertEqual(created.increment, 2)
        self.assertEqual(created.duration, 60)
        self.assertEqual(created.hour, 20)
        self.assertEqual(created.minute, 30)

    def test_create_arena_tournament_with_params_invalid_count(self):
        result = team_tournaments.create_arena_tournament_with_params("only, three, params")

        self.assertIn("Algo não está certo.", result)
        self.assertIn(".arena", result)

    @patch("general.team.team_tournaments.insert_new_arena_tournament", return_value=True)
    def test_add_arena_tournament_to_list_with_params_success_with_description(self, mock_insert):
        embed = team_tournaments.add_arena_tournament_to_list_with_params(
            "p1, Daily Arena, Fun games, 5, 3, 60, 19, 5"
        )

        self.assertIsInstance(embed, discord.Embed)
        self.assertEqual(embed.title, ":white_check_mark:")
        self.assertEqual(embed.color, discord.Color.green())
        self.assertIn("***p1***", embed.description)
        self.assertIn("[Arena] Daily Arena (5+3) - 1h - 19:05(GMT-3) - Fun games", embed.description)
        inserted_arena, list_name = mock_insert.call_args[0]
        self.assertEqual(list_name, "p1")
        self.assertEqual(inserted_arena.title, "Daily Arena")

    @patch("general.team.team_tournaments.insert_new_arena_tournament", return_value=True)
    def test_add_arena_tournament_to_list_with_params_success_without_description(self, _mock_insert):
        embed = team_tournaments.add_arena_tournament_to_list_with_params(
            "p1, Daily Arena, , 5, 0, 90, 21, 0"
        )

        self.assertEqual(embed.color, discord.Color.green())
        self.assertIn("[Arena] Daily Arena (5+0) - 1.5h - 21:00(GMT-3)", embed.description)
        self.assertFalse(embed.description.endswith(" - "))

    @patch("general.team.team_tournaments.insert_new_arena_tournament", return_value=False)
    def test_add_arena_tournament_to_list_with_params_insert_failure(self, _mock_insert):
        embed = team_tournaments.add_arena_tournament_to_list_with_params(
            "p1, Daily Arena, Desc, 5, 0, 60, 21, 0"
        )

        self.assertEqual(embed.title, ":exclamation:")
        self.assertEqual(embed.color, discord.Color.red())
        self.assertIn("Daily Arena", embed.description)
        self.assertIn("p1", embed.description)

    def test_add_arena_tournament_to_list_with_params_invalid_count_returns_error_embed(self):
        embed = team_tournaments.add_arena_tournament_to_list_with_params("p1, only_two")

        self.assertIsInstance(embed, discord.Embed)
        self.assertEqual(embed.title, ":exclamation:")
        self.assertEqual(embed.color, discord.Color.red())
        self.assertIn("[Arena]", embed.description)

    @patch("general.team.team_tournaments.create_swiss_tournament", return_value={"status": "created", "id": "sw123"})
    @patch("general.team.team_tournaments.get_tournament_start_time", return_value=1700000000000)
    def test_create_tournament_swiss_success(self, mock_start_time, mock_create_swiss):
        swiss = Swiss(title="Rapid Swiss", description="Desc", clock=10, increment=5, hour=25, minute=15, rounds=5, interval=30)

        result = team_tournaments.create_tournament_swiss(swiss)

        self.assertEqual(swiss.clock, 600)
        self.assertEqual(swiss.team_id, team_tournaments.bot_team_id)
        self.assertEqual(swiss.starts_at, 1700000000000)
        mock_start_time.assert_called_once_with(swiss)
        mock_create_swiss.assert_called_once_with(swiss)
        self.assertEqual(
            result,
            "[Suiço (Swiss)] Rapid Swiss (10+5) - 5 RD - 01:15 (GMT-3):\nhttps://lichess.org/swiss/sw123",
        )

    @patch("general.team.team_tournaments.create_swiss_tournament", return_value=None)
    @patch("general.team.team_tournaments.get_tournament_start_time", return_value=1700000000000)
    def test_create_tournament_swiss_none_response(self, _mock_start_time, _mock_create_swiss):
        swiss = Swiss(title="Rapid Swiss", clock=10, increment=5, hour=20, minute=0, rounds=5, interval=30)

        result = team_tournaments.create_tournament_swiss(swiss)

        self.assertIn("Não foi possível criar o torneio Rapid Swiss hoje.", result)

    @patch("general.team.team_tournaments.create_swiss_tournament", return_value={"status": "failed", "id": "sw123"})
    @patch("general.team.team_tournaments.get_tournament_start_time", return_value=1700000000000)
    def test_create_tournament_swiss_non_created_status(self, _mock_start_time, _mock_create_swiss):
        swiss = Swiss(title="Rapid Swiss", clock=10, increment=5, hour=20, minute=0, rounds=5, interval=30)

        result = team_tournaments.create_tournament_swiss(swiss)

        self.assertIn("Não foi possível criar o torneio Rapid Swiss hoje.", result)

    def test_get_tournament_start_time_same_day(self):
        fixed_now = datetime(2026, 6, 15, 10, 0, 0)
        tournament = Tournament("T", "", 3, 2, 20, 30, "team", 0)

        with patch("general.team.team_tournaments.datetime", _fixed_datetime_class(fixed_now)):
            result = team_tournaments.get_tournament_start_time(tournament)

        expected = int(datetime(2026, 6, 15, 20, 30, 0, 0).timestamp() * 1000)
        self.assertEqual(result, expected)

    def test_get_tournament_start_time_next_day_for_early_hours(self):
        fixed_now = datetime(2026, 6, 15, 10, 0, 0)
        tournament = Tournament("T", "", 3, 2, 25, 15, "team", 0)

        with patch("general.team.team_tournaments.datetime", _fixed_datetime_class(fixed_now)):
            result = team_tournaments.get_tournament_start_time(tournament)

        expected = int(datetime(2026, 6, 16, 1, 15, 0, 0).timestamp() * 1000)
        self.assertEqual(result, expected)

    def test_get_tournament_start_time_rolls_over_month(self):
        fixed_now = datetime(2026, 4, 30, 12, 0, 0)
        tournament = Tournament("T", "", 3, 2, 0, 45, "team", 0)

        with patch("general.team.team_tournaments.datetime", _fixed_datetime_class(fixed_now)):
            result = team_tournaments.get_tournament_start_time(tournament)

        expected = int(datetime(2026, 5, 1, 0, 45, 0, 0).timestamp() * 1000)
        self.assertEqual(result, expected)

    def test_get_tournament_start_time_rolls_over_year(self):
        fixed_now = datetime(2026, 12, 31, 22, 0, 0)
        tournament = Tournament("T", "", 3, 2, 26, 10, "team", 0)

        with patch("general.team.team_tournaments.datetime", _fixed_datetime_class(fixed_now)):
            result = team_tournaments.get_tournament_start_time(tournament)

        expected = int(datetime(2027, 1, 1, 2, 10, 0, 0).timestamp() * 1000)
        self.assertEqual(result, expected)

    @patch("general.team.team_tournaments.create_tournament_swiss", return_value="created-swiss")
    def test_create_swis_tournament_with_params_valid(self, mock_create_swiss):
        result = team_tournaments.create_swis_tournament_with_params(
            "Swiss Cup, Weekly, 10, 5, 7, 30, 21, 0"
        )

        self.assertEqual(result, "created-swiss")
        created = mock_create_swiss.call_args[0][0]
        self.assertIsInstance(created, Swiss)
        self.assertEqual(created.title, "Swiss Cup")
        self.assertEqual(created.description, "Weekly")
        self.assertEqual(created.clock, 10)
        self.assertEqual(created.increment, 5)
        self.assertEqual(created.rounds, 7)
        self.assertEqual(created.interval, 30)
        self.assertEqual(created.hour, 21)
        self.assertEqual(created.minute, 0)

    def test_create_swis_tournament_with_params_invalid_count(self):
        result = team_tournaments.create_swis_tournament_with_params("short, list")

        self.assertIn("Algo não está certo.", result)
        self.assertIn(".swiss", result)

    @patch("general.team.team_tournaments.insert_new_swiss_tournament", return_value=True)
    def test_add_swis_tournament_to_list_with_params_success_with_description(self, mock_insert):
        embed = team_tournaments.add_swis_tournament_to_list_with_params(
            "p2, Night Swiss, Play hard, 10, 5, 5, 30, 22, 15"
        )

        self.assertIsInstance(embed, discord.Embed)
        self.assertEqual(embed.title, ":white_check_mark:")
        self.assertEqual(embed.color, discord.Color.green())
        self.assertIn("***p2***", embed.description)
        self.assertIn("[Suiço/Swiss] Night Swiss (10+5) - 5 RD | 30s - 22:15 (GMT-3) - Play hard", embed.description)
        inserted_swiss, list_name = mock_insert.call_args[0]
        self.assertEqual(list_name, "p2")
        self.assertEqual(inserted_swiss.title, "Night Swiss")

    @patch("general.team.team_tournaments.insert_new_swiss_tournament", return_value=True)
    def test_add_swis_tournament_to_list_with_params_success_without_description(self, _mock_insert):
        embed = team_tournaments.add_swis_tournament_to_list_with_params(
            "p2, Night Swiss, , 10, 5, 5, 30, 22, 15"
        )

        self.assertEqual(embed.color, discord.Color.green())
        self.assertFalse(embed.description.endswith(" - "))

    @patch("general.team.team_tournaments.insert_new_swiss_tournament", return_value=False)
    def test_add_swis_tournament_to_list_with_params_insert_failure(self, _mock_insert):
        embed = team_tournaments.add_swis_tournament_to_list_with_params(
            "p2, Night Swiss, Desc, 10, 5, 5, 30, 22, 15"
        )

        self.assertEqual(embed.title, ":exclamation:")
        self.assertEqual(embed.color, discord.Color.red())
        self.assertIn("Night Swiss", embed.description)
        self.assertIn("p2", embed.description)

    def test_add_swis_tournament_to_list_with_params_invalid_count_returns_error_embed(self):
        embed = team_tournaments.add_swis_tournament_to_list_with_params("p2, too, few")

        self.assertIsInstance(embed, discord.Embed)
        self.assertEqual(embed.title, ":exclamation:")
        self.assertEqual(embed.color, discord.Color.red())
        self.assertIn("[Suiço]", embed.description)

    @patch("general.team.team_tournaments.load_tournament_list", return_value=None)
    def test_get_tournament_list_returns_error_embed_when_none(self, mock_load):
        embed = team_tournaments.get_tournament_list("p1")

        mock_load.assert_called_once_with("p1")
        self.assertEqual(embed.color, discord.Color.red())
        self.assertIn("p1", embed.description)

    @patch("general.team.team_tournaments.load_tournament_list")
    def test_get_tournament_list_formats_swiss_and_arena(self, mock_load):
        mock_load.return_value = (
            {
                "type": "S",
                "title": "Evening Swiss",
                "description": "Good luck",
                "clock": 10,
                "increment": 5,
                "hour": 24,
                "minute": 5,
                "rounds": 5,
                "interval": 30,
            },
            {
                "type": "A",
                "title": "Evening Arena",
                "description": "",
                "clock": 3,
                "increment": 2,
                "hour": 20,
                "minute": 30,
                "duration": 90,
            },
        )

        embed = team_tournaments.get_tournament_list("p1")

        self.assertEqual(embed.title, "Torneios Diários - p1")
        self.assertEqual(embed.color, discord.Color.green())
        self.assertIn("[Suiço] Evening Swiss (10+5) - 5 RD | 30s - 00:05 (GMT-3) - Good luck", embed.description)
        self.assertIn("[Arena] Evening Arena (3+2) - 90m - 20:30 (GMT-3)", embed.description)

    @patch("general.team.team_tournaments.load_tournament_list", return_value=None)
    def test_create_tournament_list_from_db_returns_error_when_none(self, mock_load):
        result = team_tournaments.create_tournament_list_from_db("p1")

        mock_load.assert_called_once_with("p1")
        self.assertIn("Ocorreu um erro ao criar os torneios da lista ***p1***", result)

    @patch("general.team.team_tournaments.send_message_to_team", return_value="OK")
    @patch("general.team.team_tournaments.create_tournament_arena", return_value="[Arena] A1")
    @patch("general.team.team_tournaments.create_tournament_swiss", return_value="[Swiss] S1")
    @patch("general.team.team_tournaments.load_tournament_list")
    def test_create_tournament_list_from_db_success_with_extra_message(
        self, mock_load, mock_swiss, mock_arena, mock_send_pm
    ):
        mock_load.return_value = (
            {
                "type": "S",
                "title": "S1",
                "description": "",
                "clock": 10,
                "increment": 5,
                "hour": 19,
                "minute": 0,
                "rounds": 5,
                "interval": 30,
            },
            {
                "type": "A",
                "title": "A1",
                "description": "",
                "clock": 3,
                "increment": 2,
                "hour": 21,
                "minute": 0,
                "duration": 60,
            },
        )
        fixed_now = datetime(2026, 6, 15, 9, 0, 0)

        with patch("general.team.team_tournaments.datetime", _fixed_datetime_class(fixed_now)):
            result = team_tournaments.create_tournament_list_from_db("p1, Join our Discord, today!")

        mock_load.assert_called_once_with("p1")
        mock_swiss.assert_called_once()
        mock_arena.assert_called_once()
        mock_send_pm.assert_called_once_with(result)
        self.assertIn("15/6/2026", result)
        self.assertIn("[Swiss] S1", result)
        self.assertIn("[Arena] A1", result)
        self.assertIn("Join our Discord, today!", result)

    @patch("general.team.team_tournaments.send_message_to_team", return_value=None)
    @patch("general.team.team_tournaments.load_tournament_list", return_value=())
    def test_create_tournament_list_from_db_team_message_failure(self, _mock_load, _mock_send_pm):
        result = team_tournaments.create_tournament_list_from_db("p1")

        self.assertTrue(
            result.startswith(
                "Ocorreu um erro ao enviar mensagem para os membros da Equipe no Lichess."
            )
        )

    @patch("general.team.team_tournaments.delete_tournament", return_value=True)
    def test_remove_tournament_by_title_success(self, mock_delete):
        embed = team_tournaments.remove_tournament_by_title("p1, Blitz Night", "sintax-info")

        mock_delete.assert_called_once_with("p1", "Blitz Night")
        self.assertEqual(embed.title, ":white_check_mark:")
        self.assertEqual(embed.color, discord.Color.green())
        self.assertIn("p1", embed.description)

    @patch("general.team.team_tournaments.delete_tournament", return_value=False)
    def test_remove_tournament_by_title_not_deleted(self, mock_delete):
        embed = team_tournaments.remove_tournament_by_title("p1, Missing", "sintax-info")

        mock_delete.assert_called_once_with("p1", "Missing")
        self.assertEqual(embed.title, ":exclamation:")
        self.assertEqual(embed.color, discord.Color.red())
        self.assertIn("sintax-info", embed.description)

    def test_remove_tournament_by_title_invalid_params(self):
        embed = team_tournaments.remove_tournament_by_title("only_list_name", "sintax-info")

        self.assertEqual(embed.color, discord.Color.red())
        self.assertIn("sintax-info", embed.description)

    @patch("general.team.team_tournaments.delete_all_tournaments_by_pattern_name", return_value=True)
    def test_remove_tournament_by_list_name_success(self, mock_delete_all):
        embed = team_tournaments.remove_tournament_by_list_name(" p1 ", "sintax-info")

        mock_delete_all.assert_called_once_with("p1")
        self.assertEqual(embed.title, ":white_check_mark:")
        self.assertEqual(embed.color, discord.Color.green())
        self.assertIn("p1", embed.description)

    @patch("general.team.team_tournaments.delete_all_tournaments_by_pattern_name", return_value=False)
    def test_remove_tournament_by_list_name_failure(self, mock_delete_all):
        embed = team_tournaments.remove_tournament_by_list_name("p1", "sintax-info")

        mock_delete_all.assert_called_once_with("p1")
        self.assertEqual(embed.color, discord.Color.red())
        self.assertIn("sintax-info", embed.description)

    @patch("general.team.team_tournaments.check_db_connection", return_value=True)
    def test_check_database_success(self, _mock_check):
        self.assertEqual(team_tournaments.check_database(), "====> D.B. Check: > SUCCESS < ...")

    @patch("general.team.team_tournaments.check_db_connection", return_value=False)
    def test_check_database_failure(self, _mock_check):
        self.assertEqual(team_tournaments.check_database(), "#### Error to connect to D.B.")


if __name__ == "__main__":
    unittest.main()
