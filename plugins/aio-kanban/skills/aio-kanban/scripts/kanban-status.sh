#!/bin/bash
# Kanban board status — auto-executed when the skill loads (v4: index + per-task files).
# Prints lane counts, the cards in flight, then the lint report (kanban-lint.sh).
BOARD=".kanban/board.md"
[ ! -f "$BOARD" ] && echo "[kanban] not initialized — no .kanban/board.md found. Run: kanban init" && exit 0
HERE="$(cd "$(dirname "$0")" && pwd)"
SHOW_MAX="${KANBAN_SHOW_MAX:-10}"

lane() {
  awk -v col="$1" '
    $0 ~ "^## " col "[[:space:]]*$" { found = 1; next }
    found && /^## / { found = 0 }
    found && /^- \[T-[0-9]+\]/ { sub(/\r$/, ""); print }' "$BOARD"
}

echo "[kanban] .kanban/board.md"
for col in Backlog Todo Doing Verify Done Blocked; do
  printf "  %-8s %d\n" "$col" "$(lane "$col" | grep -c .)"
done

for col in Doing Verify Blocked; do
  lines=$(lane "$col")
  [ -n "$lines" ] || continue
  total=$(printf '%s\n' "$lines" | grep -c .)
  echo ""
  echo "  $col:"
  printf '%s\n' "$lines" | head -n "$SHOW_MAX" | sed 's/^- /    /'
  [ "$total" -gt "$SHOW_MAX" ] && echo "    … +$((total - SHOW_MAX)) more"
done

# Lint: kanban-lint.sh beside this script in the plugin, lint.sh when copied into .kanban/.
LINT="$HERE/kanban-lint.sh"
[ -f "$LINT" ] || LINT="$HERE/lint.sh"
if [ -f "$LINT" ]; then
  echo ""
  bash "$LINT" .kanban
fi
exit 0
