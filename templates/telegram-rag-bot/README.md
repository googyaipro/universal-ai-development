# Smart Bot: Autonomous Multimodal AI Telegram Assistant

[![Python](https://img.shields.io/badge/Python-3.12%2B-blue.svg)](https://www.python.org/)
[![aiogram](https://img.shields.io/badge/aiogram-3.x-blueviolet.svg)](https://github.com/aiogram/aiogram)
[![Google GenAI](https://img.shields.io/badge/Google%20GenAI-gemini--3.5--flash--lite-orange.svg)](https://ai.google.dev/)
[![Docker](https://img.shields.io/badge/Docker-Ready-2496ED.svg)](https://www.docker.com/)
[![License](https://img.shields.io/badge/License-Proprietary-red.svg)]()

Production-grade, multimodal Telegram assistant engineered according to the **Universal AI Development Standard**. Powered by **Google GenAI** (`gemini-3.5-flash-lite`), native multimodal speech perception, **Wiki-First RAG** knowledge retrieval, and an interactive **Knowledge Ops** Telegram administration workflow.

---

## Architecture Overview

```mermaid
flowchart TD
    subgraph TelegramClient["Telegram Client / User Interface"]
        UserText["Text Message"]
        UserVoice["Voice Note (.ogg)"]
        UserVideo["Video Note (Circle .mp4)"]
        AdminUpload["Admin Document (.md / .txt)"]
    end

    subgraph BotCore["Smart Bot Core Engine (aiogram 3.x)"]
        Debounce["Debounce Middleware (1.5s)"]
        Throttle["Throttling Middleware (Rate Limit)"]
        I18n["i18n Middleware (6 Locales)"]
        Router["Modular Dispatcher & Routers"]
        AlertService["Alert & Incident Service"]
    end

    subgraph AIService["Google GenAI Service (gemini-3.5-flash-lite)"]
        STT["Deterministic Speech-To-Text (temp=0.0)"]
        Embeddings["Embedding Model (text-embedding-004)"]
        Reasoning["Grounded RAG Reasoning"]
    end

    subgraph RAGContour["Wiki-First Knowledge Store"]
        Docs["Markdown Articles (docs/*.md)"]
        Parser["Sectional Parser (#..####)"]
        VectorDB["Vector Store (Cosine Similarity >= 0.45)"]
    end

    subgraph Storage["Persistent SQLite Storage (storage/)"]
        DialogMemory["Dialog Memory (Sliding Window + TTL)"]
        AuditLog["Audit Trail (knowledge_audit_log)"]
    end

    UserText --> Debounce
    UserVoice --> Throttle
    UserVideo --> Throttle
    AdminUpload --> Router

    Debounce --> Throttle --> I18n --> Router
    Router <--> DialogMemory
    Router <--> AuditLog

    UserVoice --> STT
    UserVideo --> STT
    STT --> Router

    Router --> VectorDB
    Docs --> Parser --> Embeddings --> VectorDB
    VectorDB --> Reasoning
    Reasoning --> Router
    Router --> TelegramClient
    Router --> AlertService --> TelegramClient
```

---

## Key Capabilities

### 1. Wiki-First RAG (Knowledge-Grounded Reasoning)
* **Structural Sectional Chunking**: Unlike naive RAG models that slice text arbitrarily into fixed token windows, our parser ([`src/rag/markdown_parser.py`](src/rag/markdown_parser.py)) breaks documents down by Markdown headings (`#`, `##`, `###`, `####`). Each chunk represents an atomic, complete thought with section titles embedded in the vector representation.
* **Strict Similarity Thresholding**: Cosine similarity cutoff at `0.45` prevents hallucinations when queries fall outside the knowledge base.
* **Source Citations**: Every grounded answer includes clear provenance citations (`📚 Source: <file> - <section>`).

### 2. Native Multimodal Speech-To-Text (Zero FFmpeg / Whisper Overhead)
* Raw audio bytes (`audio/ogg`) and round video notes (`video/mp4`) are streamed directly to `gemini-3.5-flash-lite`.
* **Speech-Only Video Extraction**: Video circles extract exclusively spoken words word-for-word (`temperature=0.0`), rejecting visual scene commentary, facial descriptions, or clothing analysis.
* **Silent Video Guard**: Detects silence without querying RAG or hallucinating phantom answers.

### 3. Knowledge Ops & Interactive Telegram Administration
* **Interactive Control Panel (`/admin`)**: Inline buttons for Wiki management, one-click reindexing, system metrics, upload instructions, and the audit trail.
* **Document Management (`/docs`, `/doc`)**: Browse all stored articles, download raw `.md` files (`📥`), or delete obsolete guides (`🗑`).
* **Drag-and-Drop Knowledge Ingestion**: Drop any `.md` or `.txt` file directly into the designated Admin Group. The bot validates the file against OWASP Path Traversal attacks, stores it under `docs/`, triggers vector reindexing, and logs the operation.
* **SQLite Persistent Audit Trail**: Tracks every `UPLOAD`, `DELETE`, and `REINDEX` event in `storage/audit_log.sqlite3` with timestamps and author details, viewable via `/admin`.

### 4. Enterprise Security & Resilience (DevSecOps)
* **OWASP Path Traversal Protection**: Filename sanitization and strict `is_relative_to(docs_dir)` enforcement.
* **152-FZ / GDPR Compliance**: `/forget` and `/clear` purge all user conversation history immediately.
* **Non-Root Execution**: Docker container runs as unprivileged user `appuser` (UID/GID 1000).
* **Incident Alerting**: Global unhandled exceptions captured by `@dp.error()` are immediately dispatched as structured incident alerts to the Telegram Admin HQ chat.
* **Anti-Flood & Debounce**: Rapid consecutive user messages are accumulated within a 1.5s debounce buffer into a single prompt.

### 5. Multilingual Interface (6 Synchronized Locales)
Full UI internationalization across 6 languages with 100% key parity enforced by automated quality gates:
* 🇬🇧 English (`en` - Default)
* 🇩🇪 Deutsch (`de`)
* 🇫🇷 Français (`fr`)
* 🇫🇮 Suomi (`fi`)
* 🇷🇺 Русский (`ru`)
* 🇬🇪 ქართული (`ka`)

---

## Configuration Reference (`.env`)

| Variable | Type | Default | Description |
|---|---|---|---|
| `BOT_TOKEN` | SecretStr | *Required* | Telegram Bot API token from @BotFather |
| `GEMINI_API_KEY` | SecretStr | *Required* | Google AI Studio Gemini API Key |
| `GEMINI_MODEL` | String | `gemini-3.5-flash-lite` | Multimodal LLM model identifier |
| `GEMINI_EMBEDDING_MODEL` | String | `text-embedding-004` | Embedding model for vector semantic search |
| `ADMIN_CHAT_ID` | Integer | `None` | Telegram Chat ID for Admin HQ Group (alerts & admin ops) |
| `ADMIN_USER_IDS` | String | `""` | Comma-separated list of Telegram User IDs with admin access |
| `BOT_MODE` | String | `polling` | Connection mode: `polling` or `webhook` |
| `WEBHOOK_URL` | String | `""` | Public HTTPS URL for incoming webhook updates |
| `WEBHOOK_SECRET` | SecretStr | `""` | Secret token to authenticate Telegram webhook requests |
| `WEBAPP_HOST` | String | `0.0.0.0` | Internal web server binding host |
| `WEBAPP_PORT` | Integer | `8080` | Internal web server binding port |
| `RAG_DOCS_DIR` | Path | `docs` | Directory containing Markdown knowledge base articles |
| `RAG_SIMILARITY_THRESHOLD` | Float | `0.45` | Minimum cosine similarity score for RAG context retrieval |
| `STORAGE_DIR` | Path | `storage` | Directory for vector index and SQLite databases |
| `MEMORY_TTL_SECONDS` | Integer | `7200` | Sliding window dialog memory TTL (default: 2 hours) |
| `DEBOUNCE_DELAY` | Float | `1.5` | Consecutive text message accumulation timeout (seconds) |
| `RATE_LIMIT_DELAY` | Float | `1.0` | Minimum interval between requests per user (seconds) |
| `DEFAULT_LOCALE` | String | `en` | Default fallback interface language |

---

## Deployment & Running

### Option A: Turnkey One-Command Start (Make / Polling)

Recommended default. Automatically normalizes host volume permissions (UID 1000), builds container, and starts in polling mode:

```bash
# 1. Turnkey start (all-inclusive)
make run

# 2. View streaming logs
make logs

# 3. Halt the service
make stop

# 4. View all automation targets
make help
```

### Option B: Cloudflare Zero-Trust Tunnel (Webhook without Open Ports)

Enables Webhook mode behind Cloudflare Zero-Trust without exposing VPS ports to the public internet:

```bash
# 1. In .env set:
# BOT_MODE=webhook
# WEBHOOK_URL=https://bot.yourdomain.com/webhook
# CLOUDFLARE_TUNNEL_TOKEN=<token_from_cloudflare_dashboard>

# 2. Start bot and tunnel containers
docker compose --profile tunnel up -d --build
```

---

## Development & Quality Assurance

### Pre-Commit Quality Gates
All commits are checked by git pre-commit hooks:
```bash
# Activate pre-commit hooks
./scripts/install_hooks.sh

# Run comprehensive project validation
python3 scripts/validate_project.py

# Run translation key-parity validator across all 6 locales
python3 scripts/validate_i18n.py
```

### Automated Unit Tests
```bash
pytest -v
```

All 20 unit tests cover:
- Admin authorization & Path Traversal sanitization
- Multilingual Admin Panel & i18n rendering
- Alert dispatching & suppression
- SQLite audit trail lifecycle
- Debounce middleware accumulator
- Sliding window dialog memory with TTL
- Unknown slash command interceptor
- Markdown section parser & cosine similarity
- Speech-only video note & silent video handling
- Anti-flood throttling

---

## Disaster Recovery & Backups

To perform a complete state backup or migration to another server, archive two directories:
```bash
# Backup knowledge base and databases
tar -czvf smart_bot_backup_$(date +%Y%m%d).tar.gz docs/ storage/ .env
```

To restore on a new VPS:
```bash
tar -xzvf smart_bot_backup_*.tar.gz
docker compose up -d --build
```
