import unittest
from types import SimpleNamespace
from unittest.mock import patch

import tests.support  # noqa: F401
from general.team import team_helper


class TestTeamHelper(unittest.TestCase):
    @patch.object(team_helper, "administrators_role", "Administrators")
    def test_is_user_has_permission_returns_true_when_admin_role_present(self):
        roles = [SimpleNamespace(name="Members"), SimpleNamespace(name="Administrators")]

        self.assertTrue(team_helper.is_user_has_permission_to_create_tournaments(roles))

    @patch.object(team_helper, "administrators_role", "Administrators")
    def test_is_user_has_permission_returns_false_when_admin_role_absent(self):
        roles = [SimpleNamespace(name="Members"), SimpleNamespace(name="Moderators")]

        self.assertFalse(team_helper.is_user_has_permission_to_create_tournaments(roles))
        self.assertFalse(team_helper.is_user_has_permission_to_create_tournaments([]))

    @patch.object(team_helper, "daily_tournament_channel_webhook", "9876543210/secret-token")
    def test_is_tournament_webhook_matches_webhook_id(self):
        self.assertTrue(team_helper.is_tournament_webhook(9876543210))
        self.assertFalse(team_helper.is_tournament_webhook(1234567890))


if __name__ == "__main__":
    unittest.main()
