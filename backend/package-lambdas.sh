#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
BACKEND_DIR="${ROOT_DIR}/backend"

command -v zip >/dev/null 2>&1 || {
  echo "The zip utility is required. Install it before packaging." >&2
  exit 1
}

cd "${BACKEND_DIR}"
rm -f lambda_function.zip watchdog.zip
zip -q lambda_function.zip lambda_function.py
zip -q watchdog.zip watchdog.py

echo "Created:"
ls -lh lambda_function.zip watchdog.zip
