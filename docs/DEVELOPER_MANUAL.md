# Developer Manual & Playbook
## Universal AI Development Framework

> **Language / Язык:** **English** | [Русский (`DEVELOPER_MANUAL_RU.md`)](./DEVELOPER_MANUAL_RU.md)
> **Terminal Cheat Sheet:** Run `ai-help` (or `ai-help --ru`) from any directory.

A practical, scenario-based reference ("Task -> Command") for everyday engineering with **Google Antigravity**, **Gemini CLI**, **Claude Code**, and **Cursor**.

---

## 1. Quick Cheat Sheet (1-Screen TL;DR)

| Task | Command |
| :--- | :--- |
| Show terminal cheat sheet | `ai-help` (English) / `ai-help --ru` (Russian) / `ai-help --prompts` |
| Scaffold a new blank project | `ai-scaffold --name my_app --target ~/M8_Coding/my_app --profiles python,docker` |
| Scaffold project with custom locales (e.g. EN + AR) | `ai-scaffold --name dubai_app --target ~/M8_Coding/dubai_app --locales en,ar --compliance UAE_PDPL` |
| Scaffold production Telegram RAG bot | `ai-scaffold --name my_bot --target ~/M8_Coding/my_bot --template telegram-rag-bot` |
| Scaffold Google ADK AI agent | `ai-scaffold --name support_agent --target ~/M8_Coding/support_agent --template adk-agent` |
| Upgrade existing project to latest standards | `ai-upgrade --target ~/M8_Coding/my_app` |
| Sync missing translation keys from `en` | `python3 scripts/sync_i18n.py --tag-untranslated` |
| Validate all translation dictionaries | `python3 scripts/validate_i18n.py` |
| Scan for secret leaks, `.env`, RLS, Docker `root` | `python3 scripts/security_check.py` |
| Validate privacy policy & PII log redaction | `python3 scripts/validate_privacy.py` |
| Scan for AppSec / OWASP vulnerabilities (CSV, XSS, SQLi, Prototype Pollution) | `python3 scripts/validate_appsec.py` |
| Check new module pinning & dependency compatibility | `python3 scripts/validate_dependencies.py` |
| Run full project quality orchestrator | `python3 scripts/validate_project.py` |
| Run all Git pre-commit hooks manually | `pre-commit run --all-files` |

### Forgot Everything? Run These 3 Steps
1. Run `ai-help` in your terminal to refresh your memory on commands.
2. Create your project folder with `ai-scaffold --name <name> --target <path>`.
3. Open the folder in your AI IDE and start your task with `/plan` (the agent automatically reads `GEMINI.md`, `CLAUDE.md`, `.cursorrules`, and `.agents/rules/`).

---

## 2. Starting a New Project from Scratch

### Step 1: Choose Technology Profiles (`--profiles`)
Your initial `--profiles` choice is **not permanent** — it simply writes `config/project-profile.json`, and all `standards/*.md` files are always copied. You can add or remove profiles at any time.

| Profile | When to Use | What It Enforces |
| :--- | :--- | :--- |
| `python` | Backend APIs, Telegram bots, AI agents, CLI tools | `standards/PYTHON.md` (FastAPI, Ruff, Mypy, Pytest) + `.py` syntax check |
| `typescript` | Web frontends, admin dashboards, mini-apps | `standards/TYPESCRIPT.md` (React, Vite, ESLint, Prettier, strict TS) |
| `docker` | Any service deployed to a VPS or server (recommended) | `standards/DOCKER.md` (multi-stage, non-root `USER`, healthcheck) |
| `supabase` | PostgreSQL database, auth, user data storage | `standards/SUPABASE.md` + mandatory SQL `ENABLE ROW LEVEL SECURITY` check |
| `n8n` | Business workflow automations and webhook pipelines | `standards/N8N.md` + automated workflow JSON check (`validate_n8n.py`) |
| `adk` | Google ADK autonomous agents (`adk web`, `adk eval`, Agent Engine) | `standards/ADK.md` + `DESIGN_SPEC.md`, `root_agent`, evalsets & model check (`validate_adk.py`) |

**Common presets:**
- **Backend / Bot / AI Agent:** `--profiles python,docker` *(default)*
- **Full-Stack SaaS:** `--profiles python,typescript,docker,supabase`
- **Frontend + Supabase:** `--profiles typescript,supabase,docker`
- **Automations:** `--profiles n8n,docker,supabase`

### Step 2: Choose a Template (`--template`)
- `blank` *(default)* — Clean repository with standards, AI rules, localization structure, quality scripts, pre-commit, and CI workflows.
- `telegram-rag-bot` — Production-ready Wiki-First RAG Telegram bot (`aiogram 3.x`, Google GenAI SDK, voice/video perception, `/admin` panel, SQLite audit log, VPS scripts).
- `adk-agent` — Production-ready Google ADK agent (`DESIGN_SPEC.md`, `app/agent.py` with `root_agent` + PII guardrail callback, `tests/eval/` for `adk eval`, `Dockerfile`, and `Makefile` for `adk web` / Cloud Run / Agent Engine).

