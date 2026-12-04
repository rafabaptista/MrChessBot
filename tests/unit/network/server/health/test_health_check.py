import unittest
from unittest.mock import patch

import tests.support  # noqa: F401
from network.server.health.health_check import health_check, health_database_check


class TestHealthCheck(unittest.TestCase):
    def test_health_check_returns_true(self):
        self.assertTrue(health_check())

    @patch("network.server.health.health_check.check_db_connection", return_value=True)
    def test_health_database_check_success(self, mock_check_db):
        self.assertTrue(health_database_check())
        mock_check_db.assert_called_once()

    @patch("network.server.health.health_check.check_db_connection", return_value=False)
    def test_health_database_check_failure(self, mock_check_db):
        self.assertFalse(health_database_check())
        mock_check_db.assert_called_once()


if __name__ == "__main__":
    unittest.main()
