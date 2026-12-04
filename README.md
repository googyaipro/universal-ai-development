# Universal AI Development Framework

> **One Codebase · One Technical Language · Configurable Multilingual UI (Default: EN) · Automated Quality Control**
> Unified engineering standard and quality gates for **Gemini CLI** and **Google Antigravity**.
>
> **Developer Playbook & Cheat Sheet:** [English (`docs/DEVELOPER_MANUAL.md`)](docs/DEVELOPER_MANUAL.md) · [Русский (`docs/DEVELOPER_MANUAL_RU.md`)](docs/DEVELOPER_MANUAL_RU.md) · Terminal: `ai-help` / `ai-help --ru`

---

## 1. Overview & Core Philosophy

The fundamental principle of this framework:
> **An autonomous AI agent can independently write, modify, and refactor code, but cannot silently bypass or weaken quality, security, and localization standards.**

The framework operates through **Three Concentric Levels of Control**:

```
+-------------------------------------------------------------------------+
| Level 1: AI Agent Rules                                                 |
| GEMINI.md · .agents/rules/* · standards/* · config/project-profile.json  |
+-------------------------------------------------------------------------+
                                    │
                                    ▼
+-------------------------------------------------------------------------+
| Level 2: Automated Code Validation                                      |
| scripts/validate_i18n.py · scripts/security_check.py                    |
| scripts/validate_n8n.py  · scripts/validate_project.py                  |
+-------------------------------------------------------------------------+
                                    │
                                    ▼
+-------------------------------------------------------------------------+
| Level 3: Git & CI Protection                                            |
| Local Git Pre-Commit Hooks · Remote GitHub Actions (Quality/Security/CI)|
+-------------------------------------------------------------------------+
```

---

## 2. Supported Technology Profiles

Governed dynamically by `config/project-profile.json`:

### Profile A: Full Stack Development
- **Backend**: Python 3.12+, FastAPI, Pydantic v2, Ruff, Mypy strict, Pytest.
- **Frontend**: TypeScript, React, Vite, ESLint, Prettier.
- **Localization**: Centralized i18n dictionary system with 7 supported languages.

### Profile B: Automation & AI Infrastructure
- **Containers**: Docker, Docker Compose, unprivileged users, minimal base images, Hadolint.
- **Automation**: n8n workflows with credential isolation and English node naming.
- **Database**: Supabase, PostgreSQL, numbered migrations, mandatory Row Level Security (RLS).
- **AI Integrations**: Google GenAI SDK (`gemini-3.8-flash`, `gemini-4-argon`), MCP tools, Google Workspace MCP & `gwscli`.

---

## 3. Multilingual Policy (Config-Driven; Default: 7 Locales)

`config/i18n-policy.json` is the **single source of truth** for active project locales (`supportedLocales`, `defaultLocale`, `rtlLocales`). By default, new projects include 7 baseline locales (customizable per project via `ai-scaffold --locales`, with automatic RTL detection in `rtlLocales` for languages like Arabic `ar` or Hebrew `he`). English (`en`) is always the mandatory default and fallback:

| Language | Directory / BCP 47 Code | UI Display Code | Default |
| :--- | :--- | :--- | :--- |
| **English** | `en` | `EN` | **YES** |
| **German** | `de` | `DE` | NO |
| **French** | `fr` | `FR` | NO |
| **Finnish** | `fi` | `FI` | NO |
| **Russian** | `ru` | `RU` | NO |
| **Georgian** | `ka` | `GE` | NO |
| **Greek** | `el` | `EL` | NO |

> **Note on Georgian & Greek**: In technical directory paths and JSON configurations, standard BCP 47 codes (`ka` and `el`) are used. For user interfaces, the display tags `GE` and `EL` are utilized.

---

## 4. Repository Structure

