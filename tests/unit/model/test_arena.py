import unittest

import tests.support  # noqa: F401
from config.environment_keys import bot_team_id
from model.arena import Arena, map_arena_tournament
from model.tournament import Tournament


class TestArena(unittest.TestCase):
    def test_arena_default_init(self):
        arena = Arena()

        self.assertIsInstance(arena, Tournament)
        self.assertEqual(arena.title, "")
        self.assertEqual(arena.description, "")
        self.assertEqual(arena.clock, 0)
        self.assertEqual(arena.increment, 0)
        self.assertEqual(arena.hour, 0)
        self.assertEqual(arena.minute, 0)
        self.assertEqual(arena.duration, 0)
        self.assertEqual(arena.team_id, bot_team_id)
        self.assertEqual(arena.starts_at, 0)

    def test_arena_custom_init(self):
        arena = Arena(
            title="Bullet Arena",
            description="Fast games",
            clock=1,
            increment=0,
            hour=21,
            minute=15,
            duration=60,
        )

        self.assertEqual(arena.title, "Bullet Arena")
        self.assertEqual(arena.description, "Fast games")
        self.assertEqual(arena.clock, 1)
        self.assertEqual(arena.increment, 0)
        self.assertEqual(arena.hour, 21)
        self.assertEqual(arena.minute, 15)
        self.assertEqual(arena.duration, 60)
        self.assertEqual(arena.team_id, bot_team_id)
        self.assertEqual(arena.starts_at, 0)

    def test_map_arena_tournament(self):
        payload = {
            "title": "Blitz Arena",
            "description": "Evening arena",
            "clock": 3,
            "increment": 2,
            "hour": 19,
            "minute": 45,
            "duration": 90,
        }

        arena = map_arena_tournament(payload)

        self.assertIsInstance(arena, Arena)
        self.assertEqual(arena.title, "Blitz Arena")
        self.assertEqual(arena.description, "Evening arena")
        self.assertEqual(arena.clock, 3)
        self.assertEqual(arena.increment, 2)
        self.assertEqual(arena.hour, 19)
        self.assertEqual(arena.minute, 45)
        self.assertEqual(arena.duration, 90)
        self.assertEqual(arena.team_id, bot_team_id)


if __name__ == "__main__":
    unittest.main()
