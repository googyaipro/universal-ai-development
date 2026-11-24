"""Unit tests for interactive /start, /help menus and bot menu commands."""

from __future__ import annotations

import asyncio
from unittest.mock import AsyncMock, MagicMock

from aiogram.types import InlineKeyboardMarkup
from pydantic import SecretStr

from src.bot import setup_bot_commands
from src.config import Settings
from src.handlers.commands import (
    get_main_menu_markup,
    handle_callback_menu_clear,
    handle_callback_menu_help,
    handle_callback_menu_id,
    handle_callback_menu_lang,
    handle_callback_menu_main,
    handle_help,
    handle_start,
)


def mock_t(key: str, **kwargs: object) -> str:
    if key == "bot.welcome":
        return f"Welcome, {kwargs.get('name')}!"
    if key == "bot.help":
        return "Help information and commands guide."
    if key == "bot.history_cleared":
        return "History cleared."
    return key


def test_main_menu_markup_buttons() -> None:
    markup_user = get_main_menu_markup(mock_t, is_admin=False)
    assert isinstance(markup_user, InlineKeyboardMarkup)
    assert len(markup_user.inline_keyboard) == 2  # 2 rows for regular user

    markup_admin = get_main_menu_markup(mock_t, is_admin=True)
    assert len(markup_admin.inline_keyboard) == 3  # 3 rows including admin panel buttons


def test_handle_start_sends_menu() -> None:
    async def run_test() -> None:
        message = MagicMock()
        message.from_user.first_name = "Alice"
        message.from_user.id = 123
        message.chat.id = 123
        message.answer = AsyncMock()

        settings = Settings(
            telegram_bot_token=SecretStr("123456:ABC-DEF1234ghIkl-zyx57W2v1u123ew11"),
            gemini_api_key=SecretStr("mock_key"),
        )

        await handle_start(message=message, settings=settings, t=mock_t)

        message.answer.assert_awaited_once()
        args, kwargs = message.answer.await_args
        assert args[0] == "Welcome, Alice!"
        assert isinstance(kwargs["reply_markup"], InlineKeyboardMarkup)

    asyncio.run(run_test())


def test_handle_help_sends_menu() -> None:
    async def run_test() -> None:
        message = MagicMock()
        message.from_user.first_name = "Bob"
        message.from_user.id = 456
        message.chat.id = 456
        message.answer = AsyncMock()

        settings = Settings(
            telegram_bot_token=SecretStr("123456:ABC-DEF1234ghIkl-zyx57W2v1u123ew11"),
            gemini_api_key=SecretStr("mock_key"),
        )

        await handle_help(message=message, settings=settings, t=mock_t)

        message.answer.assert_awaited_once()
        args, kwargs = message.answer.await_args
        assert args[0] == "Help information and commands guide."
        assert isinstance(kwargs["reply_markup"], InlineKeyboardMarkup)

    asyncio.run(run_test())


def test_setup_bot_commands() -> None:
    async def run_test() -> None:
        bot = MagicMock()
        bot.set_my_commands = AsyncMock()

        await setup_bot_commands(bot)
        bot.set_my_commands.assert_awaited_once()
        commands = bot.set_my_commands.await_args[0][0]
        cmd_names = [c.command for c in commands]
        assert "start" in cmd_names
        assert "help" in cmd_names
        assert "lang" in cmd_names
        assert "clear" in cmd_names
        assert "admin" in cmd_names

    asyncio.run(run_test())


def test_menu_callbacks_render_correctly() -> None:
    async def run_test() -> None:
        settings = Settings(
            telegram_bot_token=SecretStr("123456:ABC-DEF1234ghIkl-zyx57W2v1u123ew11"),
            gemini_api_key=SecretStr("mock_key"),
        )

        callback = MagicMock()
        callback.from_user.first_name = "Charlie"
        callback.from_user.id = 789
        callback.from_user.full_name = "Charlie Brown"
        callback.message.chat.id = 789
        callback.message.chat.title = "Private Chat"
        callback.message.edit_text = AsyncMock()
        callback.answer = AsyncMock()

        # 1. Test menu_help
        await handle_callback_menu_help(callback=callback, settings=settings, t=mock_t)
        callback.message.edit_text.assert_awaited()

        # 2. Test menu_lang
        await handle_callback_menu_lang(callback=callback, t=mock_t)
        callback.message.edit_text.assert_awaited()

        # 3. Test menu_clear
        dialog_memory = MagicMock()
        dialog_memory.clear_history = AsyncMock()
        await handle_callback_menu_clear(callback=callback, dialog_memory=dialog_memory, t=mock_t)
        dialog_memory.clear_history.assert_awaited_once_with(789)

        # 4. Test menu_id
        await handle_callback_menu_id(callback=callback, t=mock_t)
        callback.message.edit_text.assert_awaited()

        # 5. Test menu_main
        await handle_callback_menu_main(callback=callback, settings=settings, t=mock_t)
        callback.message.edit_text.assert_awaited()

    asyncio.run(run_test())
