#!/usr/bin/env bash
# run.sh — thin wrapper exec'ing the scaffolded tools/run.sh.
set -euo pipefail

SKILLS_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
WALKUP="$SKILLS_DIR/aio-patch-setup/scripts/walk-up.sh"
PROJECT_ROOT="$(bash "$WALKUP")" || exit 1

cd "$PROJECT_ROOT"
exec ./tools/run.sh "$@"
