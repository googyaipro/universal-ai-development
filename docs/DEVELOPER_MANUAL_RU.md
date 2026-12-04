# Мануал разработчика (Developer Playbook)
## Universal AI Development Framework

> **Язык / Language:** [English (`DEVELOPER_MANUAL.md`)](./DEVELOPER_MANUAL.md) | **Русский**
> **Шпаргалка в терминале:** выполните `ai-help --ru` (или `ai-help`) из любой папки.

Практический справочник в формате **«Задача → Команда»** для ежедневной работы с **Google Antigravity**, **Gemini CLI**, **Claude Code** и **Cursor**.

---

## 1. Быстрая шпаргалка (1 экран — TL;DR)

| Задача | Команда |
| :--- | :--- |
| Показать шпаргалку прямо в терминале | `ai-help --ru` (RU) / `ai-help` (EN) / `ai-help --prompts` |
| Создать новый пустой проект | `ai-scaffold --name my_app --target ~/M8_Coding/my_app --profiles python,docker` |
| Создать проект со своими языками (напр. EN + AR) | `ai-scaffold --name dubai_app --target ~/M8_Coding/dubai_app --locales en,ar --compliance UAE_PDPL` |
| Создать готового Telegram RAG-бота | `ai-scaffold --name my_bot --target ~/M8_Coding/my_bot --template telegram-rag-bot` |
| Создать AI-агента на Google ADK | `ai-scaffold --name support_agent --target ~/M8_Coding/support_agent --template adk-agent` |
| Обновить старый проект под новые стандарты | `ai-upgrade --target ~/M8_Coding/my_app` |
| Раскатать недостающие ключи переводов из `en` | `python3 scripts/sync_i18n.py --tag-untranslated` |
| Проверить паритет всех словарей переводов | `python3 scripts/validate_i18n.py` |
| Проверить утечки ключей, `.env`, RLS, Docker `root` | `python3 scripts/security_check.py` |
| Проверить политику приватности и утечки PII в логах | `python3 scripts/validate_privacy.py` |
| Проверить код на уязвимости (CSV, Prototype Pollution, SQLi, XSS, CSP, Zero-Trust) | `python3 scripts/validate_appsec.py` |
| Проверить новые модули, пиннинг версий и совместимость зависимостей | `python3 scripts/validate_dependencies.py` |
| Запустить общую проверку проекта | `python3 scripts/validate_project.py` |
| Прогнать все `pre-commit` хуки вручную | `pre-commit run --all-files` |

### Забыл вообще всё — выполни 3 шага
1. Набери в терминале `ai-help --ru`, чтобы быстро вспомнить команды.
2. Создай папку нового проекта: `ai-scaffold --name <имя> --target <путь>`.
3. Открой папку в AI IDE и начни задачу с `/plan` (агент сам прочитает `GEMINI.md`, `CLAUDE.md`, `.cursorrules` и `.agents/rules/`).

---

## 2. Старт нового проекта с нуля

### Шаг 1. Выбор стека (`--profiles`)
Выбор на старте **не окончательный** — скрипт всё равно копирует все стандарты `standards/*.md`, а `--profiles` лишь записывает список в `config/project-profile.json`. Поменять стек можно в любой момент.

| Профиль | Когда включать | Что проверяет |
| :--- | :--- | :--- |
| `python` | Бэкенд, Telegram-боты, AI-агенты, API, скрипты | `standards/PYTHON.md` (FastAPI, Ruff, Mypy, Pytest) + синтаксис `.py` |
| `typescript` | Веб-интерфейс (сайт, админка, мини-апп) | `standards/TYPESCRIPT.md` (React, Vite, ESLint, Prettier, строгий TS) |
| `docker` | Деплой на VPS / сервер (почти всегда) | `standards/DOCKER.md` (multi-stage, non-root `USER`, healthcheck) |
| `supabase` | БД PostgreSQL, авторизация, хранение данных | `standards/SUPABASE.md` + обязательный `ENABLE ROW LEVEL SECURITY` в SQL |
| `n8n` | Сценарии автоматизации и вебхуки | `standards/N8N.md` + проверка JSON-воркфлоу (`validate_n8n.py`) |
| `adk` | Автономные агенты на Google ADK (`adk web`, `adk eval`, Agent Engine) | `standards/ADK.md` + `DESIGN_SPEC.md`, `root_agent`, evalsets и модели (`validate_adk.py`) |

