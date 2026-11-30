#!/usr/bin/env bash
set -euo pipefail

cd "$(dirname "$0")/.."

uv run ruff check .
uv run ruff format --check .
uv run pytest

if [[ -d web/tests ]]; then
    node --test 'web/tests/**/*.test.js'
else
    echo '跳过前端测试（没有 web/tests/）'
fi