### Step 3: Choose Languages & Compliance (`--locales`, `--compliance`)
- Omit `--locales` to use the **7-language baseline**: `en,de,fr,fi,ru,ka,el`.
- Pass `--locales en,ar` (or `--locales en`) to restrict or customize languages. English (`en`) is always included as the mandatory default/fallback, and RTL languages (e.g., `ar`, `he`) are auto-populated in `rtlLocales`.
- Pass `--compliance` with target privacy laws (`EU_GDPR, UK_GDPR, US_CCPA, UAE_PDPL, KSA_PDPL, RU_152FZ, CH_FADP, BR_LGPD, NONE`). Default: `EU_GDPR,UK_GDPR,US_CCPA`. The generator automatically picks the strictest `consentModel`, sets `dataResidency`, enables Global Privacy Control (`Sec-GPC: 1`) for California, and sets the shortest statutory DSAR SLA in `config/privacy-policy.json`.

```bash
# Example: English + Arabic project with UAE PDPL compliance (RTL + MENA auto-configured)
ai-scaffold --name dubai_bot --target ~/M8_Coding/dubai_bot --profiles python,docker --locales en,ar --compliance UAE_PDPL
```

> **Engineering vs. Legal Boundary:** `standards/PRIVACY.md` and `validate_privacy.py` enforce technical Privacy by Design (consent ledger, DSAR export/delete endpoints, GPC signals, PII log redaction, TTL retention). Legal Privacy Notices, vendor DPAs, and DPO filings must still be reviewed by qualified legal counsel.

### Step 4: Publish to GitHub
```bash
cd ~/M8_Coding/dubai_bot
gh repo create dubai_bot --private --source=. --remote=origin --push
```
GitHub Actions (`.github/workflows/quality.yml`, `security.yml`, `tests.yml`) will automatically guard every push and pull request.

---

## 3. Daily Workflow with AI Agents
*(Google Antigravity, Gemini CLI, Claude Code, Cursor)*

Every task follows **7 structured phases**:
`ANALYZE` -> `PLAN` -> `IMPLEMENT` -> `LOCALIZE` -> `VALIDATE` -> `REVIEW` -> `REPORT`

### Copy-Paste Prompt Templates

1. **When you have an idea, but don't know the stack yet (`/grill-me`):**
   > `/grill-me I want to build [brief description of the idea]. Interview me on requirements and help choose the best architecture and profiles for config/project-profile.json.`

2. **Before implementing any feature (`/plan`):**
   > `/plan Add [feature description]. Inspect the existing architecture, check active profiles in config/project-profile.json and i18n-policy.json, list affected files and tests, and propose a step-by-step plan.`

3. **After adding UI strings (`sync_i18n.py` -> translate):**
   > `I added new English strings in locales/en/common.json and ran python3 scripts/sync_i18n.py --tag-untranslated. Please replace all [UNTRANSLATED] placeholders across all configured locales in config/i18n-policy.json with natural translations, then run python3 scripts/validate_i18n.py.`

4. **Pre-commit final audit:**
   > `Run python3 scripts/validate_project.py, run tests (pytest), inspect git diff, and verify compliance with GEMINI.md and active standards/.`

### Gemini CLI Memory Commands
- Inspect loaded standard rules: `/memory show`
- Reload instructions after updating `GEMINI.md`: `/memory reload`

---

## 4. Localization & RTL Support

`config/i18n-policy.json` is the **single source of truth** for `supportedLocales`, `defaultLocale` (`en`), and `rtlLocales`.

### Daily Cycle for Adding New UI Strings
1. Add keys only to `locales/en/*.json`.
2. Propagate keys to all other active locales:
   ```bash
   python3 scripts/sync_i18n.py --tag-untranslated
   ```
3. Replace `[UNTRANSLATED]` entries with natural translations.
4. Verify parity (no missing, extra, or empty keys):
   ```bash
   python3 scripts/validate_i18n.py
   ```

### Changing Languages in an Existing Project
1. Edit `config/i18n-policy.json` (`supportedLocales`, `uiDisplayCodes`, `rtlLocales`) and `config/project-profile.json` (`localization.supported`).
2. Delete unused folders (e.g., `rm -rf locales/{de,fr,fi,ru,ka,el}`).
3. Create missing folders/keys: `python3 scripts/sync_i18n.py --tag-untranslated`, translate them, and verify with `python3 scripts/validate_i18n.py`.

