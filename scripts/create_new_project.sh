#!/usr/bin/bash
# ==============================================================================
# Universal AI Development Framework - Project Scaffolder & Blueprint Generator
# ==============================================================================
# Usage:
#   ./scripts/create_new_project.sh --name my_app --target /path/to/my_app --profiles python,docker --template telegram-rag-bot
# ==============================================================================

set -euo pipefail

REAL_SCRIPT_PATH="$(readlink -f "${BASH_SOURCE[0]}")"
SCRIPT_DIR="$(cd "$(dirname "${REAL_SCRIPT_PATH}")" && pwd)"
TEMPLATE_ROOT="$(cd "${SCRIPT_DIR}/.." && pwd)"

PROJECT_NAME=""
TARGET_DIR=""
PROFILES="python,docker"
TEMPLATE="blank"
IS_UPGRADE=false

print_usage() {
    cat <<EOF
Usage: $(basename "$0") [OPTIONS]

Options:
  -n, --name NAME       Project name (required for scaffolding)
  -t, --target PATH     Target project directory (required)
  -p, --profiles LIST   Comma-separated active profiles (default: python,docker)
                        Available: python, typescript, docker, n8n, supabase
  -m, --template NAME   Production blueprint preset (default: blank)
                        Available: blank, telegram-rag-bot
  -u, --upgrade         Upgrade an existing project to latest standards
  -h, --help            Show this help message and exit

Examples:
  # Scaffold standard blank project
  $(basename "$0") --name my_project --target /path/to/my_project --profiles python,docker

  # Scaffold full production-ready Wiki-first RAG Telegram bot
  $(basename "$0") --name clinic_bot --target /path/to/clinic_bot --template telegram-rag-bot

  # Upgrade existing project to latest framework standards
  $(basename "$0") --upgrade --target /path/to/existing_project
EOF
}

# Parse CLI options
while [[ $# -gt 0 ]]; do
    case "$1" in
        -n|--name)
            PROJECT_NAME="$2"
            shift 2
            ;;
        -t|--target)
            TARGET_DIR="$2"
            shift 2
            ;;
        -p|--profiles)
            PROFILES="$2"
            shift 2
            ;;
        -m|--template)
            TEMPLATE="$2"
            shift 2
            ;;
        -u|--upgrade)
            IS_UPGRADE=true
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

if [[ "${IS_UPGRADE}" = true ]]; then
    if [[ -z "${TARGET_DIR}" ]]; then
        echo "Error: --target PATH is required for upgrade." >&2
        print_usage
        exit 1
    fi
    exec "${SCRIPT_DIR}/upgrade_project.sh" --target "${TARGET_DIR}"
fi

if [[ -z "${PROJECT_NAME}" || -z "${TARGET_DIR}" ]]; then
    echo "Error: Both --name and --target arguments are required." >&2
    print_usage
    exit 1
fi

echo "================================================================="
echo "  Universal AI Development Framework - Scaffolding Project       "
echo "================================================================="
echo "▶ Project Name: ${PROJECT_NAME}"
echo "▶ Target Path:  ${TARGET_DIR}"
echo "▶ Profiles:     ${PROFILES}"
echo "▶ Template:     ${TEMPLATE}"
echo "-----------------------------------------------------------------"

# Create target directory
mkdir -p "${TARGET_DIR}"
TARGET_DIR="$(cd "${TARGET_DIR}" && pwd)"

echo "▶ Copying standard core files..."
# Copy root configurations
cp "${TEMPLATE_ROOT}/GEMINI.md" "${TARGET_DIR}/"
cp "${TEMPLATE_ROOT}/CLAUDE.md" "${TARGET_DIR}/"
cp "${TEMPLATE_ROOT}/.cursorrules" "${TARGET_DIR}/"
cp "${TEMPLATE_ROOT}/CONTRIBUTING.md" "${TARGET_DIR}/"
cp "${TEMPLATE_ROOT}/.gitignore" "${TARGET_DIR}/"
cp "${TEMPLATE_ROOT}/.pre-commit-config.yaml" "${TARGET_DIR}/"

# Copy directories
mkdir -p "${TARGET_DIR}/.agents" "${TARGET_DIR}/.gemini" "${TARGET_DIR}/standards" "${TARGET_DIR}/config" "${TARGET_DIR}/scripts" "${TARGET_DIR}/locales" "${TARGET_DIR}/.github"

cp -r "${TEMPLATE_ROOT}/.agents/." "${TARGET_DIR}/.agents/"
cp -r "${TEMPLATE_ROOT}/.gemini/." "${TARGET_DIR}/.gemini/"
cp -r "${TEMPLATE_ROOT}/standards/." "${TARGET_DIR}/standards/"
cp -r "${TEMPLATE_ROOT}/locales/." "${TARGET_DIR}/locales/"
cp -r "${TEMPLATE_ROOT}/scripts/." "${TARGET_DIR}/scripts/"
cp -r "${TEMPLATE_ROOT}/.github/." "${TARGET_DIR}/.github/"
cp "${TEMPLATE_ROOT}/config/i18n-policy.json" "${TARGET_DIR}/config/"

