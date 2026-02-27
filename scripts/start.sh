#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT_DIR"

if [ ! -f ".env" ]; then
  cp .env.example .env
fi

if [ ! -d ".venv" ]; then
  echo "Creating virtual environment..."
  python3 -m venv .venv
fi

source .venv/bin/activate

# Unset proxy variables to avoid "Connection refused" errors if the local proxy is down
export http_proxy=""
export https_proxy=""
export HTTP_PROXY=""
export HTTPS_PROXY=""
export ALL_PROXY=""
export all_proxy=""
export NO_PROXY="*"
export no_proxy="*"

echo "Proxy check:"
env | grep -i proxy || echo "No proxy variables set."

# Ensure pip is installed
if ! python -m pip --version > /dev/null 2>&1; then
    echo "pip not found. Attempting to install via ensurepip..."
    python -m ensurepip --upgrade
fi

echo "Installing dependencies..."
# Use Tsinghua mirror for better connectivity in China
python -m pip install -i https://pypi.tuna.tsinghua.edu.cn/simple --upgrade pip
python -m pip install -i https://pypi.tuna.tsinghua.edu.cn/simple -e .

echo "Verifying database connection..."
if ! python scripts/check_db.py; then
    echo "Database check failed. Exiting."
    exit 1
fi

echo "Starting server..."
# langgraph dev --host 0.0.0.0 --port 8000
uvicorn src.server:app --host 0.0.0.0 --port 8000 --reload