**Типовые наборы:**
- **Бот / Бэкенд / AI-агент:** `--profiles python,docker` *(по умолчанию)*
- **Веб-приложение (Full-Stack SaaS):** `--profiles python,typescript,docker,supabase`
- **Фронтенд + Supabase:** `--profiles typescript,supabase,docker`
- **Автоматизации:** `--profiles n8n,docker,supabase`

### Шаг 2. Выбор шаблона (`--template`)
- `blank` *(по умолчанию)* — чистый каркас со стандартами, правилами AI, локализацией, валидаторами, `pre-commit` и GitHub Actions.
- `telegram-rag-bot` — готовый боевой Wiki-First RAG бот (`aiogram 3.x`, Google GenAI SDK, голос/видео-кружки, `/admin`-панель, аудит SQLite, скрипты VPS).
- `adk-agent` — готовый Google ADK агент (`DESIGN_SPEC.md`, `app/agent.py` с `root_agent` и PII-фильтром, `tests/eval/` для `adk eval`, `Dockerfile` и `Makefile` для `adk web` / Cloud Run / Agent Engine).

### Шаг 3. Выбор языков и приватности (`--locales`, `--compliance`)
- Без флага `--locales` подключаются **7 базовых языков**: `en,de,fr,fi,ru,ka,el`.
- Передайте `--locales en,ar` (или `--locales en`), чтобы задать свой набор. Английский (`en`) добавляется автоматически как обязательный дефолт/fallback, а RTL-языки (`ar`, `he` и др.) автоматически попадают в `rtlLocales`.
- Передайте `--compliance` с нужными законами о ПДн (`EU_GDPR, UK_GDPR, US_CCPA, UAE_PDPL, KSA_PDPL, RU_152FZ, CH_FADP, BR_LGPD, NONE`). По умолчанию: `EU_GDPR,UK_GDPR,US_CCPA`. Генератор сам выставит самый строгий `consentModel`, регион `dataResidency`, обработку сигнала `Sec-GPC: 1` для США и минимальный срок ответа на запрос пользователя (DSAR) в `config/privacy-policy.json`.

```bash
# Пример: проект на английском и арабском для ОАЭ (RTL + MENA + UAE_PDPL)
ai-scaffold --name dubai_bot --target ~/M8_Coding/dubai_bot --profiles python,docker --locales en,ar --compliance UAE_PDPL
```

> **Граница между кодом и юристами:** [`standards/PRIVACY.md`](../standards/PRIVACY.md) и `validate_privacy.py` обеспечивают технический уровень **Privacy by Design** (журнал согласий `consent_ledger`, эндпоинты экспорта и удаления данных, GPC, маскирование PII в логах и LLM, TTL). Тексты оферт/политик, договоры DPA с провайдерами и назначение DPO обязательно проверяются юристом под конкретный бизнес.

### Шаг 4. Публикация в GitHub
```bash
cd ~/M8_Coding/dubai_bot
gh repo create dubai_bot --private --source=. --remote=origin --push
```
После пуша облачные проверки GitHub Actions (`.github/workflows/quality.yml`, `security.yml`, `tests.yml`) включаются автоматически.

---

## 3. Ежедневная работа с AI-агентом
*(Google Antigravity, Gemini CLI, Claude Code, Cursor)*

Любая задача выполняется по **7 фазам стандарта**:
`ANALYZE` → `PLAN` → `IMPLEMENT` → `LOCALIZE` → `VALIDATE` → `REVIEW` → `REPORT`

### Готовые промпты (копируй и вставляй)

1. **Если стек ещё не ясен (`/grill-me`):**
   > `/grill-me Я хочу сделать [краткое описание идеи]. Задай уточняющие вопросы по требованиям, предложи оптимальный стек и настрой config/project-profile.json.`

