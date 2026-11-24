"""Unit tests for Telegram message formatting and splitting utilities."""

from __future__ import annotations

import asyncio
from unittest.mock import AsyncMock, MagicMock

from src.utils.telegram_helpers import (
    answer_in_chunks,
    markdown_to_telegram_html,
    safe_edit_message,
    split_message_text,
)


def test_short_message_not_split() -> None:
    text = "Hello world! This is a short message."
    chunks = split_message_text(text)
    assert len(chunks) == 1
    assert chunks[0] == text


def test_long_message_split_cleanly() -> None:
    paragraph = "A" * 2500
    long_text = f"{paragraph}\n\n{paragraph}"
    chunks = split_message_text(long_text, max_chars=3000)
    assert len(chunks) == 2
    assert chunks[0] == paragraph
    assert chunks[1] == paragraph


def test_markdown_to_telegram_html_conversion() -> None:
    raw_md = (
        "Here are features:\n"
        "* **Multimodal:** Supports text, voice notes, and video notes.\n"
        "* **Model:** Powered by `gemini-3.5-flash-lite`.\n"
        "### Section Header\n"
        "Check <tag> & `code with <br>`"
    )
    html_out = markdown_to_telegram_html(raw_md)

    assert "• <b>Multimodal:</b> Supports text, voice notes, and video notes." in html_out
    assert "• <b>Model:</b> Powered by <code>gemini-3.5-flash-lite</code>." in html_out
    assert "<b>Section Header</b>" in html_out
    assert "&lt;tag&gt; &amp; <code>code with &lt;br&gt;</code>" in html_out


def test_markdown_to_telegram_html_preserves_existing_tags() -> None:
    input_text = "🎙 <b>Header:</b>\n<i>User Query</i>\n\n* **Bullet:** Item"
    html_out = markdown_to_telegram_html(input_text)
    assert "🎙 <b>Header:</b>" in html_out
    assert "<i>User Query</i>" in html_out
    assert "• <b>Bullet:</b> Item" in html_out


def test_safe_edit_message_fallback_on_error() -> None:
    async def run_test() -> None:
        message = MagicMock()
        # Simulate TelegramBadRequest on HTML parsing, success on fallback
        message.edit_text = AsyncMock(side_effect=[Exception("Entity parse error"), MagicMock()])
        await safe_edit_message(message, "Some text with **bold**", parse_mode="HTML")
        assert message.edit_text.call_count == 2
        # First call with HTML
        assert message.edit_text.call_args_list[0].kwargs.get("parse_mode") == "HTML"
        # Second fallback call without parse_mode
        assert message.edit_text.call_args_list[1].kwargs.get("parse_mode") is None

    asyncio.run(run_test())


def test_safe_edit_message_ignores_message_not_modified() -> None:
    async def run_test() -> None:
        from aiogram.exceptions import TelegramBadRequest

        message = MagicMock()
        err = TelegramBadRequest(
            method=MagicMock(),
            message="Bad Request: message is not modified: specified new message content and reply markup are exactly the same as a current content and reply markup of the message",
        )
        message.edit_text = AsyncMock(side_effect=err)

        result = await safe_edit_message(message, "Same text")
        # Must catch TelegramBadRequest without raising and return message
        assert result is message
        message.edit_text.assert_awaited_once()

    asyncio.run(run_test())
