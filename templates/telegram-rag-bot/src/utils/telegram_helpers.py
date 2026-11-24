"""Telegram helper utilities for safe message chunking, formatting, and delivery."""

from __future__ import annotations

import html
import logging
import re
from typing import Any

from aiogram.exceptions import TelegramBadRequest
from aiogram.types import Message

logger = logging.getLogger(__name__)

TELEGRAM_MAX_MESSAGE_LENGTH = 4096
SAFE_CHUNK_SIZE = 4000


def markdown_to_telegram_html(text: str) -> str:
    """Convert CommonMark/GFM markdown to Telegram-compatible HTML."""
    if not text:
        return ""

    # 0. Temporarily protect valid existing Telegram HTML tags
    tg_tags: list[str] = []

    def save_tg_tag(match: re.Match[str]) -> str:
        tg_tags.append(match.group(0))
        return f"@@@TGTAG_{len(tg_tags)-1}@@@"

    text = re.sub(
        r"<\/?(?:b|strong|i|em|code|pre|s|strike|del|u|a|blockquote|tg-spoiler)(?:\s+[^>]+)?>",
        save_tg_tag,
        text,
        flags=re.IGNORECASE,
    )

    # 1. Protect code blocks (```lang\ncode\n```)
    code_blocks: list[str] = []

    def save_code_block(match: re.Match[str]) -> str:
        code_blocks.append(match.group(1))
        return f"@@@CODEBLOCK_{len(code_blocks)-1}@@@"

    text = re.sub(r"```(?:[a-zA-Z0-9_-]+)?\n?(.*?)```", save_code_block, text, flags=re.DOTALL)

    # 2. Protect inline code (`code`)
    inline_codes: list[str] = []

    def save_inline_code(match: re.Match[str]) -> str:
        inline_codes.append(match.group(1))
        return f"@@@INLINECODE_{len(inline_codes)-1}@@@"

    text = re.sub(r"`([^`\n]+)`", save_inline_code, text)

    # 3. HTML escape remaining plain text (<, >, &)
    text = html.escape(text)

    # 4. Headers (### Header -> <b>Header</b>)
    text = re.sub(r"^(?:#{1,6})\s+(.+)$", r"<b>\1</b>", text, flags=re.MULTILINE)

    # 5. Bold (**text** or __text__)
    text = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", text)
    text = re.sub(r"__(.+?)__", r"<b>\1</b>", text)

    # 6. Italic (*text* or _text_) with non-word boundaries
    text = re.sub(r"(?<!\w)\*([^\*\n]+)\*(?!\w)", r"<i>\1</i>", text)
    text = re.sub(r"(?<!\w)_([^_\n]+)_(?!\w)", r"<i>\1</i>", text)

    # 7. Bullet lists: lines starting with '* ' or '- ' -> '• '
    text = re.sub(r"^\s*[\*\-]\s+", "• ", text, flags=re.MULTILINE)

    # 8. Restore inline code
    for i, code in enumerate(inline_codes):
        text = text.replace(f"@@@INLINECODE_{i}@@@", f"<code>{html.escape(code)}</code>")

    # 9. Restore code blocks
    for i, code in enumerate(code_blocks):
        text = text.replace(f"@@@CODEBLOCK_{i}@@@", f"<pre><code>{html.escape(code)}</code></pre>")

    # 10. Restore preserved Telegram HTML tags
    for i, tag in enumerate(tg_tags):
        text = text.replace(f"@@@TGTAG_{i}@@@", tag)

    return text


def split_message_text(text: str, max_chars: int = SAFE_CHUNK_SIZE) -> list[str]:
    """Split long text into safe-sized chunks without breaking paragraphs or words."""
    if len(text) <= max_chars:
        return [text]

    chunks: list[str] = []
    current_chunk: list[str] = []
    current_length = 0

    lines = text.split("\n")
    for line in lines:
        line_len = len(line) + 1  # count newline
        if current_length + line_len <= max_chars:
            current_chunk.append(line)
            current_length += line_len
        else:
            if current_chunk:
                cleaned = "\n".join(current_chunk).strip()
                if cleaned:
                    chunks.append(cleaned)
                current_chunk = []
                current_length = 0

            # If a single line itself exceeds max_chars, split by words or slices
            if len(line) > max_chars:
                words = line.split(" ")
                word_chunk: list[str] = []
                word_len = 0
                for w in words:
                    if word_len + len(w) + 1 <= max_chars:
                        word_chunk.append(w)
                        word_len += len(w) + 1
                    else:
                        if word_chunk:
                            chunks.append(" ".join(word_chunk))
                        word_chunk = [w]
                        word_len = len(w) + 1
                if word_chunk:
                    current_chunk.append(" ".join(word_chunk))
                    current_length = len(" ".join(word_chunk)) + 1
            else:
                current_chunk.append(line)
                current_length = line_len

    if current_chunk:
        cleaned = "\n".join(current_chunk).strip()
        if cleaned:
            chunks.append(cleaned)

    return chunks


async def answer_in_chunks(
    message: Message,
    text: str,
    parse_mode: str | None = "HTML",
    **kwargs: Any,
) -> list[Message]:
    """Send text in chunks with automatic markdown-to-HTML conversion and plain-text fallback."""
    formatted_text = markdown_to_telegram_html(text) if parse_mode == "HTML" else text
    chunks = split_message_text(formatted_text)
    sent_messages: list[Message] = []

    for chunk in chunks:
        try:
            sent = await message.answer(chunk, parse_mode=parse_mode, **kwargs)
        except Exception as err:
            logger.warning(
                f"Failed to send with parse_mode={parse_mode}: {err}. Falling back to plain text."
            )
            # Safe fallback: split original unformatted text and send plain
            plain_chunks = split_message_text(text)
            for p_chunk in plain_chunks:
                sent = await message.answer(p_chunk, parse_mode=None, **kwargs)
                sent_messages.append(sent)
            return sent_messages
        sent_messages.append(sent)
    return sent_messages


async def safe_edit_message(
    message: Message,
    text: str,
    parse_mode: str | None = "HTML",
    **kwargs: Any,
) -> Message | None:
    """Edit message text safely with HTML formatting, plain-text fallback, and ignoring 'message is not modified'."""
    formatted_text = markdown_to_telegram_html(text) if parse_mode == "HTML" else text
    try:
        return await message.edit_text(formatted_text, parse_mode=parse_mode, **kwargs)
    except TelegramBadRequest as err:
        if "message is not modified" in str(err).lower():
            return message
        logger.warning(
            f"Failed to edit with parse_mode={parse_mode}: {err}. Falling back to plain text."
        )
        try:
            return await message.edit_text(text, parse_mode=None, **kwargs)
        except TelegramBadRequest as inner_err:
            if "message is not modified" in str(inner_err).lower():
                return message
            raise
    except Exception as err:
        logger.warning(
            f"Failed to edit with parse_mode={parse_mode}: {err}. Falling back to plain text."
        )
        try:
            return await message.edit_text(text, parse_mode=None, **kwargs)
        except TelegramBadRequest as inner_err:
            if "message is not modified" in str(inner_err).lower():
                return message
            raise
