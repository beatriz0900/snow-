#!/usr/bin/env bash
# Simple helper to print the absolute path to the project's data.sqlite
# and optionally copy schema.sql to a destination for importing in tools like DBeaver.

set -euo pipefail

# Resolve script dir and project root
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(cd "$SCRIPT_DIR/.." && pwd)"

DB_PATH="$PROJECT_ROOT/data.sqlite"
SCHEMA_SRC="$PROJECT_ROOT/schema.sql"

usage(){
  cat <<EOF
Usage: $(basename "$0") [options]

Prints the absolute path to data.sqlite in the project root.

Options:
  -c, --copy-schema [DEST]   Copy schema.sql to DEST (defaults to /tmp/schema.sql)
  -h, --help                 Show this help

Examples:
  $(basename "$0")
  $(basename "$0") --copy-schema /tmp/my_schema.sql
EOF
}

if [[ ${1:-} == "-h" || ${1:-} == "--help" ]]; then
  usage
  exit 0
fi

if [[ ${1:-} == "-c" || ${1:-} == "--copy-schema" ]]; then
  DEST=${2:-/tmp/schema.sql}
  if [[ -f "$SCHEMA_SRC" ]]; then
    cp "$SCHEMA_SRC" "$DEST"
    echo "schema copied to: $DEST"
    exit 0
  else
    echo "schema.sql not found at: $SCHEMA_SRC" >&2
    exit 2
  fi
fi

echo "$DB_PATH"
if [[ -f "$DB_PATH" ]]; then
  echo "(exists)"
else
  echo "(not found — will be created when the app runs)"
fi
