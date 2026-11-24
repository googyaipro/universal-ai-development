# Smart Bot: Автономный мультимодальный AI Telegram-ассистент

[![Python](https://img.shields.io/badge/Python-3.12%2B-blue.svg)](https://www.python.org/)
[![aiogram](https://img.shields.io/badge/aiogram-3.x-blueviolet.svg)](https://github.com/aiogram/aiogram)
[![Google GenAI](https://img.shields.io/badge/Google%20GenAI-gemini--3.5--flash--lite-orange.svg)](https://ai.google.dev/)
[![Docker](https://img.shields.io/badge/Docker-Ready-2496ED.svg)](https://www.docker.com/)

Продакшн-ассистент для Telegram, спроектированный по стандарту **Universal AI Development Standard**. Построен на базе **Google GenAI** (`gemini-3.5-flash-lite`), прямого мультимодального распознавания голосовых и видеосообщений, корпоративного поиска **Wiki-First RAG** и интерактивного рабочего процесса управления знаниями **Knowledge Ops** прямо в Telegram.

---

## Архитектура системы

```mermaid
flowchart TD
    subgraph TelegramClient["Интерфейс Telegram / Клиент"]
        UserText["Текстовое сообщение"]
        UserVoice["Голосовое сообщение (.ogg)"]
        UserVideo["Видеокружок (.mp4)"]
        AdminUpload["Загрузка документа админом (.md / .txt)"]
    end

    subgraph BotCore["Ядро бота (aiogram 3.x)"]
        Debounce["Debounce Middleware (1.5с)"]
        Throttle["Throttling Middleware (Защита от спама)"]
        I18n["i18n Middleware (6 локалей)"]
        Router["Модульный диспетчер и роутеры"]
        AlertService["Служба алертов и инцидентов"]
    end

    subgraph AIService["Сервис Google GenAI (gemini-3.5-flash-lite)"]
        STT["Детерминированный STT (temp=0.0)"]
        Embeddings["Модель эмбеддингов (text-embedding-004)"]
        Reasoning["Обоснованные ответы по RAG"]
    end

    subgraph RAGContour["Хранилище знаний Wiki-First"]
        Docs["Статьи в Markdown (docs/*.md)"]
        Parser["Секционный парсер заголовков (#..####)"]
        VectorDB["Векторное хранилище (Сходство >= 0.45)"]
    end

    subgraph Storage["Персистентное хранилище SQLite (storage/)"]
        DialogMemory["Память диалогов (Скользящее окно + TTL)"]
        AuditLog["Аудит-лог (knowledge_audit_log)"]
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

## Ключевые возможности

### 1. Wiki-First RAG (Обоснованные ответы с нулевой погрешностью)
* **Структурный парсер Markdown:** В отличие от наивных RAG-моделей, нарезающих текст случайными окнами токенов, наш парсер разбивает документы строго по иерархии заголовков Markdown (`#`, `##`, `###`, `####`). Каждый фрагмент представляет собой законченную мысль с встроенным контекстом родительских разделов.
* **Строгий порог отсечения (Cosine Similarity $\ge 0.45$):** Исключает галлюцинации, когда вопрос пользователя выходит за рамки корпоративной базы знаний.
* **Ссылки на первоисточник:** Каждый ответ сопровождается явным указанием источника (`📚 Источник: <файл> - <раздел>`).

### 2. Нативный мультимодальный STT (Без накладных расходов FFmpeg / Whisper)
* Сырые аудиобайты (`audio/ogg`) и видеокружки (`video/mp4`) отправляются напрямую в потоковый инференс `gemini-3.5-flash-lite`.
* **Извлечение только речи:** Из видеосообщений извлекается строго произнесённый текст (`temperature=0.0`), игнорируя визуальный шум (одежду, фон, мимику).
* **Silent Video Guard:** Автоматически распознаёт беззвучные видео без отправки холостых запросов в RAG.

### 3. Knowledge Ops и администрирование прямо в Telegram
* **Интерактивная панель (`/admin`):** Управление базой знаний, переиндексация в 1 клик, метрики системы и журнал аудита.
* **Менеджер документов (`/docs`, `/doc`):** Просмотр структуры статей, скачивание исходных `.md` файлов (`📥`) и удаление устаревших инструкций (`🗑`).
* **Загрузка перетаскиванием (Drag-and-Drop):** Администратор отправляет любой `.md` или `.txt` файл в служебную группу. Бот валидирует файл, сохраняет в `docs/`, автоматически перестраивает векторный индекс и пишет лог.
* **Персистентный журнал аудита (SQLite):** Фиксация событий `UPLOAD`, `DELETE`, `REINDEX` с метками времени и ID администратора.

### 4. Корпоративная безопасность и DevSecOps
* **Защита от OWASP Path Traversal:** Санитизация путей и строгая проверка `is_relative_to(docs_dir)`.
* **Соответствие 152-ФЗ / GDPR:** Команды `/forget` и `/clear` удаляют историю общения пользователя из базы данных.
* **Непривилегированный пользователь:** Контейнер Docker работает от пользователя `appuser` (UID/GID 1000).
* **Мгновенные алерты об инцидентах:** Все необработанные исключения (`@dp.error()`) форматируются и отправляются в закрытую группу разработчиков в Telegram.
* **Антифлуд и Debounce:** Серия сообщений пользователя в течение 1.5 сек объединяется в один целостный запрос.

### 5. Мультиязычный интерфейс (6 синхронизированных локалей)
Полная поддержка интерфейса на 6 языках со 100% паритетом ключей:
* 🇬🇧 English (`en` — по умолчанию)
* 🇩🇪 Deutsch (`de`)
* 🇫🇷 Français (`fr`)
* 🇫🇮 Suomi (`fi`)
* 🇷🇺 Русский (`ru`)
* 🇬🇪 ქართული (`ka`)

---

## Конфигурация окружения (`.env`)

| Переменная | Тип | Описание |
|---|---|---|
| `BOT_TOKEN` | SecretStr | Токен бота от @BotFather |
| `GEMINI_API_KEY` | SecretStr | API-ключ Google AI Studio |
| `GEMINI_MODEL` | String | Модель LLM (`gemini-3.5-flash-lite`) |
| `GEMINI_EMBEDDING_MODEL` | String | Модель эмбеддингов (`text-embedding-004`) |
| `ADMIN_CHAT_ID` | Integer | ID админ-группы Telegram для алертов и управления |
| `ADMIN_USER_IDS` | String | Список Telegram ID администраторов через запятую |
| `BOT_MODE` | String | Режим работы: `polling` или `webhook` |
| `RAG_DOCS_DIR` | Path | Директория со статьями базы знаний Markdown (`docs`) |
| `RAG_SIMILARITY_THRESHOLD` | Float | Минимальный порог косинусного сходства (`0.45`) |
| `MEMORY_TTL_SECONDS` | Integer | Время жизни контекста диалога (по умолчанию 7200 сек = 2 часа) |
| `DEBOUNCE_DELAY` | Float | Задержка склейки серии сообщений (`1.5` сек) |
| `RATE_LIMIT_DELAY` | Float | Минимальный интервал между запросами (`1.0` сек) |

---

## Развёртывание и запуск

### Вариант А: Быстрый запуск в 1 команду (Make / Polling)
Рекомендуемый производственный режим. Автоматически нормализует права доступа к БД (UID 1000), собирает образ, запускает сервис и проверяет статус:

```bash
# 1. Запустить проект (всё включено)
make run

# 2. Просмотр логов в реальном времени
make logs

# 3. Остановка сервиса
make stop
```

Посмотреть все доступные команды автоматизации:
```bash
make help
```

### Вариант Б: Режим Webhook через Cloudflare Zero-Trust Tunnel
Позволяет работать в режиме Webhook без проброса открытых портов в интернет:

```bash
docker compose --profile tunnel up -d --build
```

---

## Тестирование и контроль качества

Все 20 автоматических модульных тестов запускаются через `pytest`:
```bash
pytest -v
```

Тесты покрывают:
* Авторизацию админов и защиту от Path Traversal;
* Рендеринг мультиязычной админ-панели и паритет i18n ключей;
* Отправку и подавление алертов;
* Жизненный цикл SQLite аудит-лога;
* Работу Debounce Middleware;
* Скользящее окно памяти диалога с TTL;
* Секционный парсинг Markdown и векторное сходство;
* Обработку видеокружков и беззвучных видео;
* Защиту от спама (Throttling).

---

## Резервное копирование и Disaster Recovery

Для создания полного бэкапа состояния проекта достаточно заархивировать две папки:
```bash
tar -czvf smart_bot_backup_$(date +%Y%m%d).tar.gz docs/ storage/ .env
```

Восстановление на новом сервере:
```bash
tar -xzvf smart_bot_backup_*.tar.gz
docker compose up -d --build
```