```
universal-ai-development/
│
├── GEMINI.md                    # Master AI standard (Gemini CLI & Antigravity)
├── CLAUDE.md                    # Claude Code AI standard directive
├── .cursorrules                 # Cursor AI agent rules
├── README.md                    # Framework documentation
├── CONTRIBUTING.md              # Contribution guidelines
├── .pre-commit-config.yaml      # Git pre-commit configuration
│
├── .agents/
│   └── rules/
│       ├── development.md       # Antigravity development lifecycle rule
│       ├── security.md          # Zero-Trust & DevSecOps rule
│       └── localization.md      # Multilingual parity rule
│
├── .gemini/
│   └── settings.json            # Gemini CLI settings
│
├── standards/
│   ├── GLOBAL.md                # Core philosophy & Definition of Done
│   ├── PYTHON.md                # Python, FastAPI, Ruff, Mypy standards
│   ├── TYPESCRIPT.md            # TypeScript, React, ESLint standards
│   ├── DOCKER.md                # Docker, Compose & Container hardening
│   ├── N8N.md                   # n8n workflow standards & idempotency
│   ├── SUPABASE.md              # PostgreSQL migrations & RLS policies
│   ├── GIT.md                   # Conventional Commits & branching
│   ├── GOOGLE_WORKSPACE.md      # Google Workspace MCP & gwscli standard
│   ├── PRIVACY.md               # Multi-jurisdictional Privacy by Design
│   ├── PAYMENTS.md              # Payment processing, PCI-DSS SAQ A & webhooks
│   ├── SECURITY_APPSEC.md       # AppSec, OWASP, Zero-Trust & supply-chain
│   └── ADK.md                   # Google ADK agents, callbacks, adk eval & deploy
│
├── config/
│   ├── i18n-policy.json         # Localization policy configuration
│   ├── privacy-policy.json      # Data privacy & jurisdiction policy
│   └── project-profile.json     # Active technology profile selector
│
├── docs/
│   ├── DEVELOPER_MANUAL.md      # Scenario-based Developer Playbook (EN)
│   └── DEVELOPER_MANUAL_RU.md   # Scenario-based Developer Playbook (RU)
│
├── locales/                     # Centralized localization dictionaries
│   ├── en/                      # English (Default)
│   ├── de/                      # German
│   ├── fr/                      # French
│   ├── fi/                      # Finnish
│   ├── ru/                      # Russian
│   ├── ka/                      # Georgian (UI tag: GE)
│   └── el/                      # Greek (UI tag: EL)
│
├── scripts/
│   ├── install_hooks.sh         # One-step Git & pre-commit setup script
│   ├── create_new_project.sh    # Project scaffolder CLI (ai-scaffold)
│   ├── upgrade_project.sh       # Downstream project upgrader (ai-upgrade)
│   ├── ai_help.sh               # Terminal 1-screen cheat sheet (ai-help)
│   ├── sync_i18n.py             # Locale key synchronization helper
│   ├── validate_i18n.py         # Locale key consistency validator (English default)
│   ├── validate_privacy.py      # Privacy policy & PII log redaction validator
│   ├── validate_appsec.py       # AppSec & OWASP vulnerability SAST scanner
│   ├── validate_dependencies.py # Module pinning & dependency compatibility gate
│   ├── validate_adk.py          # Google ADK architecture & eval validator
│   ├── security_check.py        # Secret leak & TLS/RLS/Docker vulnerability scanner
│   ├── validate_n8n.py          # n8n workflow JSON validator
│   └── validate_project.py      # Master project profile orchestrator
│
├── .github/
│   └── workflows/
│       ├── quality.yml          # Pre-commit & i18n CI gate
│       ├── security.yml         # Security & secret scan CI gate
│       └── tests.yml            # Automated test runner CI
│
└── templates/
    ├── fullstack/               # FastAPI + React scaffolding
    ├── automation/              # n8n + Docker + Supabase scaffolding
    └── ai-agent/                # Google ADK agent blueprint (--template adk-agent)
```

---

## 5. Project Scaffolder & Production Blueprints

The framework includes a standalone CLI generator ([`scripts/create_new_project.sh`](scripts/create_new_project.sh), aliased as `ai-scaffold`) and continuous upgrader ([`scripts/upgrade_project.sh`](scripts/upgrade_project.sh), aliased as `ai-upgrade`) to scaffold and synchronize repositories in seconds:

### Global CLI Installation
```bash
# Link commands into ~/.local/bin (already in PATH)
ln -sf $(pwd)/scripts/create_new_project.sh ~/.local/bin/ai-scaffold
ln -sf $(pwd)/scripts/upgrade_project.sh ~/.local/bin/ai-upgrade
ln -sf $(pwd)/scripts/ai_help.sh ~/.local/bin/ai-help
```

