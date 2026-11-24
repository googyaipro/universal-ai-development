"""Command handlers: /start, /help, /lang, /id, /status, /reindex, /forget."""

from __future__ import annotations

from typing import Any, Callable

from aiogram import F, Router
from aiogram.filters import Command, CommandStart
from aiogram.types import CallbackQuery, InlineKeyboardButton, InlineKeyboardMarkup, Message

from src.config import Settings
from src.middlewares.i18n import SUPPORTED_LOCALES, set_user_locale
from src.rag.retriever import WikiRetriever
from src.storage.audit_log import AuditLogStore
from src.storage.dialog_memory import DialogMemory
from src.utils.telegram_helpers import safe_edit_message

router = Router(name="commands")

LANGUAGE_NAMES = {
    "en": "🇬🇧 English",
    "de": "🇩🇪 Deutsch",
    "fr": "🇫🇷 Français",
    "fi": "🇫🇮 Suomi",
    "ru": "🇷🇺 Русский",
    "ka": "🇬🇪 ქართული",
}


def is_admin_or_admin_chat(event: Message | CallbackQuery, settings: Settings) -> bool:
    """Check if message or callback is from an admin user or from the admin HQ chat."""
    chat = event.message.chat if isinstance(event, CallbackQuery) and event.message else getattr(event, "chat", None)
    if chat and settings.admin_chat_id and chat.id == settings.admin_chat_id:
        return True
    if event.from_user and event.from_user.id in settings.admin_ids:
        return True
    return False


def get_main_menu_markup(t: Callable[..., str], is_admin: bool = False) -> InlineKeyboardMarkup:
    """Construct interactive main menu inline keyboard."""
    buttons = [
        [
            InlineKeyboardButton(text=t("bot.btn_help"), callback_data="menu_help"),
            InlineKeyboardButton(text=t("bot.btn_lang"), callback_data="menu_lang"),
        ],
        [
            InlineKeyboardButton(text=t("bot.btn_clear"), callback_data="menu_clear"),
            InlineKeyboardButton(text=t("bot.btn_id"), callback_data="menu_id"),
        ],
    ]
    if is_admin:
        buttons.append(
            [
                InlineKeyboardButton(text=t("bot.btn_admin"), callback_data="admin_panel"),
                InlineKeyboardButton(text=t("bot.btn_docs"), callback_data="admin_docs"),
            ]
        )
    return InlineKeyboardMarkup(inline_keyboard=buttons)


@router.message(CommandStart())
async def handle_start(
    message: Message,
    settings: Settings,
    t: Callable[..., str],
) -> None:
    user_name = message.from_user.first_name if message.from_user else "User"
    welcome_text = t("bot.welcome", name=user_name)
    is_admin = is_admin_or_admin_chat(message, settings)
    await message.answer(
        welcome_text,
        reply_markup=get_main_menu_markup(t, is_admin=is_admin),
    )


@router.message(Command("help"))
async def handle_help(
    message: Message,
    settings: Settings,
    t: Callable[..., str],
) -> None:
    help_text = t("bot.help")
    is_admin = is_admin_or_admin_chat(message, settings)
    await message.answer(
        help_text,
        reply_markup=get_main_menu_markup(t, is_admin=is_admin),
    )


@router.callback_query(F.data == "menu_main")
async def handle_callback_menu_main(
    callback: CallbackQuery,
    settings: Settings,
    t: Callable[..., str],
) -> None:
    user_name = callback.from_user.first_name if callback.from_user else "User"
    welcome_text = t("bot.welcome", name=user_name)
    is_admin = is_admin_or_admin_chat(callback, settings)
    if callback.message:
        await safe_edit_message(
            callback.message,
            welcome_text,
            reply_markup=get_main_menu_markup(t, is_admin=is_admin),
        )
    await callback.answer()


@router.callback_query(F.data == "menu_help")
async def handle_callback_menu_help(
    callback: CallbackQuery,
    settings: Settings,
    t: Callable[..., str],
) -> None:
    help_text = t("bot.help")
    is_admin = is_admin_or_admin_chat(callback, settings)
    if callback.message:
        await safe_edit_message(
            callback.message,
            help_text,
            reply_markup=get_main_menu_markup(t, is_admin=is_admin),
        )
    await callback.answer()


@router.callback_query(F.data == "menu_lang")
async def handle_callback_menu_lang(
    callback: CallbackQuery,
    t: Callable[..., str],
) -> None:
    keyboard_buttons = [
        [InlineKeyboardButton(text=LANGUAGE_NAMES[code], callback_data=f"lang:{code}")]
        for code in SUPPORTED_LOCALES
    ]
    keyboard_buttons.append(
        [InlineKeyboardButton(text=t("admin.btn_back"), callback_data="menu_main")]
    )
    markup = InlineKeyboardMarkup(inline_keyboard=keyboard_buttons)
    if callback.message:
        await safe_edit_message(callback.message, f"{t('common.language')}:", reply_markup=markup)
    await callback.answer()


@router.callback_query(F.data == "menu_clear")
async def handle_callback_menu_clear(
    callback: CallbackQuery,
    dialog_memory: DialogMemory,
    t: Callable[..., str],
) -> None:
    if callback.from_user:
        await dialog_memory.clear_history(callback.from_user.id)
    cleared_text = t("bot.history_cleared")
    markup = InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text=t("admin.btn_back"), callback_data="menu_main")]
        ]
    )
    if callback.message:
        await safe_edit_message(callback.message, cleared_text, reply_markup=markup)
    await callback.answer(t("bot.history_cleared"))