2. **Перед разработкой новой фичи (`/plan`):**
   > `/plan Нужно добавить [описание задачи]. Проверь текущую архитектуру, активные профили в config/project-profile.json и i18n-policy.json, перечисли затрагиваемые файлы и тесты, и предложи пошаговый план.`

3. **После добавления новых строк интерфейса (перевод ключей):**
   > `Я добавил новые английские строки в locales/en/common.json и запустил python3 scripts/sync_i18n.py --tag-untranslated. Замени все пометки [UNTRANSLATED] во всех языках из config/i18n-policy.json на естественный перевод и проверь через python3 scripts/validate_i18n.py.`

4. **Финальная проверка перед коммитом:**
   > `Запусти python3 scripts/validate_project.py, прогони тесты (pytest), проверь git diff и убедись, что код соответствует GEMINI.md и активным standards/.`

### Команды памяти в Gemini CLI
- Посмотреть загруженные правила: `/memory show`
- Перезагрузить правила после правки `GEMINI.md`: `/memory reload`

---

## 4. Локализация и RTL-языки (например, арабский)

Единственный источник истины по языкам проекта — файл `config/i18n-policy.json` (`supportedLocales`, `defaultLocale`, `rtlLocales`).

### Как добавлять новые тексты интерфейса
1. Добавьте новые ключи только в `locales/en/*.json`.
2. Автоматически раскатайте структуру по всем остальным языкам проекта:
   ```bash
   python3 scripts/sync_i18n.py --tag-untranslated
   ```
3. Замените строки `[UNTRANSLATED]` на корректный перевод (вручную или через AI-агента).
4. Проверьте отсутствие пропусков и пустых строк:
   ```bash
   python3 scripts/validate_i18n.py
   ```

### Как поменять набор языков в уже существующем проекте
1. Отредактируйте `config/i18n-policy.json` (`supportedLocales`, `uiDisplayCodes`, `rtlLocales`) и `config/project-profile.json` (`localization.supported`).
2. Удалите лишние папки (например, `rm -rf locales/{de,fr,fi,ru,ka,el}`).
3. Создайте недостающие словари командой `python3 scripts/sync_i18n.py --tag-untranslated`, переведите их и проверьте `python3 scripts/validate_i18n.py`.

### Чек-лист RTL и BiDi (арабский `ar`, иврит `he` и др.)
- В веб-интерфейсах динамически выставляйте `<html dir="rtl" lang="ar">`.
- Используйте логические CSS-свойства (`margin-inline-start`, `padding-inline-end` или Tailwind `ms-*`, `me-*`, `ps-*`, `pe-*`) вместо жёстких `left`/`right`.
- Проверяйте корректность смешанного отображения (BiDi), если внутри арабского текста есть латинские команды (`/start`) или переменные (`{name}`).
- Учитывайте правила множественного числа (в арабском 6 форм плюрализации).

---

## 5. Интеграции с Google Workspace (Gmail, Drive, Docs, Sheets, Calendar)

> **Критическая дата — 1 февраля 2027:** Google переводит доступ **AI-агентов** к сервисам Google Workspace (Gmail, Drive, Docs, Sheets, Slides, Calendar, Chat, Tasks) с прямых REST API (`google-api-python-client` / `googleapiclient`) на **Google Workspace MCP-серверы** и **`gwscli`**. После 01.02.2027 прямые запросы агентов к REST API будут урезаны до минимальных квот или заблокированы.

- **Что затрагивает:** любых AI-агентов (на личных `@gmail.com` и корпоративных аккаунтах), которые сами обращаются к Gmail, Drive, Таблицам, Документам или Календарю.
- **Чего НЕ затрагивает:**
  - **Gemini API (`google-genai`)** — это отдельная платформа, работает как прежде.
  - Обычный детерминированный код без AI-агента — может продолжать использовать REST API.

### Какой шлюз выбрать и как поставить `gwscli`
- **Облачные / удалённые агенты (ADK, Antigravity, Gemini CLI, AI-ноды n8n):** используйте **Google Workspace MCP-серверы**.
- **Терминальные агенты, скрипты, VPS и Docker-контейнеры:** используйте **`gwscli`**:
  ```bash
  # Установка gwscli (Linux / macOS)
  curl -fsSL https://dl.google.com/workspace-cli/install.sh | bash

  # Или через npm (для Node / Docker)
  npm install -g @googleworkspace/cli

  # Проверка и установка агентских скиллов
  gwscli version
  gwscli skills install --dir ~/.agents/skills
  ```

