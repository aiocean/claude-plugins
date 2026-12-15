#!/bin/bash
# kanban-lint.sh — check a .kanban/ board against the aio-kanban protocol.
#
# Usage: kanban-lint.sh [kanban-dir]        (default: .kanban)
# Exit:  0 no errors (warnings allowed) · 1 errors found · 2 no board
# Env:   KANBAN_WIP         Doing limit            (default 2)
#        KANBAN_STALE_DAYS  idle days before warn  (default 7)
#        KANBAN_LINT_MAX    IDs listed per rule    (default 8)
#
# Errors break the protocol; warnings are flow smells (stale cards, blockers that
# already cleared). Each rule prints once with a fix hint, so an agent reading the
# status block can repair the board without re-reading SKILL.md.

K="${1:-.kanban}"
B="$K/board.md"
[ -f "$B" ] || { echo "[kanban-lint] no $B"; exit 2; }

shopt -s nullglob
files=("$K"/tasks/*.md)

# Age in days of each task file's last commit; uncommitted edits count as today.
ages=$(mktemp)
trap 'rm -f "$ages"' EXIT
if git -C "$K" rev-parse --git-dir >/dev/null 2>&1; then
  now=$(date +%s)
  git -C "$K" log --format='@%ct' --name-only --relative -- tasks 2>/dev/null | awk -v now="$now" '
    /^@/ { t = substr($0, 2); next }
    NF && !($0 in seen) { seen[$0] = 1; print $0, int((now - t) / 86400) }' >"$ages"
  { git -C "$K" diff --name-only --relative HEAD -- tasks 2>/dev/null
    git -C "$K" ls-files --others --exclude-standard -- tasks 2>/dev/null; } | awk '{ print $0, 0 }' >>"$ages"
fi

read -r -d '' PROG <<'AWK'
function add(sev, rule, item) {
  if (!((sev, rule) in n)) { order[++nr] = sev SUBSEP rule }
  n[sev, rule]++
  if (n[sev, rule] <= max) items[sev, rule] = items[sev, rule] " " item
  if (sev == "E") errs++; else warns++
}
function trim(s) { sub(/^[ \t]+/, "", s); sub(/[ \t\r]+$/, "", s); return s }
BEGIN {
  split("Backlog Todo Doing Verify Done Blocked", cl, " ")
  for (i in cl) lane[cl[i]] = 1
  gherkinLane["Todo"] = gherkinLane["Doing"] = gherkinLane["Verify"] = gherkinLane["Blocked"] = 1
  hint["E", "bad-board-line"]         = "line must be '- [T-NNN](tasks/T-NNN-slug.md) Title — priority/effort'; reasons go in the task file"
  hint["E", "duplicate-id"]           = "one board line per ID"
  hint["E", "missing-file"]           = "board line points at a task file that does not exist"
  hint["E", "orphan-file"]            = "task file has no board line: add one or archive the file"
  hint["E", "wip-limit"]              = "finish or block a Doing card before starting another"
  hint["E", "done-without-completed"] = "add '- **completed**: YYYY-MM-DD'"
  hint["E", "done-with-open-criteria"]= "tick every criterion with a Proof, or close via merged-into/superseded-by"
  hint["E", "no-criteria"]            = "a card leaves Backlog only with Gherkin criteria"
  hint["E", "not-gherkin"]            = "each criterion: '- [ ] Scenario: …' with nested '- Given', '- When', '- Then' lines"
  hint["E", "blocked-without-reason"] = "add '- **blocked-by**: T-NNN … | human: … | external: …'"
  hint["W", "blank-line-in-lane"]     = "no blank lines between cards of one lane"
  hint["W", "stray-line"]             = "only card lines belong under a lane heading"
  hint["W", "unknown-section"]        = "lanes are Backlog, Todo, Doing, Verify, Done, Blocked"
  hint["W", "blocker-done"]           = "its blocking card is Done: unblock it"
  hint["W", "blocked-by-unstarted"]   = "its blocking card sits in Backlog/Todo: pull the blocker forward or unblock"
  hint["W", "belongs-in-verify"]      = "work is done and waits on a check: move it to Verify with '- **verify**: …'"
  hint["W", "verify-without-how"]     = "add '- **verify**: where/how it gets checked'"
  hint["W", "doing-without-next"]     = "add a '## Next' section with the next concrete step"
  hint["W", "checked-without-proof"]  = "add a nested '- Proof: …' under each ticked criterion"
  hint["W", "stale"]                  = "untouched for too long: update Next/Notes, move it, or close it"
  hint["W", "depends-unknown"]        = "depends names an ID that exists nowhere"
}
FILENAME == agesf { age[$1] = $2; next }
FILENAME == boardf {
  line = $0; sub(/\r$/, "", line)
  if (line ~ /^## /) {
    h = trim(substr(line, 4))
    col = (h in lane) ? h : ""
    if (col == "") add("W", "unknown-section", "'" h "'")
    lastCard = 0; blank = 0
    next
  }
  if (col == "") next
  if (line ~ /^[ \t]*$/) { if (lastCard) blank = 1; next }
  if (line !~ /^- \[T-[0-9]+\]\(/) { add("W", "stray-line", col); next }
  id = line; sub(/^- \[/, "", id); sub(/\].*/, "", id)
  rel = line; sub(/^[^(]*\(/, "", rel); sub(/\).*/, "", rel)
  if (blank) add("W", "blank-line-in-lane", id)
  blank = 0; lastCard = 1
  if (line !~ /^- \[T-[0-9]+\]\(tasks\/T-[0-9]+-[^)]*\.md\) .+ — (critical|high|medium|low)\/(XS|S|M|L|XL)$/)
    add("E", "bad-board-line", id)
  if (id in colOf) { add("E", "duplicate-id", id); next }
  colOf[id] = col; relOf[id] = rel; ids[++nid] = id; cnt[col]++
  next
}
FNR == 1 {
  base = FILENAME; sub(/.*\//, "", base)
  fid = ""; if (match(base, /^T-[0-9]+/)) fid = substr(base, RSTART, RLENGTH)
  hasFile[fid] = 1; keyOf["tasks/" base] = fid
  sec = ""; k = 0
}
{
  line = $0; sub(/\r$/, "", line)
  if (line ~ /^## /) { sec = tolower(trim(substr(line, 4))); if (sec == "next") hasNext[fid] = 1; next }
  if (line ~ /^- \*\*[A-Za-z-]+\*\*:/) {
    key = line; sub(/^- \*\*/, "", key); sub(/\*\*:.*/, "", key)
    val = line; sub(/^- \*\*[A-Za-z-]+\*\*:/, "", val)
    fld[fid, key] = trim(val); has[fid, key] = 1
    next
  }
  if (sec != "criteria") next
  if (line ~ /^- \[[ xX]\] /) {
    k = ++nc[fid]
    ticked = (line ~ /^- \[[xX]\]/)
    if (!ticked) open[fid]++
    txt = trim(substr(line, 7))
    scen[fid, k] = (txt ~ /^(Scenario|Scenario Outline|Example):/)
    isTicked[fid, k] = ticked
    next
  }
  if (k && line ~ /^[ \t]+(- )?(Given|When|Then|And|But|Proof)[ :]/) {
    w = trim(line); sub(/^- /, "", w); w = substr(w, 1, index(w " ", " ") - 1); sub(/:$/, "", w)
    kw[fid, k, w] = 1
  }
}
END {
  for (i = 1; i <= nid; i++) {
    id = ids[i]; c = colOf[id]; rel = relOf[id]
    if (!(rel in keyOf)) { add("E", "missing-file", id); continue }
    merged = has[id, "merged-into"] || has[id, "superseded-by"]
    if (c == "Done") {
      if (!has[id, "completed"]) add("E", "done-without-completed", id)
      if (open[id] > 0 && !merged) add("E", "done-with-open-criteria", id)
    }
    if (c in gherkinLane) {
      if (nc[id] == 0) add("E", "no-criteria", id)
      bad = 0; noproof = 0
      for (j = 1; j <= nc[id]; j++) {
        if (!scen[id, j] || !kw[id, j, "Given"] || !kw[id, j, "When"] || !kw[id, j, "Then"]) bad++
        if (isTicked[id, j] && !kw[id, j, "Proof"]) noproof++
      }
      if (bad) add("E", "not-gherkin", id "(" bad "/" nc[id] ")")
      if (noproof) add("W", "checked-without-proof", id "(" noproof ")")
    }
    if (c == "Blocked") {
      bb = fld[id, "blocked-by"]
      if (!has[id, "blocked-by"] || bb == "") add("E", "blocked-without-reason", id)
      else if (tolower(bb) ~ /^verify:/) add("W", "belongs-in-verify", id)
      else if (match(bb, /T-[0-9]+/)) {
        dep = substr(bb, RSTART, RLENGTH)
        if (colOf[dep] == "Done") add("W", "blocker-done", id "<-" dep)
        else if (colOf[dep] == "Backlog" || colOf[dep] == "Todo") add("W", "blocked-by-unstarted", id "<-" dep)
      }
    }
    if (c == "Verify" && !has[id, "verify"]) add("W", "verify-without-how", id)
    if (c == "Doing" && !hasNext[id]) add("W", "doing-without-next", id)
    if ((c == "Doing" || c == "Verify" || c == "Blocked") && (rel in age) && age[rel] > stale)
      add("W", "stale", id "(" age[rel] "d)")
    if (has[id, "depends"]) {
      d = fld[id, "depends"]
      while (match(d, /T-[0-9]+/)) {
        dep = substr(d, RSTART, RLENGTH); d = substr(d, RSTART + RLENGTH)
        if (!(dep in colOf) && !(dep in hasFile)) add("W", "depends-unknown", id "->" dep)
      }
    }
  }
  for (f in hasFile) if (f != "" && !(f in colOf)) add("E", "orphan-file", f)
  if (cnt["Doing"] > wip) add("E", "wip-limit", cnt["Doing"] "/" wip)

  if (errs + warns == 0) { print "[kanban-lint] ok"; exit 0 }
  printf "[kanban-lint] %d error(s), %d warning(s)\n", errs, warns
  for (pass = 1; pass <= 2; pass++)
    for (i = 1; i <= nr; i++) {
      split(order[i], p, SUBSEP)
      if ((pass == 1) != (p[1] == "E")) continue
      more = n[p[1], p[2]] - max
      printf "  %s %s (%d):%s%s\n      fix: %s\n", (p[1] == "E" ? "x" : "!"), p[2], n[p[1], p[2]], items[p[1], p[2]], (more > 0 ? " +" more : ""), hint[p[1], p[2]]
    }
  exit (errs > 0)
}
AWK

awk -v agesf="$ages" -v boardf="$B" \
    -v wip="${KANBAN_WIP:-2}" -v stale="${KANBAN_STALE_DAYS:-7}" -v max="${KANBAN_LINT_MAX:-8}" \
    "$PROG" "$ages" "$B" "${files[@]}"
