#!/usr/bin/env bash
# ==============================================================================
# Universal AI Development Framework - Terminal Quick Cheat Sheet (ai-help)
# ==============================================================================
set -euo pipefail

REAL_SCRIPT_PATH="$(readlink -f "${BASH_SOURCE[0]}")"
SCRIPT_DIR="$(cd "$(dirname "${REAL_SCRIPT_PATH}")" && pwd)"
FRAMEWORK_ROOT="$(cd "${SCRIPT_DIR}/.." && pwd)"

MODE="en"

print_usage() {
    cat <<EOF
Usage: $(basename "$0") [OPTIONS]

Displays a 1-screen terminal cheat sheet for the Universal AI Development Framework.

Options:
  --en        Show English cheat sheet (default)
  --ru        Show Russian cheat sheet
  --prompts   Show ready-to-copy AI agent prompt templates (EN & RU)
  -h, --help  Show this help message and exit
EOF
}

while [[ $# -gt 0 ]]; do
    case "$1" in
        --en)
            MODE="en"
            shift
            ;;
        --ru)
            MODE="ru"
            shift
            ;;
        --prompts)
            MODE="prompts"
            shift
            ;;
        -h|--help)
            print_usage
            exit 0
            ;;
        *)
            echo "Error: Unknown argument: $1" >&2
            print_usage
            exit 1
            ;;
    esac
done

print_en() {
    cat <<EOF
================================================================================
  Universal AI Development Framework - Quick Cheat Sheet
================================================================================
1. START A NEW PROJECT
   ai-scaffold --name my_app --target ~/M8_Coding/my_app --profiles python,docker
   ai-scaffold --name dubai_app --target ~/M8_Coding/dubai_app --locales en,ar --compliance UAE_PDPL
   ai-scaffold --name my_bot --target ~/M8_Coding/my_bot --template telegram-rag-bot
   ai-scaffold --name my_agent --target ~/M8_Coding/my_agent --template adk-agent
   (Profiles: python, typescript, docker, supabase, n8n, adk — editable anytime)

2. DAILY WORKFLOW & QUALITY GATES
   python3 scripts/sync_i18n.py --tag-untranslated   # Propagate en keys to locales
   python3 scripts/validate_i18n.py                  # Verify locale parity
   python3 scripts/security_check.py                 # Scan secrets, .env, RLS, Docker
   python3 scripts/validate_privacy.py               # Verify GDPR/CCPA/PDPL/152-FZ
   python3 scripts/validate_appsec.py                # Scan CSV/SQLi/XSS/Proto/Zero-Trust
   python3 scripts/validate_dependencies.py          # Verify modules & version pinning
   python3 scripts/validate_project.py               # Run master quality gate
   pre-commit run --all-files                        # Run all pre-commit hooks

3. UPGRADE EXISTING PROJECTS
   ai-upgrade --target ~/M8_Coding/my_app --dry-run  # Preview standards sync
   ai-upgrade --target ~/M8_Coding/my_app            # Sync standards (keeps src/data)

4. GOOGLE WORKSPACE (GMAIL/DRIVE/SHEETS/CALENDAR) - FEB 1, 2027 MANDATE
   AI agents MUST use Google Workspace MCP servers or 'gwscli' (no direct REST).
   gwscli skills install --dir ~/.agents/skills

5. FULL DEVELOPER MANUALS
   EN: ${FRAMEWORK_ROOT}/docs/DEVELOPER_MANUAL.md
   RU: ${FRAMEWORK_ROOT}/docs/DEVELOPER_MANUAL_RU.md
   Prompts: ai-help --prompts | Russian: ai-help --ru
================================================================================
EOF
}

