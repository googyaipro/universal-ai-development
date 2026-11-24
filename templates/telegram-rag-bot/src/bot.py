"""Main entrypoint for smart_bot application supporting Polling and Webhook modes."""

from __future__ import annotations

import argparse
import asyncio
import logging
from pathlib import Path

from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from aiogram.types import BotCommand, BotCommandScopeDefault, ErrorEvent
from aiogram.webhook.aiohttp_server import SimpleRequestHandler, setup_application
from aiohttp import web

from src.config import Settings, get_settings
from src.handlers import admin_docs, commands, media, messages
from src.middlewares.debounce import DebounceMiddleware
from src.middlewares.i18n import I18nMiddleware
from src.middlewares.throttling import ThrottlingMiddleware
from src.rag.retriever import WikiRetriever
from src.services.ai_service import AIService
from src.services.alert_service import send_admin_alert
from src.storage.audit_log import AuditLogStore
from src.storage.dialog_memory import DialogMemory

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger("smart_bot")


async def build_dispatcher(
    settings: Settings,
    ai_service: AIService,
    retriever: WikiRetriever,
    dialog_memory: DialogMemory,
    audit_store: AuditLogStore | None = None,
) -> Dispatcher:
    """Construct and configure the aiogram Dispatcher with middlewares, error handling, and routers."""
    dp = Dispatcher()

    # Pass dependencies into workflow data
    dp["settings"] = settings
    dp["ai_service"] = ai_service
    dp["retriever"] = retriever
    dp["dialog_memory"] = dialog_memory
    if audit_store is not None:
        dp["audit_store"] = audit_store

    # Setup Middlewares (Outer to Inner)
    locales_dir = Path("locales")
    dp.update.outer_middleware(
        I18nMiddleware(locales_dir=locales_dir, default_locale=settings.default_locale)
    )
    dp.message.middleware(ThrottlingMiddleware(rate_limit_delay=settings.rate_limit_delay))
    dp.message.middleware(DebounceMiddleware(delay=settings.debounce_delay))

    # Global Error Alerting Handler
    @dp.error()
    async def global_error_handler(event: ErrorEvent) -> None:
        logger.exception("Global unhandled exception in event:", exc_info=event.exception)
        bot: Bot | None = dp.get("bot")
        if bot and settings.admin_chat_id:
            err_type = type(event.exception).__name__
            err_msg = str(event.exception)[:350]
            chat_info = event.update.message.chat.id if (event.update and event.update.message) else "N/A"
            alert_text = (
                f"• *Exception*: `{err_type}`\n"
                f"• *Details*: `{err_msg}`\n"
                f"• *Chat*: `{chat_info}`"
            )
            await send_admin_alert(bot, settings, "Application Incident", alert_text, level="ERROR")

    # Include Routers (Admin router takes precedence over generic messages)
    dp.include_router(commands.router)
    dp.include_router(admin_docs.router)
    dp.include_router(media.router)
    dp.include_router(messages.router)

    return dp


async def setup_bot_commands(bot: Bot) -> None:
    """Register standard commands in Telegram menu button."""
    commands = [
        BotCommand(command="start", description="🚀 Main menu / Главное меню"),
        BotCommand(command="help", description="ℹ️ Help & capabilities / Справка"),
        BotCommand(command="lang", description="🌐 Language / Выбор языка"),
        BotCommand(command="clear", description="🗑 Clear history / Очистить память"),
        BotCommand(command="forget", description="🗑 Forget history / Забыть контекст"),
        BotCommand(command="id", description="🔍 Diagnostic ID / Мой ID"),
        BotCommand(command="admin", description="🛠 Admin panel / Панель админа"),
        BotCommand(command="docs", description="📚 Wiki articles / База знаний"),
    ]
    try:
        await bot.set_my_commands(commands, scope=BotCommandScopeDefault())
        logger.info("Bot commands registered successfully in Telegram menu button.")
    except Exception as exc:
        logger.warning(f"Failed to register bot commands in Telegram: {exc}")


async def run_polling(bot: Bot, dp: Dispatcher, settings: Settings, indexed_count: int) -> None:
    """Run bot via Telegram Long Polling with startup notification."""
    logger.info("Starting Telegram long polling...")

    # Register bot menu commands in Telegram
    await setup_bot_commands(bot)

    # Notify admin chat about successful startup
    if settings.admin_chat_id:
        startup_text = (
            f"• Mode: `LONG POLLING`\n"
            f"• Model: `{settings.gemini_model}`\n"
            f"• Wiki Chunks Indexed: `{indexed_count}`\n"
            f"• Status: `Online & Ready`"
        )
        await send_admin_alert(bot, settings, "Smart Bot Started", startup_text, level="STARTUP")

    try:
        await dp.start_polling(
            bot,
            drop_pending_updates=True,
            allowed_updates=dp.resolve_used_update_types(),
        )
    finally:
        await bot.session.close()


