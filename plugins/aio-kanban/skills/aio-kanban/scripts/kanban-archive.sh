#!/bin/bash
# kanban-archive.sh — move Done cards and their task files into .kanban/archive/YYYY-MM/.
#
# Usage: kanban-archive.sh [--all] [--dry-run]
#   default    archive Done cards whose month is before the current month
#   --all      archive every Done card
#   --dry-run  print what would move, change nothing
#
# A card's month is its '- **completed**: YYYY-MM-DD'; without one, the task file's
# last commit month (else its mtime). Board lines go to archive/YYYY-MM/board.md, task
# files to archive/YYYY-MM/tasks/ (git mv when tracked), so archived links still resolve.

set -euo pipefail
K=.kanban
B="$K/board.md"
all=0 dry=0
for a in "$@"; do
  case "$a" in
    --all) all=1 ;;
    --dry-run) dry=1 ;;
    *) echo "usage: kanban-archive.sh [--all] [--dry-run]" >&2; exit 2 ;;
  esac
done
[ -f "$B" ] || { echo "[kanban-archive] no $B"; exit 2; }

this=$(date +%Y-%m)
today=$(date +%Y-%m-%d)
ingit=0
git rev-parse --git-dir >/dev/null 2>&1 && ingit=1

done_lines=$(awk '
  /^## / { c = $0; sub(/^## +/, "", c); sub(/[ \t\r]+$/, "", c); next }
  c == "Done" && /^- \[T-[0-9]+\]\(/ { sub(/\r$/, ""); print }' "$B")
[ -n "$done_lines" ] || { echo "[kanban-archive] Done is empty"; exit 0; }

moved=" "
count=0
while IFS= read -r line; do
  id=${line#- [}; id=${id%%]*}
  rel=${line#*](}; rel=${rel%%)*}
  f="$K/$rel"
  month=""
  if [ -f "$f" ]; then
    month=$(sed -n 's/^- \*\*completed\*\*: *\([0-9]\{4\}-[0-9]\{2\}\).*/\1/p' "$f" | head -1)
    if [ -z "$month" ] && [ "$ingit" = 1 ]; then
      month=$(git log -1 --format=%cd --date=format:%Y-%m -- "$f" 2>/dev/null || true)
    fi
    [ -n "$month" ] || month=$(date -r "$f" +%Y-%m 2>/dev/null || echo "$this")
  else
    month=$this
  fi
  if [ "$all" = 0 ] && ! [[ "$month" < "$this" ]]; then continue; fi

  dest="$K/archive/$month"
  count=$((count + 1))
  moved="$moved$id "
  if [ "$dry" = 1 ]; then
    echo "  $id -> archive/$month"
    continue
  fi
  mkdir -p "$dest/tasks"
  [ -f "$dest/board.md" ] || printf '# Archive %s\n\n## Done\n\n' "$month" >"$dest/board.md"
  printf '%s\n' "$line" >>"$dest/board.md"
  if [ -f "$f" ]; then
    if [ "$ingit" = 1 ] && git ls-files --error-unmatch "$f" >/dev/null 2>&1; then
      git mv -k "$f" "$dest/tasks/"
    else
      mv "$f" "$dest/tasks/"
    fi
  fi
done <<<"$done_lines"

if [ "$count" = 0 ]; then
  echo "[kanban-archive] nothing older than $this (use --all to archive every Done card)"
  exit 0
fi
if [ "$dry" = 1 ]; then
  echo "[kanban-archive] would archive $count card(s)"
  exit 0
fi

tmp=$(mktemp "$K/.board.XXXXXX")
awk -v moved="$moved" -v today="$today" '
  /^<!-- Updated:.*-->/ { print "<!-- Updated: " today " -->"; next }
  /^## / { c = $0; sub(/^## +/, "", c); sub(/[ \t\r]+$/, "", c) }
  c == "Done" && /^- \[T-[0-9]+\]\(/ {
    id = $0; sub(/^- \[/, "", id); sub(/\].*/, "", id)
    if (index(moved, " " id " ")) next
  }
  { print }' "$B" >"$tmp"
mv "$tmp" "$B"
echo "[kanban-archive] archived $count card(s):$moved"
