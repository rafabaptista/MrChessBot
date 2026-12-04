import unittest

import tests.support  # noqa: F401
from config.environment_keys import bot_team_id
from model.swiss import Swiss, map_swiss_tournament
from model.tournament import Tournament


class TestSwiss(unittest.TestCase):
    def test_swiss_default_init(self):
        swiss = Swiss()

        self.assertIsInstance(swiss, Tournament)
        self.assertEqual(swiss.title, "")
        self.assertEqual(swiss.description, "")
        self.assertEqual(swiss.clock, 0)
        self.assertEqual(swiss.increment, 0)
        self.assertEqual(swiss.hour, 0)
        self.assertEqual(swiss.minute, 0)
        self.assertEqual(swiss.rounds, 0)
        self.assertEqual(swiss.interval, 0)
        self.assertEqual(swiss.team_id, bot_team_id)
        self.assertEqual(swiss.starts_at, 0)

    def test_swiss_custom_init(self):
        swiss = Swiss(
            title="Rapid Swiss",
            description="Weekly rapid",
            clock=10,
            increment=5,
            hour=20,
            minute=0,
            rounds=5,
            interval=30,
        )

        self.assertEqual(swiss.title, "Rapid Swiss")
        self.assertEqual(swiss.description, "Weekly rapid")
        self.assertEqual(swiss.clock, 10)
        self.assertEqual(swiss.increment, 5)
        self.assertEqual(swiss.hour, 20)
        self.assertEqual(swiss.minute, 0)
        self.assertEqual(swiss.rounds, 5)
        self.assertEqual(swiss.interval, 30)
        self.assertEqual(swiss.team_id, bot_team_id)
        self.assertEqual(swiss.starts_at, 0)

    def test_map_swiss_tournament(self):
        payload = {
            "title": "Classical Swiss",
            "description": "Weekend event",
            "clock": 15,
            "increment": 10,
            "hour": 18,
            "minute": 30,
            "rounds": 7,
            "interval": 60,
        }

        swiss = map_swiss_tournament(payload)

        self.assertIsInstance(swiss, Swiss)
        self.assertEqual(swiss.title, "Classical Swiss")
        self.assertEqual(swiss.description, "Weekend event")
        self.assertEqual(swiss.clock, 15)
        self.assertEqual(swiss.increment, 10)
        self.assertEqual(swiss.hour, 18)
        self.assertEqual(swiss.minute, 30)
        self.assertEqual(swiss.rounds, 7)
        self.assertEqual(swiss.interval, 60)
        self.assertEqual(swiss.team_id, bot_team_id)


if __name__ == "__main__":
    unittest.main()
