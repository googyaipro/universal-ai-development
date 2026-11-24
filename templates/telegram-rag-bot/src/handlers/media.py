"""Multimodal media handlers for voice notes and video round notes."""

from __future__ import annotations

import html
import io
import logging
from collections.abc import Callable

from aiogram import Bot, F, Router
from aiogram.types import Message
from aiogram.utils.chat_action import ChatActionSender

from src.config import Settings
from src.rag.retriever import WikiRetriever
from src.services.ai_service import AIService
from src.storage.dialog_memory import DialogMemory
from src.utils.telegram_helpers import answer_in_chunks

logger = logging.getLogger(__name__)

router = Router(name="media")

VOICE_NOTE_STT_PROMPT = (
    "Transcribe the spoken speech in this audio message word-for-word. "
    "Do NOT add any preamble, explanations, or commentary. "
    "Output ONLY the exact spoken text in the language it was spoken. "
    "If no speech is present or audible, reply with an empty string."
)

VIDEO_NOTE_STT_PROMPT = (
    "Extract and transcribe ONLY the spoken speech from this video note word-for-word. "
    "CRITICAL RULES:\n"
    "1. Do NOT describe visual elements, faces, clothing, people, surroundings, or actions.\n"
    "2. Do NOT add any preamble or prefixes (e.g. do NOT write 'I see a man saying...', 'The speaker says:', or 'In this video').\n"
    "3. Output ONLY the exact raw words spoken by the person in the video.\n"
    "4. If no speech is present or audible, reply with an empty string."
)


@router.message(F.voice)
async def handle_voice_message(
    message: Message,
    bot: Bot,
    ai_service: AIService,
    retriever: WikiRetriever,
    dialog_memory: DialogMemory,
    settings: Settings,
    t: Callable[..., str],
) -> None:
    if not message.voice or not message.from_user:
        return

    # Check file size limit (20 MB Bot API limit)
    if message.voice.file_size and message.voice.file_size > settings.max_file_size_bytes:
        await message.answer(t("bot.file_too_large"))
        return

    async with ChatActionSender.typing(
        chat_id=message.chat.id,
        bot=bot,
        interval=4.0,
        initial_sleep=0.0,
    ):
        # Download voice bytes into memory buffer
        buffer = io.BytesIO()
        try:
            await bot.download(message.voice.file_id, destination=buffer)
        except Exception as err:
            logger.error(f"Failed to download voice note: {err}")
            await message.answer(t("bot.error_generic"))
            return

        voice_bytes = buffer.getvalue()

        # Transcribe via Gemini multimodal perception
        try:
            transcription = await ai_service.transcribe_multimodal_bytes(
                data=voice_bytes,
                mime_type="audio/ogg",
                user_prompt=VOICE_NOTE_STT_PROMPT,
            )
        except Exception as err:
            logger.error("Voice transcription failed: %s", err)
            await message.answer(t("bot.error_generic"))
            return

        if not transcription.strip():
            await message.answer(t("bot.no_speech_detected"))
            return

        transcription = transcription.strip()
        user_id = message.from_user.id

        # Retrieve context and generate answer
        context_chunks = await retriever.retrieve_context(
            transcription,
            top_k=2,
            min_threshold=settings.rag_similarity_threshold,
        )
        history = await dialog_memory.get_history(user_id, limit=6)
        answer = await ai_service.generate_rag_answer(transcription, context_chunks, history)

        # Save to dialog memory
        await dialog_memory.add_turn(user_id, "user", transcription)
        await dialog_memory.add_turn(user_id, "model", answer)

        reply_text = t(
            "bot.voice_transcribed",
            text=html.escape(transcription),
            answer=answer,
        )

        await answer_in_chunks(message, reply_text, parse_mode="HTML")


@router.message(F.video_note)
async def handle_video_note_message(
    message: Message,
    bot: Bot,
    ai_service: AIService,
    retriever: WikiRetriever,
    dialog_memory: DialogMemory,
    settings: Settings,
    t: Callable[..., str],
) -> None:
    if not message.video_note or not message.from_user:
        return

    # Check file size limit (20 MB Bot API limit)
    if message.video_note.file_size and message.video_note.file_size > settings.max_file_size_bytes:
        await message.answer(t("bot.file_too_large"))
        return

    async with ChatActionSender.typing(
        chat_id=message.chat.id,
        bot=bot,
        interval=4.0,
        initial_sleep=0.0,
    ):
        # Download round video note bytes into memory buffer
        buffer = io.BytesIO()
        try:
            await bot.download(message.video_note.file_id, destination=buffer)
        except Exception as err:
            logger.error(f"Failed to download video note: {err}")
            await message.answer(t("bot.error_generic"))
            return

        video_bytes = buffer.getvalue()

        # Extract only spoken speech via Gemini multimodal perception
        try:
            transcription = await ai_service.transcribe_multimodal_bytes(
                data=video_bytes,
                mime_type="video/mp4",
                user_prompt=VIDEO_NOTE_STT_PROMPT,
            )
        except Exception as err:
            logger.error("Video note transcription failed: %s", err)
            await message.answer(t("bot.error_generic"))
            return

        if not transcription.strip():
            await message.answer(t("bot.no_speech_detected"))
            return

        transcription = transcription.strip()
        user_id = message.from_user.id
        context_chunks = await retriever.retrieve_context(
            transcription,
            top_k=2,
            min_threshold=settings.rag_similarity_threshold,
        )
        history = await dialog_memory.get_history(user_id, limit=6)
        answer = await ai_service.generate_rag_answer(transcription, context_chunks, history)

        await dialog_memory.add_turn(user_id, "user", transcription)
        await dialog_memory.add_turn(user_id, "model", answer)

        reply_text = t(
            "bot.video_transcribed",
            text=html.escape(transcription),
            answer=answer,
        )

        await answer_in_chunks(message, reply_text, parse_mode="HTML")
