#!/bin/bash
# Inject kanban protocol block into project CLAUDE.md (v4: index + per-task files, Gherkin criteria, lint)
# Also copies the status and lint scripts to .kanban/ for CLAUDE.md dynamic execution
# Usage: kanban-inject.sh [path-to-claude-md]

CLAUDE_MD="${1:-CLAUDE.md}"
SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
START_MARKER="<!-- kanban:start -->"

# Copy status + lint scripts into project's .kanban/ so CLAUDE.md can reference them
mkdir -p .kanban
cp "$SCRIPT_DIR/kanban-status.sh" .kanban/status.sh
cp "$SCRIPT_DIR/kanban-lint.sh" .kanban/lint.sh
chmod +x .kanban/status.sh .kanban/lint.sh

INJECT_BLOCK='<!-- kanban:start -->
## Task Board

!`bash .kanban/status.sh 2>/dev/null`

Board: `.kanban/board.md` (index) | Tasks: `.kanban/tasks/T-NNN-slug.md` | Archive: `.kanban/archive/`

**Lanes:** Backlog → Todo → Doing → Verify → Done, plus Blocked. Verify = finished, waiting on a check only a specific environment or person can make.
**Session start:** Read the status above (counts, cards in flight, lint). Open Doing task files and follow their `## Next`.
**Session end:** Update your cards (`## Next`, ticks with proof, lane), the board timestamp, then run `bash .kanban/lint.sh` until your cards show no errors.

**Board line format** (one per task, nothing after effort):
```
- [T-NNN](tasks/T-NNN-slug.md) Title — priority/effort
```

**Task file format** (`.kanban/tasks/T-NNN-slug.md`):
```
# T-NNN: Title
> One-line description
- **priority**: critical|high|medium|low
- **effort**: XS|S|M|L

## Criteria
- [ ] Scenario: <one observable behavior>
  - Given <concrete starting state>
  - When <action>
  - Then <outcome an outsider can check>
  - Proof: <evidence + date/commit, added when ticked>

## Next
<the next concrete step>
```

**Rules:** Criteria are Gherkin scenarios before a card leaves Backlog. WIP limit = 2 in Doing. Tick only with a Proof. Blocked needs `- **blocked-by**: T-NNN … | human: … | external: …`; Verify needs `- **verify**: where/how`; Done needs `- **completed**: YYYY-MM-DD`. Reference `T-NNN` in commits. Slug is kebab-case from title, ≤40 chars.
<!-- kanban:end -->'

if [ ! -f "$CLAUDE_MD" ]; then
  echo "[kanban] No $CLAUDE_MD found — create one first."
  exit 1
fi

# Write inject block to temp file for awk to read
BLOCK_TMP=$(mktemp)
echo "$INJECT_BLOCK" > "$BLOCK_TMP"

if grep -q "$START_MARKER" "$CLAUDE_MD"; then
  awk -v blockfile="$BLOCK_TMP" '
    /<!-- kanban:start -->/ {
      while ((getline line < blockfile) > 0) print line
      close(blockfile)
      skip=1; next
    }
    /<!-- kanban:end -->/ && skip { skip=0; next }
    !skip { print }
  ' "$CLAUDE_MD" > "${CLAUDE_MD}.tmp" && mv "${CLAUDE_MD}.tmp" "$CLAUDE_MD"
  echo "[kanban] Updated kanban block in $CLAUDE_MD"
else
  printf '\n%s\n' "$INJECT_BLOCK" >> "$CLAUDE_MD"
  echo "[kanban] Injected kanban block into $CLAUDE_MD"
fi

rm -f "$BLOCK_TMP"
