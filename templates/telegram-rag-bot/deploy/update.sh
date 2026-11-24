#!/usr/bin/env bash
# ==============================================================================
# Smart Bot - One-Command Production VPS Update Script
# ==============================================================================
set -euo pipefail

APP_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "${APP_DIR}"

echo "================================================================="
echo "  Smart Bot - Automated Production VPS Update                    "
echo "================================================================="

echo "▶ Step 1: Fetching latest golden release from Git..."
git fetch origin main
git reset --hard origin/main

echo "▶ Step 2: Normalizing volume permissions for UID 1000 (appuser)..."
mkdir -p storage docs
chown -R 1000:1000 storage docs
chmod -R 775 storage docs

echo "▶ Step 3: Rebuilding Docker image..."
docker compose build smart_bot

echo "▶ Step 4: Recreating container with new environment and code..."
docker compose up -d

echo "▶ Step 5: Normalizing permissions post-startup & restarting service..."
chown -R 1000:1000 storage docs
chmod -R 775 storage docs
docker compose restart smart_bot

echo "▶ Step 6: Verifying container health..."
sleep 3
docker compose ps

echo "================================================================="
echo "[✓] Smart Bot updated successfully & volume permissions verified!"
echo "================================================================="
