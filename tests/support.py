import os
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
SRC_DIR = PROJECT_ROOT / "src"

if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

DEFAULT_TEST_ENV = {
    "mrchesskey": "test-discord-token",
    "mrchesslichessapiaccesstoken": "test-lichess-token",
    "botname": "<@123456789>",
    "bot_team_name": "Test Chess Team",
    "bot_team_id": "test-chess-team",
    "administrators_role": "Administrators",
    "teamtournamentchannelid": "123456789012345678",
    "dailytournamentchannelwebhook": "987654321098765432/test-webhook-token",
    "teamwhatsapp": "https://chat.whatsapp.com/test",
    "teamdiscord": "https://discord.gg/test",
    "weeklytournamentname": "p1",
    "mrchessdbclient": "mongodb://localhost:27017",
    "mrchessdbname": "mrchess_test",
}


def setup_test_env():
    for key, value in DEFAULT_TEST_ENV.items():
        os.environ.setdefault(key, value)


setup_test_env()