### Личный `@gmail.com` vs. корпоративный аккаунт и биллинг
- **Личный `@gmail.com`:** создайте OAuth-приложение в Google Cloud Console (`External`, статус `Testing`, добавьте свой email в `Test users`, запрашивайте только нужные потребительские скоупы вроде `gmail,drive,calendar`).
- **Корпоративный Workspace:** подчиняется политикам администратора, DLP, Shared Drives и Workspace AI Tools Addendum.
- **Тарификация (с 1 апреля 2027):** базовый **Standard Tier** бесплатный (до 5 000 MCP-запросов/день на сервис на проект). Для высоких нагрузок нужен платный **Scaled Tier**.
- Для мутирующих действий (отправка писем, изменение доступа к файлам) обязательно настраивайте **Human-in-the-Loop (HITL)** подтверждение. Подробности: [`standards/GOOGLE_WORKSPACE.md`](../standards/GOOGLE_WORKSPACE.md).

---

## 6. Модернизация и обновления

### Обновление существующего проекта одной командой (`ai-upgrade`)
Когда в центральном фреймворке выходят новые стандарты, правила для AI или проверки безопасности:
```bash
# Предварительный просмотр без изменений
ai-upgrade --target ~/M8_Coding/my_app --dry-run

# Безопасное обновление
ai-upgrade --target ~/M8_Coding/my_app
```

| Обновляется автоматически (Платформа) | Гарантированно не трогается (Ваш проект) |
| :--- | :--- |
| `GEMINI.md`, `CLAUDE.md`, `.cursorrules` | `src/` (весь ваш код и бизнес-логика) |
| `standards/*`, `.agents/rules/*` | `docs/` (база знаний и документация) |
| `scripts/*` (валидаторы, синхронизация) | `storage/` (базы SQLite, векторы, файлы) |
| `.github/workflows/*`, `.pre-commit-config.yaml` | `.env*`, `config/*`, `locales/*` |

### Как безопасно улучшать сам `universal-ai-development`
1. Создайте ветку (`git checkout -b feat/...`).
2. Проверьте ядро: `python3 scripts/validate_project.py` и `pre-commit run --all-files`.
3. Сделайте сухой прогон генерации и апгрейда в `/tmp` (`ai-scaffold` + `ai-upgrade`).
4. Оформите коммит по Conventional Commits, поставьте SemVer-тег (`vX.Y.Z`) и отправьте на GitHub (`git push origin main --tags`).

---

## 7. Деплой в продакшен на VPS (шаблон `telegram-rag-bot`)

Полное руководство: [`templates/telegram-rag-bot/deploy/VPS_DEPLOYMENT_GUIDE.md`](../templates/telegram-rag-bot/deploy/VPS_DEPLOYMENT_GUIDE.md).

### Первый запуск на сервере
1. На чистом VPS (Ubuntu 22.04/24.04 LTS или Debian 12) выполните `deploy/setup-vps.sh` (создаст пользователя `deploy` UID 1000, включит UFW, поставит Docker и fail2ban).
2. Разместите код в `/opt/smart_bot`, скопируйте `.env.example` в `.env`, пропишите `TELEGRAM_BOT_TOKEN`, `GEMINI_API_KEY`, `ADMIN_USER_IDS`.
3. Выберите режим:
   - **Топология A (Polling — рекомендуется):** без открытых веб-портов (`docker compose up -d --build`).
   - **Топология B (Webhook через Cloudflare Tunnel):** `deploy/docker-compose.prod.yml` (порты 80/443 на сервере закрыты).
4. Активируйте `deploy/smart_bot.service` в `systemd` для автозапуска.

### Эксплуатация на сервере
- **Обновление в одну команду (с сохранением прав UID 1000 на тома):** `./deploy/update.sh`
- **Бэкап базы данных и статей:** `./deploy/backup.sh`
- **Восстановление из бэкапа:** `./deploy/restore.sh`

