import os
import tempfile
import unittest
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock, patch

import discord

import tests.support  # noqa: F401
import main
from config.strings import bot_helper
from version import __version__


def _make_ctx(author_id=111, roles=None):
    ctx = MagicMock()
    ctx.send = AsyncMock()
    ctx.author = SimpleNamespace(id=author_id, roles=roles or [])
    return ctx


class TestMainHelpersAndEvents(unittest.IsolatedAsyncioTestCase):
    def test_get_embed_info(self):
        embed = main.get_embed_info("Some info")

        self.assertIsInstance(embed, discord.Embed)
        self.assertEqual(embed.description, "Some info")
        self.assertEqual(embed.color, discord.Color.blue())

    def test_get_embed_error(self):
        embed = main.get_embed_error(".cmd <arg>")

        self.assertIsInstance(embed, discord.Embed)
        self.assertIn(".cmd <arg>", embed.description)
        self.assertEqual(embed.color, discord.Color.red())

    async def test_on_ready(self):
        await main.on_ready()

    async def test_on_message_invokes_command_when_prefixed(self):
        message = SimpleNamespace(content=".ajuda")
        fake_ctx = MagicMock()

        with (
            patch.object(main.bot, "get_context", new=AsyncMock(return_value=fake_ctx)) as mock_get_ctx,
            patch.object(main.bot, "invoke", new=AsyncMock()) as mock_invoke,
        ):
            await main.on_message(message)

        mock_get_ctx.assert_awaited_once_with(message)
        mock_invoke.assert_awaited_once_with(fake_ctx)

    async def test_on_message_ignores_non_prefixed_message(self):
        message = SimpleNamespace(content="hello world")

        with (
            patch.object(main.bot, "get_context", new=AsyncMock()) as mock_get_ctx,
            patch.object(main.bot, "invoke", new=AsyncMock()) as mock_invoke,
        ):
            await main.on_message(message)

        mock_get_ctx.assert_not_awaited()
        mock_invoke.assert_not_awaited()

    async def test_send_bot_simple_text_answer_short_text(self):
        ctx = _make_ctx()

        await main.send_bot_simple_text_answer(ctx, "short response")

        ctx.send.assert_awaited_once_with("short response")

    async def test_send_bot_simple_text_answer_long_text_sends_file(self):
        ctx = _make_ctx()
        long_text = "x" * main.maximum_length_characters

        with tempfile.TemporaryDirectory() as tmp_dir:
            tmp_file = os.path.join(tmp_dir, "pgn.txt")
            with patch.object(main, "large_file_name", tmp_file):
                await main.send_bot_simple_text_answer(ctx, long_text)

            ctx.send.assert_awaited_once()
            args, kwargs = ctx.send.await_args
            self.assertEqual(args[0], "O resultado é muito grande. Tive que gerar um arquivo:")
            self.assertIsInstance(kwargs["file"], discord.File)

    async def test_send_no_permission_embed(self):
        ctx = _make_ctx()

        await main.send_no_permission_embed(ctx)

        ctx.send.assert_awaited_once()
        embed = ctx.send.await_args.kwargs["embed"]
        self.assertEqual(embed.title, "Sem permissão")
        self.assertEqual(embed.color, discord.Color.red())

    async def test_send_message_tournaments_channel_short_and_long(self):
        channel = MagicMock()
        channel.send = AsyncMock()

        with (
            patch.object(main, "team_tournaments_channel_id", "555"),
            patch.object(main.bot, "get_channel", return_value=channel) as mock_get_channel,
        ):
            await main.send_message_tournaments_channel("short")
            mock_get_channel.assert_called_with(555)
            channel.send.assert_awaited_once_with("short")

            channel.send.reset_mock()
            long_text = "y" * main.maximum_length_characters
            with tempfile.TemporaryDirectory() as tmp_dir:
                tmp_file = os.path.join(tmp_dir, "pgn.txt")
                with patch.object(main, "large_file_name", tmp_file):
                    await main.send_message_tournaments_channel(long_text)

            channel.send.assert_awaited_once()
            self.assertIsInstance(channel.send.await_args.kwargs["file"], discord.File)