def run_webhook(bot: Bot, dp: Dispatcher, settings: Settings, indexed_count: int) -> None:
    """Run bot via Telegram Webhook with aiohttp HTTP server."""
    logger.info(
        f"Starting Telegram webhook on {settings.webapp_host}:{settings.webapp_port}{settings.webhook_path}..."
    )

    async def on_startup(bot: Bot) -> None:
        await setup_bot_commands(bot)
        secret = settings.webhook_secret.get_secret_value() or None
        logger.info(f"Registering webhook in Telegram: {settings.webhook_url}")
        await bot.set_webhook(
            url=settings.webhook_url,
            secret_token=secret,
            drop_pending_updates=True,
            allowed_updates=dp.resolve_used_update_types(),
        )
        if settings.admin_chat_id:
            startup_text = (
                f"• Mode: `WEBHOOK`\n"
                f"• Webhook URL: `{settings.webhook_url}`\n"
                f"• Model: `{settings.gemini_model}`\n"
                f"• Wiki Chunks: `{indexed_count}`"
            )
            await send_admin_alert(bot, settings, "Smart Bot Started", startup_text, level="STARTUP")

    async def on_shutdown(bot: Bot) -> None:
        logger.info("Removing webhook from Telegram...")
        if settings.admin_chat_id:
            await send_admin_alert(bot, settings, "Smart Bot Stopping", "Shutdown signal received.", level="WARNING")
        await bot.delete_webhook(drop_pending_updates=False)
        await bot.session.close()

    dp.startup.register(on_startup)
    dp.shutdown.register(on_shutdown)

    app = web.Application()
    webhook_requests_handler = SimpleRequestHandler(
        dispatcher=dp,
        bot=bot,
        secret_token=settings.webhook_secret.get_secret_value() or None,
    )
    webhook_requests_handler.register(app, path=settings.webhook_path)
    setup_application(app, dp, bot=bot)

    web.run_app(app, host=settings.webapp_host, port=settings.webapp_port)


async def main() -> None:
    parser = argparse.ArgumentParser(description="Run Smart Bot service.")
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Validate configuration, index docs, wire components, and exit without polling.",
    )
    args = parser.parse_args()

    settings = get_settings()
    logger.info(
        f"Initializing Smart Bot with model '{settings.gemini_model}' in mode '{settings.bot_mode}'..."
    )

    # Initialize dependencies
    ai_service = AIService(settings=settings)

    vector_storage_file = settings.storage_dir / "vector_index.json"
    retriever = WikiRetriever(
        docs_dir=settings.rag_docs_dir,
        storage_file=vector_storage_file,
        ai_service=ai_service,
    )

    db_path = settings.storage_dir / "dialog_memory.sqlite3"
    dialog_memory = DialogMemory(db_path=db_path, ttl_seconds=settings.memory_ttl_seconds)
    await dialog_memory.init_db()

    audit_db_path = settings.storage_dir / "audit_log.sqlite3"
    audit_store = AuditLogStore(db_path=audit_db_path)
    await audit_store.init_db()

    # Startup knowledge base indexing
    indexed_count = await retriever.index_knowledge_base()
    logger.info(f"Startup indexing complete: {indexed_count} chunks loaded.")

    dp = await build_dispatcher(
        settings=settings,
        ai_service=ai_service,
        retriever=retriever,
        dialog_memory=dialog_memory,
        audit_store=audit_store,
    )

    if args.dry_run:
        logger.info("✅ Dry-run validation successful. All components and knowledge base verified.")
        return

    bot_token = settings.bot_token.get_secret_value()
    bot = Bot(
        token=bot_token,
        default=DefaultBotProperties(parse_mode=ParseMode.HTML),
    )
    dp["bot"] = bot

    if settings.bot_mode.lower() == "webhook":
        run_webhook(bot, dp, settings, indexed_count)
    else:
        await run_polling(bot, dp, settings, indexed_count)


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except (KeyboardInterrupt, SystemExit):
        logger.info("Smart Bot stopped.")