### Платёжные интеграции (`standards/PAYMENTS.md`)
- **Выбор шлюза:** изолируйте оплату через адаптер `PaymentProvider`. Для SaaS с глобальными налогами используйте **Merchant of Record** (`Paddle` / `Lemon Squeezy`) или прямой **Stripe**; для цифровых товаров/AI-подписок в Telegram-ботах — **Telegram Stars (`XTR`)** (фиатные шлюзы только для офлайн-услуг и физических товаров); для РФ — **ЮKassa / CloudPayments** с передачей чека 54-ФЗ в ОФД.
- **Обязательные правила:** никакого приёма номеров карт на сервере (Hosted Checkout / Elements), суммы строго в целых минимальных единицах (`amount_minor: int`), выдача доступа только по проверенному Webhook с `idempotency_key`, приём вебхуков через Cloudflare Zero-Trust Tunnel и анонимизация PII (без удаления строк) в таблице `payments` при GDPR-удалении пользователя.

---

## 8. Troubleshooting (Что делать, если коммит заблокирован)

> **Золотое правило:** НИКОГДА не используйте `git commit --no-verify`. Исправьте причину по таблице ниже за 10 секунд.

| Ошибка | Причина | Решение |
| :--- | :--- | :--- |
| `TRANSLATION VALIDATION FAILED` | Пропущен ключ, есть лишний ключ или пустая строка `""` в `locales/` | Запустите `python3 scripts/sync_i18n.py --tag-untranslated`, переведите `[UNTRANSLATED]`, проверьте `python3 scripts/validate_i18n.py` |
| `Forbidden environment file '.env' detected` | Попытка закоммитить реальный файл `.env` | Уберите из индекса (`git reset HEAD .env`) и проверьте `.gitignore` |
| `Hardcoded ... signature detected` | В коде обнаружен токен или приватный ключ | Вынесите секрет в `.env`, читайте через переменные окружения и при необходимости перевыпустите ключ |
| `Dockerfile ... does not specify a non-root 'USER'` | Контейнер запускается от `root` (UID 0) | Добавьте `USER appuser` (UID 1000) в финальный стейдж `Dockerfile` |
| `Table '...' created without 'ENABLE ROW LEVEL SECURITY'` | В SQL-миграции Supabase не включён RLS | Добавьте `ALTER TABLE <имя> ENABLE ROW LEVEL SECURITY;` и политики доступа |
| `PRIVACY COMPLIANCE FAILED` | `config/privacy-policy.json` противоречит законам (напр. GDPR с `opt-out`) или PII пишется в лог | Приведите `config/privacy-policy.json` к `standards/PRIVACY.md`, замаскируйте PII в логах и проверьте `python3 scripts/validate_privacy.py` |
| `APPSEC VULNERABILITIES DETECTED` | Опасный SQL, XSS/слабый CSP, Prototype Pollution, несанитизированный CSV, `shell=True` или Zero-Trust CORS/JWT | Исправьте по `standards/SECURITY_APPSEC.md` (параметризация SQL, `sanitize_csv_cell()`, строгий CSP или `# appsec-ignore: <причина>`) |
| `DEPENDENCY & MODULE COMPATIBILITY FAILED` | Пакет без версии, дубликат в `requirements.txt`, устаревший модуль (`pycrypto`) или `:latest` в Docker | Зафиксируйте версию, уберите дубликаты, замените устаревший пакет и запустите `python3 scripts/validate_dependencies.py` |
| `ADK VALIDATION FAILED` | Нет `DESIGN_SPEC.md`, отсутствует `root_agent` / экспорт в `__init__.py`, сломан `eval_config.json` или неверный импорт ADK tool | Проверьте по `standards/ADK.md`, добавьте `from . import agent` в `app/__init__.py` и запустите `python3 scripts/validate_adk.py` |
| `pre-commit not found` или хуки не срабатывают | В проекте не активированы Git-хуки | Выполните `./scripts/install_hooks.sh` |
| `No module named pytest` | В системном Python не установлены зависимости проекта | Создайте/активируйте `.venv` (`python3 -m venv .venv && source .venv/bin/activate && pip install -r requirements.txt`) |