class TestMainCommands(unittest.IsolatedAsyncioTestCase):
    async def test_help_command(self):
        ctx = _make_ctx()
        await main.bot.get_command("ajuda").callback(ctx)

        embed = ctx.send.await_args.kwargs["embed"]
        self.assertEqual(embed.description, bot_helper)
        self.assertEqual(embed.color, discord.Color.blue())

    async def test_version_command(self):
        ctx = _make_ctx()
        await main.bot.get_command("v").callback(ctx)

        embed = ctx.send.await_args.kwargs["embed"]
        self.assertEqual(embed.title, "Mr. Chess Bot")
        self.assertEqual(embed.description, f"Versão: {__version__}")
        self.assertEqual(embed.color, discord.Color.purple())

    def test_gif_and_pgn_commands_have_distinct_module_functions(self):
        self.assertIs(main.export_gif.callback, main.bot.get_command("gif").callback)
        self.assertIs(main.export_pgn.callback, main.bot.get_command("pgn").callback)
        self.assertIsNot(main.export_gif, main.export_pgn)

    async def test_gif_command_flows(self):
        gif_cb = main.bot.get_command("gif").callback

        ctx = _make_ctx()
        await gif_cb(ctx, link_match=None)
        self.assertEqual(ctx.send.await_args.kwargs["embed"].color, discord.Color.blue())

        ctx = _make_ctx()
        with patch.object(main, "get_game_gif", return_value="https://lichess.org/game/export/gif/abcd1234.gif") as mock_gif:
            await gif_cb(ctx, link_match="check https://lichess.org/abcd1234/white now")
        mock_gif.assert_called_once_with("https://lichess.org/abcd1234/white")
        ctx.send.assert_awaited_once_with("https://lichess.org/game/export/gif/abcd1234.gif")

        ctx = _make_ctx()
        with patch.object(main, "get_game_gif", side_effect=RuntimeError("boom")):
            await gif_cb(ctx, link_match="https://lichess.org/abcd1234")
        self.assertEqual(ctx.send.await_args.kwargs["embed"].color, discord.Color.red())

    async def test_pgn_command_flows(self):
        pgn_cb = main.bot.get_command("pgn").callback

        ctx = _make_ctx()
        await pgn_cb(ctx, link_match=None)
        self.assertEqual(ctx.send.await_args.kwargs["embed"].color, discord.Color.blue())

        ctx = _make_ctx()
        with patch.object(main, "get_game_pgn", return_value="1. e4 e5") as mock_pgn:
            await pgn_cb(ctx, link_match="https://lichess.org/abcd1234")
        mock_pgn.assert_called_once_with("https://lichess.org/abcd1234")
        ctx.send.assert_awaited_once_with("1. e4 e5")

        ctx = _make_ctx()
        with patch.object(main, "get_game_pgn", side_effect=RuntimeError("boom")):
            await pgn_cb(ctx, link_match="https://lichess.org/abcd1234")
        self.assertEqual(ctx.send.await_args.kwargs["embed"].color, discord.Color.red())

    async def test_confronto_command_flows(self):
        cb = main.bot.get_command("confronto").callback

        ctx = _make_ctx()
        await cb(ctx, message_received=None)
        self.assertEqual(ctx.send.await_args.kwargs["embed"].color, discord.Color.blue())

        ctx = _make_ctx()
        with patch.object(main, "get_confronts", return_value="score summary") as mock_confronts:
            await cb(ctx, message_received=" Alice , Bob ")
        mock_confronts.assert_called_once_with("alice", "bob")
        embed = ctx.send.await_args.kwargs["embed"]
        self.assertEqual(embed.title, "Confrontos")
        self.assertEqual(embed.description, "score summary")
        self.assertEqual(embed.color, discord.Color.green())

        ctx = _make_ctx()
        await cb(ctx, message_received="missing_comma")
        self.assertEqual(ctx.send.await_args.kwargs["embed"].color, discord.Color.red())

    async def test_perfil_command_flows(self):
        cb = main.bot.get_command("perfil").callback

        ctx = _make_ctx()
        await cb(ctx, profile=None)
        self.assertEqual(ctx.send.await_args.kwargs["embed"].color, discord.Color.blue())

        ctx = _make_ctx()
        with patch.object(main, "get_user_status", return_value="profile stats") as mock_status:
            await cb(ctx, profile=" Alice ")
        mock_status.assert_called_once_with("alice")
        embed = ctx.send.await_args.kwargs["embed"]
        self.assertEqual(embed.title, "Perfil do Usuário")
        self.assertEqual(embed.description, "profile stats")
        self.assertEqual(embed.color, discord.Color.green())

        ctx = _make_ctx()
        with patch.object(main, "get_user_status", side_effect=RuntimeError("boom")):
            await cb(ctx, profile="alice")
        self.assertEqual(ctx.send.await_args.kwargs["embed"].color, discord.Color.red())

    async def test_swiss_command_flows(self):
        cb = main.bot.get_command("swiss").callback

        ctx = _make_ctx()
        await cb(ctx, params=None)
        self.assertEqual(ctx.send.await_args.kwargs["embed"].color, discord.Color.blue())

        ctx = _make_ctx()
        with patch.object(main, "create_swis_tournament_with_params", return_value="swiss created") as mock_fn:
            await cb(ctx, params="T, D, 10, 5, 5, 30, 20, 0")
        mock_fn.assert_called_once_with("T, D, 10, 5, 5, 30, 20, 0")
        ctx.send.assert_awaited_once_with("swiss created")

        ctx = _make_ctx()
        with patch.object(main, "create_swis_tournament_with_params", side_effect=ValueError("bad")):
            await cb(ctx, params="bad")
        self.assertEqual(ctx.send.await_args.kwargs["embed"].color, discord.Color.red())

    async def test_arena_command_flows(self):
        cb = main.bot.get_command("arena").callback

        ctx = _make_ctx()
        await cb(ctx, params=None)
        self.assertEqual(ctx.send.await_args.kwargs["embed"].color, discord.Color.blue())

        ctx = _make_ctx()
        with patch.object(main, "create_arena_tournament_with_params", return_value="arena created") as mock_fn:
            await cb(ctx, params="T, D, 3, 2, 60, 20, 0")
        mock_fn.assert_called_once_with("T, D, 3, 2, 60, 20, 0")
        ctx.send.assert_awaited_once_with("arena created")

        ctx = _make_ctx()
        with patch.object(main, "create_arena_tournament_with_params", side_effect=ValueError("bad")):
            await cb(ctx, params="bad")
        self.assertEqual(ctx.send.await_args.kwargs["embed"].color, discord.Color.red())

    async def test_torneio_command_permissions_and_flows(self):
        cb = main.bot.get_command("torneio").callback

        # Unauthorized user
        ctx = _make_ctx()
        with (
            patch.object(main, "is_tournament_webhook", return_value=False),
            patch.object(main, "is_user_has_permission_to_create_tournaments", return_value=False),
        ):
            await cb(ctx, params="p1")
        self.assertEqual(ctx.send.await_args.kwargs["embed"].title, "Sem permissão")

        # Authorized with no params
        ctx = _make_ctx()
        with (
            patch.object(main, "is_tournament_webhook", return_value=True),
            patch.object(main, "is_user_has_permission_to_create_tournaments", return_value=False),
        ):
            await cb(ctx, params=None)
        self.assertEqual(ctx.send.await_args.kwargs["embed"].color, discord.Color.blue())

        # Authorized with params
        ctx = _make_ctx()
        with (
            patch.object(main, "is_tournament_webhook", return_value=False),
            patch.object(main, "is_user_has_permission_to_create_tournaments", return_value=True),
            patch.object(main, "create_tournament_list_from_db", return_value="daily list") as mock_create,
            patch.object(main, "send_message_tournaments_channel", new=AsyncMock()) as mock_channel_send,
        ):
            await cb(ctx, params="p1")
        mock_create.assert_called_once_with("p1")
        mock_channel_send.assert_awaited_once_with("daily list")
        ctx.send.assert_awaited_once_with("daily list")

        # Authorized with error
        ctx = _make_ctx()
        with (
            patch.object(main, "is_tournament_webhook", return_value=True),
            patch.object(main, "create_tournament_list_from_db", side_effect=RuntimeError("db down")),
        ):
            await cb(ctx, params="p1")
        self.assertEqual(ctx.send.await_args.kwargs["embed"].color, discord.Color.red())

    async def test_add_tournament_swiss_command_flows(self):
        cb = main.bot.get_command("adicionar-torneio-swiss").callback

        ctx = _make_ctx()
        with patch.object(main, "is_user_has_permission_to_create_tournaments", return_value=False):
            await cb(ctx, params="p1, ...")
        self.assertEqual(ctx.send.await_args.kwargs["embed"].title, "Sem permissão")

        ctx = _make_ctx()
        with patch.object(main, "is_user_has_permission_to_create_tournaments", return_value=True):
            await cb(ctx, params=None)
        self.assertEqual(ctx.send.await_args.kwargs["embed"].color, discord.Color.blue())

        ctx = _make_ctx()
        expected_embed = discord.Embed(title="ok", color=discord.Color.green())
        with (
            patch.object(main, "is_user_has_permission_to_create_tournaments", return_value=True),
            patch.object(main, "add_swis_tournament_to_list_with_params", return_value=expected_embed) as mock_add,
        ):
            await cb(ctx, params="p1, T, D, 10, 5, 5, 30, 20, 0")
        mock_add.assert_called_once_with("p1, T, D, 10, 5, 5, 30, 20, 0")
        ctx.send.assert_awaited_once_with(embed=expected_embed)

        ctx = _make_ctx()
        with (
            patch.object(main, "is_user_has_permission_to_create_tournaments", return_value=True),
            patch.object(main, "add_swis_tournament_to_list_with_params", side_effect=ValueError("bad")),
        ):
            await cb(ctx, params="bad")
        self.assertEqual(ctx.send.await_args.kwargs["embed"].color, discord.Color.red())

    async def test_add_tournament_arena_command_flows(self):
        cb = main.bot.get_command("adicionar-torneio-arena").callback

        ctx = _make_ctx()
        with patch.object(main, "is_user_has_permission_to_create_tournaments", return_value=False):
            await cb(ctx, params="p1, ...")
        self.assertEqual(ctx.send.await_args.kwargs["embed"].title, "Sem permissão")

        ctx = _make_ctx()
        with patch.object(main, "is_user_has_permission_to_create_tournaments", return_value=True):
            await cb(ctx, params=None)
        self.assertEqual(ctx.send.await_args.kwargs["embed"].color, discord.Color.blue())

        ctx = _make_ctx()
        expected_embed = discord.Embed(title="ok", color=discord.Color.green())
        with (
            patch.object(main, "is_user_has_permission_to_create_tournaments", return_value=True),
            patch.object(main, "add_arena_tournament_to_list_with_params", return_value=expected_embed) as mock_add,
        ):
            await cb(ctx, params="p1, T, D, 3, 2, 60, 20, 0")
        mock_add.assert_called_once_with("p1, T, D, 3, 2, 60, 20, 0")
        ctx.send.assert_awaited_once_with(embed=expected_embed)

        ctx = _make_ctx()
        with (
            patch.object(main, "is_user_has_permission_to_create_tournaments", return_value=True),
            patch.object(main, "add_arena_tournament_to_list_with_params", side_effect=ValueError("bad")),
        ):
            await cb(ctx, params="bad")
        self.assertEqual(ctx.send.await_args.kwargs["embed"].color, discord.Color.red())

    async def test_list_tournament_command_flows(self):
        cb = main.bot.get_command("listar-torneio").callback

        ctx = _make_ctx()
        await cb(ctx, list_name=None)
        self.assertEqual(ctx.send.await_args.kwargs["embed"].color, discord.Color.blue())

        ctx = _make_ctx()
        expected_embed = discord.Embed(title="list", color=discord.Color.green())
        with patch.object(main, "get_tournament_list", return_value=expected_embed) as mock_list:
            await cb(ctx, list_name=" p1 ")
        mock_list.assert_called_once_with("p1")
        ctx.send.assert_awaited_once_with(embed=expected_embed)

        ctx = _make_ctx()
        with patch.object(main, "get_tournament_list", side_effect=RuntimeError("err")):
            await cb(ctx, list_name="p1")
        self.assertEqual(ctx.send.await_args.kwargs["embed"].color, discord.Color.red())

    async def test_remove_tournament_command_flows(self):
        cb = main.bot.get_command("remover-torneio").callback

        ctx = _make_ctx()
        await cb(ctx, params=None)
        self.assertEqual(ctx.send.await_args.kwargs["embed"].color, discord.Color.blue())

        ctx = _make_ctx()
        expected_embed = discord.Embed(title="removed", color=discord.Color.green())
        with patch.object(main, "remove_tournament_by_title", return_value=expected_embed) as mock_remove:
            await cb(ctx, params="p1, Blitz")
        mock_remove.assert_called_once()
        self.assertEqual(mock_remove.call_args[0][0], "p1, Blitz")
        ctx.send.assert_awaited_once_with(embed=expected_embed)

        ctx = _make_ctx()
        with patch.object(main, "remove_tournament_by_title", side_effect=RuntimeError("err")):
            await cb(ctx, params="p1, Blitz")
        self.assertEqual(ctx.send.await_args.kwargs["embed"].color, discord.Color.red())

    async def test_remove_all_tournaments_by_list_command_flows(self):
        cb = main.bot.get_command("remover-lista-torneio").callback

        ctx = _make_ctx()
        await cb(ctx, list_name=None)
        self.assertEqual(ctx.send.await_args.kwargs["embed"].color, discord.Color.blue())

        ctx = _make_ctx()
        expected_embed = discord.Embed(title="removed all", color=discord.Color.green())
        with patch.object(main, "remove_tournament_by_list_name", return_value=expected_embed) as mock_remove_all:
            await cb(ctx, list_name="p1")
        mock_remove_all.assert_called_once()
        self.assertEqual(mock_remove_all.call_args[0][0], "p1")
        ctx.send.assert_awaited_once_with(embed=expected_embed)

        ctx = _make_ctx()
        with patch.object(main, "remove_tournament_by_list_name", side_effect=RuntimeError("err")):
            await cb(ctx, list_name="p1")
        self.assertEqual(ctx.send.await_args.kwargs["embed"].color, discord.Color.red())

    async def test_challenge_bot_command(self):
        ctx = _make_ctx()
        await main.bot.get_command("bot").callback(ctx)

        ctx.send.assert_awaited_once_with(
            "Para me desafiar no Lichess, basta clicar no link abaixo:\nhttps://lichess.org/?user=MrChessTheBot#friend"
        )


if __name__ == "__main__":
    unittest.main()
