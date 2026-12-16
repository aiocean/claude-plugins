#!/usr/bin/env bash
# anchor.sh — route into tools/cli-nav/*.cjs scripts.
set -euo pipefail

SKILLS_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
WALKUP="$SKILLS_DIR/aio-patch-setup/scripts/walk-up.sh"
PROJECT_ROOT="$(bash "$WALKUP")" || exit 1
cd "$PROJECT_ROOT"

CLI_NAV="$PROJECT_ROOT/tools/cli-nav"
if [[ ! -d "$CLI_NAV" ]]; then
  echo "ERROR: $CLI_NAV missing. Run /aio-claude-toolkit:aio-patch-setup (re-scaffold)." >&2
  exit 1
fi

# Auto-install acorn deps if missing (one-time)
if [[ ! -d "$CLI_NAV/node_modules" ]]; then
  echo "[anchor] cli-nav node_modules missing — installing acorn deps..."
  cd "$CLI_NAV"
  if command -v bun >/dev/null 2>&1; then
    bun install --silent
  elif command -v npm >/dev/null 2>&1; then
    npm install --silent
  else
    echo "ERROR: neither bun nor npm available to install acorn deps." >&2
    exit 1
  fi
  cd "$PROJECT_ROOT"
fi

# Target cli.js: ARCH env, else host arch. An existing file passed as the
# first argument overrides it (e.g. `find dist/linux-amd64/cli.js --json`).
if [[ -z "${ARCH:-}" ]]; then
  case "$(uname -s)-$(uname -m)" in
    Darwin-arm64)              ARCH=darwin-arm64 ;;
    Darwin-x86_64)             ARCH=darwin-amd64 ;;
    Linux-aarch64|Linux-arm64) ARCH=linux-arm64 ;;
    Linux-x86_64)              ARCH=linux-amd64 ;;
    *) echo "ERROR: unknown host $(uname -s)-$(uname -m); set ARCH=<os-arch>." >&2; exit 1 ;;
  esac
fi

usage() {
  cat >&2 <<EOF
Usage: /aio-claude-toolkit:aio-patch-anchor <subcommand> [args...]
Targets dist/\$ARCH/cli.js (ARCH defaults to the host arch; current: $ARCH).

Subcommands:
  find [--kind=K] [--min=N] [--json]   Index invariant content-anchors
                                       (--json writes dist/\$ARCH/anchors.json)
  navigate --find "<string>"           Enclosing fn + provenance of a string
  navigate --fn <name>                 Callers + callees of a function
  navigate --at <byte-offset>          Enclosing fn at a byte offset
  explorer [--out <html>]              Build single-file HTML browser of cli.js
EOF
}

SUB="${1:-find}"
shift || true

case "$SUB" in
  find|navigate|nav|explorer) ;;
  -h|--help|help) usage; exit 0 ;;
  *)              usage; exit 1 ;;
esac

if [[ $# -gt 0 && -f "$1" ]]; then
  CLI_JS="$1"; shift
else
  CLI_JS="dist/$ARCH/cli.js"
fi
if [[ ! -f "$CLI_JS" ]]; then
  echo "ERROR: $PROJECT_ROOT/$CLI_JS missing. Run /aio-claude-toolkit:aio-patch-extract first." >&2
  exit 1
fi

case "$SUB" in
  find)         exec node "$CLI_NAV/find-anchors.cjs" "$CLI_JS" "$@" ;;
  navigate|nav) exec node "$CLI_NAV/navigate.cjs" "$CLI_JS" "$@" ;;
  explorer)     exec node "$CLI_NAV/build-explorer.cjs" "$CLI_JS" "$@" ;;
esac