print_ru() {
    cat <<EOF
================================================================================
  Universal AI Development Framework - Быстрая шпаргалка (RU)
================================================================================
1. СТАРТ НОВОГО ПРОЕКТА
   ai-scaffold --name my_app --target ~/M8_Coding/my_app --profiles python,docker
   ai-scaffold --name dubai_app --target ~/M8_Coding/dubai_app --locales en,ar --compliance UAE_PDPL
   ai-scaffold --name my_bot --target ~/M8_Coding/my_bot --template telegram-rag-bot
   ai-scaffold --name my_agent --target ~/M8_Coding/my_agent --template adk-agent
   (Профили: python, typescript, docker, supabase, n8n, adk — можно менять позже)

2. ЕЖЕДНЕВНАЯ РАБОТА И ПРОВЕРКИ
   python3 scripts/sync_i18n.py --tag-untranslated   # Раскатать ключи из en
   python3 scripts/validate_i18n.py                  # Проверить переводы
   python3 scripts/security_check.py                 # Секреты, .env, RLS, Docker
   python3 scripts/validate_privacy.py               # Приватность (GDPR/CCPA/152-ФЗ)
   python3 scripts/validate_appsec.py                # Уязвимости (CSV/SQLi/XSS/Zero-Trust)
   python3 scripts/validate_dependencies.py          # Новые модули и совместимость
   python3 scripts/validate_project.py               # Главный гейт качества
   pre-commit run --all-files                        # Прогнать pre-commit хуки

3. ОБНОВЛЕНИЕ СТАРЫХ ПРОЕКТОВ
   ai-upgrade --target ~/M8_Coding/my_app --dry-run  # Предпросмотр обновления
   ai-upgrade --target ~/M8_Coding/my_app            # Обновить стандарты (без src/)

4. GOOGLE WORKSPACE (GMAIL/DRIVE/SHEETS/CALENDAR) - ПРАВИЛО 01.02.2027
   AI-агенты обязаны ходить через Workspace MCP-серверы или 'gwscli' (не REST).
   gwscli skills install --dir ~/.agents/skills

5. ПОЛНЫЕ МАНУАЛЫ РАЗРАБОТЧИКА
   RU: ${FRAMEWORK_ROOT}/docs/DEVELOPER_MANUAL_RU.md
   EN: ${FRAMEWORK_ROOT}/docs/DEVELOPER_MANUAL.md
   Промпты для агента: ai-help --prompts | English: ai-help
================================================================================
EOF
}

print_prompts() {
    cat <<EOF
================================================================================
  Ready-to-Copy AI Agent Prompt Templates (EN & RU)
================================================================================
[1] UNDECIDED STACK / ПОДБОР СТЕКА (/grill-me):
  EN: /grill-me I want to build [idea]. Interview me on requirements and help
      choose the best architecture and profiles for config/project-profile.json.
  RU: /grill-me Я хочу сделать [идея]. Задай уточняющие вопросы по требованиям,
      предложи оптимальный стек и настрой config/project-profile.json.

[2] PLAN A FEATURE / ПЛАНИРОВАНИЕ ФИЧИ (/plan):
  EN: /plan Add [feature]. Inspect current architecture, active profiles in
      config/project-profile.json and i18n-policy.json, list files/tests, and plan.
  RU: /plan Нужно добавить [фича]. Проверь архитектуру, config/project-profile.json
      и i18n-policy.json, перечисли файлы и тесты и предложи пошаговый план.

[3] TRANSLATE NEW KEYS / ПЕРЕВОД КЛЮЧЕЙ:
  EN: I ran python3 scripts/sync_i18n.py --tag-untranslated. Replace all
      [UNTRANSLATED] values across all locales in config/i18n-policy.json,
      then run python3 scripts/validate_i18n.py.
  RU: Я запустил python3 scripts/sync_i18n.py --tag-untranslated. Замени все
      [UNTRANSLATED] во всех языках из config/i18n-policy.json на естественный
      перевод и проверь через python3 scripts/validate_i18n.py.

[4] PRE-COMMIT AUDIT / ПРОВЕРКА ПЕРЕД КОММИТОМ:
  EN: Run python3 scripts/validate_project.py, run tests, check git diff, and
      verify compliance with GEMINI.md and active standards/.
  RU: Запусти python3 scripts/validate_project.py, прогони тесты, проверь
      git diff и соответствие GEMINI.md и активным standards/.
================================================================================
EOF
}

case "${MODE}" in
    en) print_en ;;
    ru) print_ru ;;
    prompts) print_prompts ;;
esac
