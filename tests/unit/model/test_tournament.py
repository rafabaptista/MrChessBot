import unittest

import tests.support  # noqa: F401
from model.tournament import Tournament, fix_hour


class TestTournament(unittest.TestCase):
    def test_tournament_init_sets_all_attributes(self):
        tournament = Tournament(
            title="Daily Blitz",
            description="Blitz tournament",
            clock=3,
            increment=2,
            hour=20,
            minute=30,
            team_id="my-team",
            starts_at=1700000000000,
        )

        self.assertEqual(tournament.title, "Daily Blitz")
        self.assertEqual(tournament.description, "Blitz tournament")
        self.assertEqual(tournament.clock, 3)
        self.assertEqual(tournament.increment, 2)
        self.assertEqual(tournament.hour, 20)
        self.assertEqual(tournament.minute, 30)
        self.assertEqual(tournament.team_id, "my-team")
        self.assertEqual(tournament.starts_at, 1700000000000)

    def test_fix_hour_wraps_extended_hours(self):
        self.assertEqual(fix_hour(24), 0)
        self.assertEqual(fix_hour(25), 1)
        self.assertEqual(fix_hour(26), 2)

    def test_fix_hour_keeps_regular_hours_unchanged(self):
        for hour in (0, 1, 2, 12, 23, 27):
            with self.subTest(hour=hour):
                self.assertEqual(fix_hour(hour), hour)


if __name__ == "__main__":
    unittest.main()
