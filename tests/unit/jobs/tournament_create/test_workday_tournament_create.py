import importlib.util
import json
import sys
import unittest
from unittest.mock import MagicMock, patch

import requests

from tests.support import PROJECT_ROOT

JOB_DIR = PROJECT_ROOT / "src" / "jobs" / "tournament_create"


def _load_workday_module():
    previous_config = sys.modules.get("config")
    try:
        config_spec = importlib.util.spec_from_file_location("config", JOB_DIR / "config.py")
        config_module = importlib.util.module_from_spec(config_spec)
        sys.modules["config"] = config_module
        config_spec.loader.exec_module(config_module)

        job_spec = importlib.util.spec_from_file_location(
            "workday_tournament_create_job",
            JOB_DIR / "workday_tournament_create.py",
        )
        job_module = importlib.util.module_from_spec(job_spec)
        job_spec.loader.exec_module(job_module)
        return job_module
    finally:
        if previous_config is None:
            sys.modules.pop("config", None)
        else:
            sys.modules["config"] = previous_config


workday_job = _load_workday_module()

REQUEST_ERRORS = (
    requests.exceptions.HTTPError("http error"),
    requests.exceptions.ConnectionError("connection error"),
    requests.exceptions.Timeout("timeout"),
    requests.exceptions.RequestException("generic error"),
)


class TestWorkdayTournamentCreate(unittest.TestCase):
    def test_get_workday_tournament_content_creation_with_social_links(self):
        with (
            patch.object(workday_job, "command_tournament_create", ".torneio"),
            patch.object(workday_job, "weekly_tournament_name", "p1"),
            patch.object(workday_job, "bot_team_name", "Chess Club"),
            patch.object(workday_job, "team_whatsapp", "https://wa.me/test"),
            patch.object(workday_job, "team_discord", "https://discord.gg/test"),
        ):
            result = workday_job.get_workday_tournament_content_creation()

        self.assertEqual(
            result,
            ".torneio p1, Chess Club Social:\nWhatsApp: https://wa.me/test\n\nDiscord: https://discord.gg/test",
        )

    def test_get_workday_tournament_content_creation_without_social_links(self):
        with (
            patch.object(workday_job, "command_tournament_create", ".torneio"),
            patch.object(workday_job, "weekly_tournament_name", "p1"),
            patch.object(workday_job, "bot_team_name", "Chess Club"),
            patch.object(workday_job, "team_whatsapp", None),
            patch.object(workday_job, "team_discord", None),
        ):
            result = workday_job.get_workday_tournament_content_creation()

        self.assertEqual(result, ".torneio p1, Chess Club Social:\n")

    @patch.object(workday_job.requests, "post")
    def test_send_request_create_daily_tournament_success(self, mock_post):
        response = MagicMock()
        response.status_code = 204
        response.text = "ok"
        response.raise_for_status.return_value = None
        mock_post.return_value = response

        result = workday_job.send_request_create_daily_tournament(".torneio p1")

        mock_post.assert_called_once_with(
            workday_job.http_channel_webhook,
            headers=workday_job.json_header,
            data=json.dumps({workday_job.content_param: ".torneio p1"}),
            timeout=5,
        )
        self.assertEqual(result, "ok")

    @patch.object(workday_job.requests, "post")
    def test_send_request_create_daily_tournament_handles_errors(self, mock_post):
        for err in REQUEST_ERRORS:
            with self.subTest(error=type(err).__name__):
                mock_post.side_effect = err
                result = workday_job.send_request_create_daily_tournament(".torneio p1")
                self.assertEqual(result, workday_job.text_automate_webhook_not_work)

    @patch.object(workday_job, "send_request_create_daily_tournament")
    @patch.object(workday_job, "get_workday_tournament_content_creation", return_value="payload")
    def test_main_sends_generated_content(self, mock_content, mock_send):
        workday_job.main()

        mock_content.assert_called_once()
        mock_send.assert_called_once_with("payload")


if __name__ == "__main__":
    unittest.main()