### RTL & BiDi Checklist (Arabic `ar`, Hebrew `he`, etc.)
- Dynamically set `<html dir="rtl" lang="ar">` in web UIs whenever an RTL locale from `rtlLocales` is active.
- Use CSS logical properties (`margin-inline-start`, `padding-inline-end`, or Tailwind `ms-*`, `me-*`, `ps-*`, `pe-*`) instead of physical `left`/`right`.
- Check BiDi rendering for mixed strings containing commands (`/start`) or placeholders (`{name}`).
- Respect multi-form pluralization rules (e.g., Arabic's 6 plural forms).

---

## 5. Google Workspace Integrations (Gmail, Drive, Docs, Sheets, Calendar)

> **Important Deadline — February 1, 2027:** Google enforces that **AI agents and autonomous tools** accessing Google Workspace data MUST route through **Google-managed Workspace MCP servers** or **`gwscli`**, instead of calling Workspace REST APIs directly (`google-api-python-client` / `googleapiclient`). Direct agentic REST calls face throttling to Standard Tier quotas or blocking after this date.

- **What is affected:** Any AI agent reading/writing Gmail, Drive, Docs, Sheets, Slides, Calendar, Chat, or Tasks.
- **What is NOT affected:**
  - Google AI / Gemini API (`google-genai`) — completely separate, unaffected.
  - Deterministic, non-agentic applications without autonomous LLM tool routing — may continue using standard REST APIs.

### Gateway Selection & `gwscli` Setup
- **Remote / Cloud AI Agents (ADK, Antigravity, Gemini CLI, n8n AI nodes):** Use **Google Workspace MCP Servers**.
- **Terminal Agents, Local Scripts, VPS, Docker Containers:** Use **`gwscli`**:
  ```bash
  # Install gwscli (Linux / macOS)
  curl -fsSL https://dl.google.com/workspace-cli/install.sh | bash

  # Or install via npm (Node / Docker)
  npm install -g @googleworkspace/cli

  # Verify & install packaged agent skills
  gwscli version
  gwscli skills install --dir ~/.agents/skills
  ```

### Personal `@gmail.com` vs. Corporate Workspace & Billing
- **Personal `@gmail.com`:** Works with consumer OAuth (`External` + `Testing` app in Google Cloud Console with your email under Test Users; scope explicitly to consumer services like Gmail/Drive/Calendar to avoid `invalid_scope` on enterprise-only scopes).
- **Corporate Workspace:** Subject to IT Admin allowlists, Data Loss Prevention (DLP), Shared Drives, and the Workspace AI Tools Addendum.
- **Usage Tiers (Billing starts April 1, 2027):** Default **Standard Tier** is free (e.g., up to 5,000 MCP requests/day per project per product). High-volume workloads require linking billing for the **Scaled Tier**.
- Always enforce **Human-in-the-Loop (HITL)** confirmation before mutating actions (sending emails, changing file sharing). See [`standards/GOOGLE_WORKSPACE.md`](../standards/GOOGLE_WORKSPACE.md).

---

## 6. Upgrading & Modernizing Projects

### Upgrading Any Downstream Project (`ai-upgrade`)
Run from anywhere when the framework gets new standards, agent rules, or security checks:
```bash
# Preview changes first
ai-upgrade --target ~/M8_Coding/my_app --dry-run

# Apply safe upgrade
ai-upgrade --target ~/M8_Coding/my_app
```

| Updated Automatically (Platform Layer) | Guaranteed Preserved (Application Layer) |
| :--- | :--- |
| `GEMINI.md`, `CLAUDE.md`, `.cursorrules` | `src/` (all business logic) |
| `standards/*`, `.agents/rules/*` | `docs/` (your knowledge base & manuals) |
| `scripts/*` (validators, sync, setup) | `storage/` (SQLite DBs, vectors, uploads) |
| `.github/workflows/*`, `.pre-commit-config.yaml` | `.env*`, `config/*`, `locales/*` |

### Evolving the Framework Itself (`universal-ai-development`)
1. Work on a feature branch (`git checkout -b feat/...`).
2. Run `python3 scripts/validate_project.py` and `pre-commit run --all-files`.
3. Smoke-test scaffolding and upgrading in `/tmp` (`ai-scaffold` + `ai-upgrade`).
4. Commit using Conventional Commits, tag with SemVer (`vX.Y.Z`), and push (`git push origin main --tags`).

---

## 7. Production VPS Deployment (`telegram-rag-bot` Blueprint)

Full operational guide: [`templates/telegram-rag-bot/deploy/VPS_DEPLOYMENT_GUIDE.md`](../templates/telegram-rag-bot/deploy/VPS_DEPLOYMENT_GUIDE.md).

### First-Time Server Setup
1. Provision a clean Ubuntu 22.04/24.04 LTS or Debian 12 VPS and run `deploy/setup-vps.sh` (creates unprivileged `deploy` user UID 1000, configures UFW default-deny firewall, installs Docker & fail2ban).
2. Clone your bot repository into `/opt/smart_bot`, copy `.env.example` to `.env`, and set `TELEGRAM_BOT_TOKEN`, `GEMINI_API_KEY`, `ADMIN_USER_IDS`.
3. Choose topology:
   - **Topology A (Polling — Recommended Default):** Zero open web ports (`docker compose up -d --build`).
   - **Topology B (Webhook via Cloudflare Tunnel):** Uses `deploy/docker-compose.prod.yml` with outbound encrypted tunnel (ports 80/443 remain closed).
4. Enable `deploy/smart_bot.service` in `systemd` for auto-restart on boot.

### Ongoing VPS Maintenance
- **One-command update (preserves UID 1000 volumes):** `./deploy/update.sh`
- **Backup database & knowledge base:** `./deploy/backup.sh`
- **Disaster recovery restore:** `./deploy/restore.sh`

### Payment Integrations (`standards/PAYMENTS.md`)
- **Providers:** Isolate billing behind a `PaymentProvider` adapter. Use **Merchant of Record** (`Paddle` / `Lemon Squeezy`) to offload global VAT/Sales Tax, **Stripe** for direct cards, **Telegram Stars (`XTR`)** for digital goods/AI access inside Telegram bots (fiat gateways are for physical/offline goods only), and **YooKassa / CloudPayments** with 54-FZ `receipt` payloads in Russia.
- **Core Rules:** Zero raw card touch (Hosted Checkout / Elements), integer minor units (`amount_minor: int`), Webhook-First fulfillment with HMAC signature + `payment_events` deduplication, Cloudflare Zero-Trust Tunnel for webhook ingress, and PII anonymization (never row deletion) of `payments` on GDPR erasure.

---

## 8. Troubleshooting (When a Commit Is Blocked)

> **Golden Rule:** NEVER bypass hooks with `git commit --no-verify`. Fix the root cause in seconds using the table below.

| Error Message | Cause | Fix |
| :--- | :--- | :--- |
| `TRANSLATION VALIDATION FAILED` | Missing key, extra key, or empty `""` string in one of `locales/` | Run `python3 scripts/sync_i18n.py --tag-untranslated`, translate `[UNTRANSLATED]` entries, re-run `python3 scripts/validate_i18n.py` |
| `Forbidden environment file '.env' detected` | Attempted to commit a real `.env` file | Unstage it (`git reset HEAD .env`) and ensure `.env` is listed in `.gitignore` |
| `Hardcoded ... signature detected` | API token or private key inside code/config | Remove secret, move to `.env` (read via env vars), and rotate the exposed key if needed |
| `Dockerfile ... does not specify a non-root 'USER'` | Final stage runs as `root` (UID 0) | Add `USER appuser` (UID 1000) in the runtime stage of `Dockerfile` |
| `Table '...' created without 'ENABLE ROW LEVEL SECURITY'` | Supabase SQL migration missing RLS | Add `ALTER TABLE <name> ENABLE ROW LEVEL SECURITY;` and appropriate policies |
| `PRIVACY COMPLIANCE FAILED` | `config/privacy-policy.json` contradicts active laws (e.g., GDPR with `opt-out`) or raw PII logged | Align `config/privacy-policy.json` with `standards/PRIVACY.md`, mask/redact logged PII, re-run `python3 scripts/validate_privacy.py` |
| `APPSEC VULNERABILITIES DETECTED` | Unsafe SQL, XSS/weak CSP, Prototype Pollution, unsanitized CSV writer, `shell=True`, or Zero-Trust CORS/JWT | Follow `standards/SECURITY_APPSEC.md` (parameterize SQL, add `sanitize_csv_cell()`, fix CSP, or annotate intentional exception with `# appsec-ignore: <reason>`) |
| `DEPENDENCY & MODULE COMPATIBILITY FAILED` | Unpinned package, duplicate requirement, deprecated module (`pycrypto`), or `:latest` Docker image | Pin explicit version constraints, deduplicate manifests, migrate deprecated packages, and re-run `python3 scripts/validate_dependencies.py` |
| `ADK VALIDATION FAILED` | Missing `DESIGN_SPEC.md`, missing `root_agent` / `__init__.py` export, broken `eval_config.json`, or wrong ADK tool import | Follow `standards/ADK.md`, ensure `app/__init__.py` imports `agent`, fix evalsets, and re-run `python3 scripts/validate_adk.py` |
| `pre-commit not found` or hook missing | Git hooks not initialized in repo | Run `./scripts/install_hooks.sh` |
| `No module named pytest` | System Python lacks project test packages | Create/activate project `.venv` (`python3 -m venv .venv && source .venv/bin/activate && pip install -r requirements.txt`) |