@router.callback_query(F.data == "menu_id")
async def handle_callback_menu_id(
    callback: CallbackQuery,
    t: Callable[..., str],
) -> None:
    chat_title = callback.message.chat.title if callback.message and callback.message.chat else "Private Chat"
    user_id = callback.from_user.id if callback.from_user else "N/A"
    user_name = callback.from_user.full_name if callback.from_user else "N/A"
    chat_id = callback.message.chat.id if callback.message and callback.message.chat else "N/A"
    text = (
        "🔍 *Telegram Diagnostic Info*:\n"
        f"• *Chat ID*: `{chat_id}`\n"
        f"• *Chat Title*: `{chat_title}`\n"
        f"• *Your User ID*: `{user_id}`\n"
        f"• *Your Name*: `{user_name}`"
    )
    markup = InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text=t("admin.btn_back"), callback_data="menu_main")]
        ]
    )
    if callback.message:
        await safe_edit_message(callback.message, text, parse_mode="Markdown", reply_markup=markup)
    await callback.answer()


@router.message(Command("id"))
@router.message(Command("chatid"))
async def handle_id_command(message: Message) -> None:
    """Diagnostic command to reveal current Chat ID and User ID."""
    chat_title = message.chat.title or "Private Chat"
    user_id = message.from_user.id if message.from_user else "N/A"
    user_name = message.from_user.full_name if message.from_user else "N/A"
    text = (
        "🔍 *Telegram Diagnostic Info*:\n"
        f"• *Chat ID*: `{message.chat.id}`\n"
        f"• *Chat Type*: `{message.chat.type}`\n"
        f"• *Chat Title*: `{chat_title}`\n"
        f"• *Your User ID*: `{user_id}`\n"
        f"• *Your Name*: `{user_name}`"
    )
    await message.answer(text, parse_mode="Markdown")


@router.message(Command("lang"))
async def handle_lang_command(message: Message, t: Callable[..., str]) -> None:
    keyboard_buttons = [
        [InlineKeyboardButton(text=LANGUAGE_NAMES[code], callback_data=f"lang:{code}")]
        for code in SUPPORTED_LOCALES
    ]
    markup = InlineKeyboardMarkup(inline_keyboard=keyboard_buttons)
    await message.answer(f"{t('common.language')}:", reply_markup=markup)


@router.callback_query(F.data.startswith("lang:"))
async def handle_lang_selection(callback: CallbackQuery, t: Callable[..., str]) -> None:
    if not callback.data or not callback.from_user:
        return
    code = callback.data.split(":")[1]
    if set_user_locale(callback.from_user.id, code):
        lang_name = LANGUAGE_NAMES.get(code, code)
        if callback.message:
            await safe_edit_message(callback.message, t("bot.language_changed", lang=lang_name))
    await callback.answer()


@router.message(Command("forget"))
@router.message(Command("clear"))
async def handle_forget(
    message: Message,
    dialog_memory: DialogMemory,
    t: Callable[..., str],
) -> None:
    """Clear conversation history (152-FZ / GDPR Right to be Forgotten)."""
    if not message.from_user:
        return
    await dialog_memory.clear_history(message.from_user.id)
    await message.answer(t("bot.history_cleared"))


@router.message(Command("status"))
async def handle_status(
    message: Message,
    retriever: WikiRetriever,
    settings: Settings,
    t: Callable[..., str],
) -> None:
    if not is_admin_or_admin_chat(message, settings):
        await message.answer(t("bot.access_denied"))
        return

    chunk_count = len(retriever.vector_store.records)
    chat_info = str(settings.admin_chat_id) if settings.admin_chat_id else t("admin.not_configured")
    status_text = (
        f"{t('admin.status_header')}"
        f"{t('admin.status_mode', mode=settings.bot_mode.upper())}"
        f"{t('admin.status_core')}"
        f"{t('admin.status_model', model=settings.gemini_model)}"
        f"{t('admin.status_search')}"
        f"{t('admin.status_chunks', chunks=chunk_count)}"
        f"{t('admin.status_threshold', threshold=settings.rag_similarity_threshold)}"
        f"{t('admin.status_hq', chat_id=chat_info)}"
        f"{t('admin.status_health')}"
    )
    await message.answer(status_text, parse_mode="Markdown")


@router.message(Command("reindex"))
async def handle_reindex(
    message: Message,
    retriever: WikiRetriever,
    settings: Settings,
    t: Callable[..., str],
    audit_store: AuditLogStore | None = None,
) -> None:
    if not is_admin_or_admin_chat(message, settings):
        await message.answer(t("bot.access_denied"))
        return

    status_msg = await message.answer(t("bot.processing"))
    count = await retriever.index_knowledge_base()
    files_count = len({r.source for r in retriever.vector_store.records})

    if audit_store:
        user_mention = f"@{message.from_user.username}" if (message.from_user and message.from_user.username) else str(message.from_user.id if message.from_user else 0)
        await audit_store.log_event(
            user_id=message.from_user.id if message.from_user else 0,
            username=user_mention,
            action="REINDEX",
            chunks_count=count,
            details=f"{files_count} files",
        )

    await status_msg.edit_text(
        t("bot.reindex_success", count=count, files=files_count)
    )
