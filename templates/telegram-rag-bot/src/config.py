"""Application configuration and environment settings."""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path

from pydantic import AliasChoices, Field, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Configuration loaded from environment variables and .env file."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
        populate_by_name=True,
    )

    # Telegram Credentials
    bot_token: SecretStr = Field(
        default=SecretStr("mock_bot_token_for_dry_run_testing_only"),
        validation_alias=AliasChoices("BOT_TOKEN", "TELEGRAM_BOT_TOKEN"),
        description="Telegram Bot API Token",
    )

    # Communication Mode: polling or webhook
    bot_mode: str = Field(
        default="polling",
        validation_alias=AliasChoices("BOT_MODE", "MODE"),
        description="Bot communication mode: 'polling' or 'webhook'",
    )
    webhook_url: str = Field(
        default="",
        validation_alias="WEBHOOK_URL",
        description="Full public webhook URL (e.g. https://bot.domain.com/webhook)",
    )
    webhook_path: str = Field(
        default="/webhook",
        validation_alias="WEBHOOK_PATH",
        description="Path for incoming webhook HTTP requests",
    )
    webhook_secret: SecretStr = Field(
        default=SecretStr(""),
        validation_alias="WEBHOOK_SECRET",
        description="Secret token passed in X-Telegram-Bot-Api-Secret-Token",
    )
    webapp_host: str = Field(
        default="0.0.0.0",
        validation_alias="WEBAPP_HOST",
        description="Local interface host for webhook HTTP server",
    )
    webapp_port: int = Field(
        default=8080,
        validation_alias="WEBAPP_PORT",
        description="Port for webhook HTTP server",
    )

    # Access Control & Security
    admin_chat_id: int | None = Field(
        default=None,
        validation_alias=AliasChoices("ADMIN_CHAT_ID", "ADMIN_HQ_CHAT_ID"),
        description="Telegram Group Chat ID for Admin HQ, doc uploads, and alerts",
    )
    admin_user_ids_raw: str = Field(
        default="",
        validation_alias=AliasChoices("ADMIN_USER_IDS", "ADMIN_IDS"),
        description="Comma-separated Telegram user IDs with administrative permissions",
    )
    rate_limit_delay: float = Field(
        default=1.0,
        validation_alias="RATE_LIMIT_DELAY",
        description="Minimum seconds required between requests per user (anti-flood)",
    )
    max_file_size_bytes: int = Field(
        default=20 * 1024 * 1024,
        validation_alias="MAX_FILE_SIZE_BYTES",
        description="Maximum allowed media download size in bytes (20 MB Bot API limit)",
    )

    # Google Gemini API
    gemini_api_key: SecretStr = Field(
        default=SecretStr("mock_gemini_api_key_for_testing_only"),
        validation_alias=AliasChoices("GEMINI_API_KEY", "GOOGLE_API_KEY"),
        description="Google Gemini API Key",
    )
    gemini_model: str = Field(
        default="gemini-3.5-flash-lite",
        validation_alias=AliasChoices("GEMINI_MODEL", "MODEL", "LLM_MODEL"),
        description="Gemini LLM model name for reasoning & multimodal STT",
    )
    gemini_embedding_model: str = Field(
        default="gemini-embedding-2",
        validation_alias=AliasChoices("GEMINI_EMBEDDING_MODEL", "EMBEDDING_MODEL"),
        description="Embedding model for vector retrieval",
    )
    gemini_stt_model: str = Field(
        default="gemini-3.5-flash-lite",
        validation_alias=AliasChoices("GEMINI_STT_MODEL", "STT_MODEL"),
        description="Gemini model specifically dedicated to speech-to-text multimodal transcription",
    )

    # Bot Tuning & Memory
    debounce_delay: float = Field(
        default=1.5,
        validation_alias="DEBOUNCE_DELAY",
        description="Debounce buffer time in seconds for consecutive messages",
    )
    memory_ttl_seconds: int = Field(
        default=7200,
        validation_alias="MEMORY_TTL_SECONDS",
        description="Sliding window dialog memory TTL in seconds (2 hours default)",
    )
    default_locale: str = Field(
        default="en",
        validation_alias="DEFAULT_LOCALE",
        description="Default interface language",
    )
    rag_similarity_threshold: float = Field(
        default=0.45,
        validation_alias="RAG_SIMILARITY_THRESHOLD",
        description="Minimum cosine similarity required to inject Wiki context into prompt",
    )

    # Directories
    rag_docs_dir: Path = Field(
        default=Path("docs"),
        validation_alias="RAG_DOCS_DIR",
        description="Directory containing Markdown articles for RAG",
    )
    storage_dir: Path = Field(
        default=Path("storage"),
        validation_alias="STORAGE_DIR",
        description="Directory for local database and vector indexes",
    )

    # Cloudflare Tunnel Configuration
    cloudflare_tunnel_token: SecretStr = Field(
        default=SecretStr(""),
        validation_alias="CLOUDFLARE_TUNNEL_TOKEN",
        description="Token for cloudflared tunnel",
    )

    @property
    def admin_ids(self) -> set[int]:
        """Parsed set of admin user IDs."""
        if not self.admin_user_ids_raw.strip():
            return set()
        ids: set[int] = set()
        for item in self.admin_user_ids_raw.split(","):
            cleaned = item.strip()
            if cleaned.isdigit():
                ids.add(int(cleaned))
        return ids


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Return cached application settings singleton."""
    return Settings()