# Build custom project-profile.json
echo "▶ Configuring project-profile.json..."
IFS=',' read -r -a PROFILE_ARRAY <<< "${PROFILES}"
JSON_PROFILES="["
FIRST=true
for p in "${PROFILE_ARRAY[@]}"; do
    clean_p="$(echo "$p" | xargs)"
    if [ "$FIRST" = true ]; then
        JSON_PROFILES="${JSON_PROFILES}\"${clean_p}\""
        FIRST=false
    else
        JSON_PROFILES="${JSON_PROFILES}, \"${clean_p}\""
    fi
done
JSON_PROFILES="${JSON_PROFILES}]"

cat <<EOF > "${TARGET_DIR}/config/project-profile.json"
{
  "\$schema": "https://json-schema.org/draft/2020-12/schema",
  "project": "${PROJECT_NAME}",
  "profiles": ${JSON_PROFILES},
  "localization": {
    "enabled": true,
    "default": "en",
    "supported": [
      "en",
      "de",
      "fr",
      "fi",
      "ru",
      "ka",
      "el"
    ],
    "policyFile": "config/i18n-policy.json"
  },
  "quality": {
    "pre_commit": true,
    "tests_required": true,
    "security_checks": true
  }
}
EOF

# Handle Blueprint Templates
if [[ "${TEMPLATE}" == "telegram-rag-bot" ]]; then
    TEMPLATE_SRC="${TEMPLATE_ROOT}/templates/telegram-rag-bot"
    if [[ ! -d "${TEMPLATE_SRC}" ]]; then
        echo "Error: Template '${TEMPLATE}' not found at ${TEMPLATE_SRC}" >&2
        exit 1
    fi

    echo "▶ Injecting 'telegram-rag-bot' Golden Reference blueprint..."
    mkdir -p "${TARGET_DIR}/src" "${TARGET_DIR}/docs" "${TARGET_DIR}/tests" "${TARGET_DIR}/storage" "${TARGET_DIR}/deploy" "${TARGET_DIR}/handover"
    cp -r "${TEMPLATE_SRC}/src/." "${TARGET_DIR}/src/"
    cp -r "${TEMPLATE_SRC}/docs/." "${TARGET_DIR}/docs/"
    cp -r "${TEMPLATE_SRC}/locales/." "${TARGET_DIR}/locales/"
    cp -r "${TEMPLATE_SRC}/tests/." "${TARGET_DIR}/tests/"
    if [[ -d "${TEMPLATE_SRC}/deploy" ]]; then
        cp -r "${TEMPLATE_SRC}/deploy/." "${TARGET_DIR}/deploy/"
    fi
    if [[ -d "${TEMPLATE_SRC}/handover" ]]; then
        cp -r "${TEMPLATE_SRC}/handover/." "${TARGET_DIR}/handover/"
    fi
    cp "${TEMPLATE_SRC}/Dockerfile" "${TARGET_DIR}/"
    cp "${TEMPLATE_SRC}/docker-compose.yml" "${TARGET_DIR}/"
    cp "${TEMPLATE_SRC}/requirements.txt" "${TARGET_DIR}/"
    cp "${TEMPLATE_SRC}/.env.example" "${TARGET_DIR}/"
    cp "${TEMPLATE_SRC}/README.md" "${TARGET_DIR}/"

    mkdir -p "${TARGET_DIR}/storage"

    # Replace template placeholder project names
    sed -i "s/smart_bot_service/${PROJECT_NAME}_service/g" "${TARGET_DIR}/docker-compose.yml"
    sed -i "s/smart_bot/${PROJECT_NAME}/g" "${TARGET_DIR}/docker-compose.yml"
    sed -i "s/# Smart Bot/# ${PROJECT_NAME}/g" "${TARGET_DIR}/README.md"

elif [[ "${TEMPLATE}" == "blank" ]]; then
    # Generate base README.md for new blank project
    cat <<EOF > "${TARGET_DIR}/README.md"
# ${PROJECT_NAME}

Autonomous AI application developed under the **Universal AI Development Standard**.

## Active Technology Profiles
- ${PROFILES}

## Quality & Standards
- **AI Directives**: [\`GEMINI.md\`](./GEMINI.md) and [\`.agents/rules/\`](./.agents/rules/)
- **Technology Standards**: [\`standards/\`](./standards/)
- **Multilingual Support**: [\`locales/\`](./locales/) (en, de, fr, fi, ru, ka, el - default: en)
- **Pre-Commit Enforcement**: [\`.pre-commit-config.yaml\`](./.pre-commit-config.yaml)

## Quick Start
\`\`\`bash
# Install Git hooks and run initial validation
./scripts/install_hooks.sh

# Run project validation suite
python3 scripts/validate_project.py
\`\`\`
EOF
else
    echo "Warning: Unknown template '${TEMPLATE}'. Proceeding with blank scaffold."
fi

# Ensure all scripts are executable
chmod +x "${TARGET_DIR}/scripts/"*.sh "${TARGET_DIR}/scripts/"*.py

echo "▶ Initializing Git repository and activating pre-commit in destination..."
(
    cd "${TARGET_DIR}"
    ./scripts/install_hooks.sh
)

echo "================================================================="
echo "✓ Successfully scaffolded project '${PROJECT_NAME}' at:"
echo "  ${TARGET_DIR}"
echo "================================================================="