### Blank Project (Standard Quality Gates Only)
```bash
ai-scaffold \
  --name my_new_app \
  --target /path/to/my_new_app \
  --profiles python,docker
```

### Custom Locales, RTL & Privacy Compliance (e.g. EN + AR + UAE PDPL)
```bash
ai-scaffold \
  --name dubai_bot \
  --target /path/to/dubai_bot \
  --profiles python,docker \
  --locales en,ar \
  --compliance UAE_PDPL
```

### Production Blueprint: `telegram-rag-bot` (Golden Reference)
Scaffolds a complete, battle-tested multimodal AI assistant with Wiki-First RAG, native voice & video speech perception, interactive `/admin` control panel, and SQLite audit logging:
```bash
ai-scaffold \
  --name auto_dealership_bot \
  --target /home/ingvar/clients/auto_dealership_bot \
  --template telegram-rag-bot
```

### Google ADK Blueprint: `adk-agent`
Scaffolds a standardized Google Agent Development Kit (`google-adk`) project with `DESIGN_SPEC.md`, PII guardrail callbacks, `adk eval` evaluation harness, multi-stage `Dockerfile` (Cloud Run / VPS), and Vertex AI Agent Engine support:
```bash
ai-scaffold \
  --name support_agent \
  --target /home/ingvar/projects/support_agent \
  --profiles python,adk,docker \
  --template adk-agent
```

### Downstream Project Modernization & Upgrade
Safely synchronizes downstream repositories to the latest framework standards, AI agent rules, and quality gates without touching business logic (`src/`), docs, or database state:
```bash
ai-upgrade --target /path/to/my_app
# Or via scaffolder:
ai-scaffold --upgrade --target /path/to/my_app
```

The generated project comes with:
- Full `aiogram 3.x` async core and Google GenAI SDK integration (`gemini-3.5-flash-lite`);
- Section-based Markdown chunker and vector retrieval store;
- Interactive Telegram `/admin` dashboard and `/docs` article management;
- Persistent SQLite audit logging (`knowledge_audit_log`);
- Synchronized translations across all 7 locales (English as default);
- Complete test suite (`pytest`) passing out of the box;
- Hardened multi-stage `Dockerfile` and `docker-compose.yml` (Polling & Cloudflare Tunnel profiles).

---

## 6. Quick Start & Activation

### 1. Run Setup Script
```bash
./scripts/install_hooks.sh
```
This script:
1. Initializes a Git repository on `main` (if not already initialized).
2. Verifies `pre-commit` installation.
3. Installs Git pre-commit hooks.
4. Executes the validation suite across active profiles.

### 2. Manual Verification
You can execute individual or master validation suites at any time:
```bash
# Validate translation consistency across all 7 locales (English default)
python3 scripts/validate_i18n.py

# Scan for secret leaks and security anti-patterns
python3 scripts/security_check.py

# Validate exported n8n workflows
python3 scripts/validate_n8n.py

# Master validation orchestrator (reads project-profile.json)
python3 scripts/validate_project.py

# Run all pre-commit hooks manually
pre-commit run --all-files
```

---

## 7. Gemini CLI & Google Antigravity Integration

### Gemini CLI
- `GEMINI.md` is loaded automatically from the repository root.
- Inspect loaded instructions:
  ```bash
  /memory show
  ```
- Reload instructions after updates:
  ```bash
  /memory reload
  ```

### Google Antigravity
- Antigravity detects `GEMINI.md` alongside specialized workspace rules in `.agents/rules/`.
- Technology standards in `standards/` are indexed and referenced dynamically according to `config/project-profile.json`.

---

## 8. Living Standard & Blueprint Evolution

The framework operates on a **Living Standard** methodology:
- **Baseline Anchoring**: Production-ready milestones are anchored via Semantic Git Tags (e.g., `v1.0.0`), guaranteeing reproducible states for deployments and project generators.
- **Continuous Evolution**: The standard is designed to evolve iteratively — absorbing model advancements (such as Google GenAI SDK updates), performance optimizations, and operational real-world feedback.
- **Guaranteed Stability**: All modifications to blueprints and core templates must pass the full 3-level quality control gate without breaking generator workflows or existing deployments.

---

## 9. License
Internal Development Standard. Maintained for production-grade autonomous AI engineering.
