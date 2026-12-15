---
name: aio-kanban
description: |
  Markdown-based kanban board for AI agent task management. Board is a pure index
  (`.kanban/board.md`), every task lives in its own file (`.kanban/tasks/T-NNN-slug.md`).
  Acceptance criteria are Gherkin scenarios with proof, a lint script checks the board
  on every load, and an archive script moves finished work out. Use to init the board,
  add tasks, write criteria, move them across Backlog/Todo/Doing/Verify/Done/Blocked,
  lint the board, or archive completed work.
when_to_use: kanban, board, tasks, backlog, show board, what's next, task status, add task, init kanban, sprint, todo list, track progress, move task, prioritize, plan work, archive, show tasks, current tasks, prioritize tasks, archive done, delete task, remove task, confirm delete, lint board, board health, acceptance criteria, gherkin criteria, verify task, blocked tasks, stale tasks
effort: medium
argument-hint: "init | status | add <title> | lint | archive"
---

!`bash "${CLAUDE_PLUGIN_ROOT}/skills/aio-kanban/scripts/kanban-status.sh" 2>/dev/null`

# Kanban Protocol (v4 — index + per-task files, Gherkin criteria, lint)

**Board** is a flat index at `.kanban/board.md`. Each line points to a task file.
**Tasks** live at `.kanban/tasks/T-NNN-slug.md` with the full body.

Follow this protocol exactly. Do NOT adapt or invent your own format. The status block
above ends with a `[kanban-lint]` report: fix every `x` error before you end a session
that touched the board, and act on the `!` warnings that concern your cards.

```bash
SCRIPTS="${CLAUDE_PLUGIN_ROOT}/skills/aio-kanban/scripts"
bash "$SCRIPTS/kanban-lint.sh"              # check the board (exit 1 on errors)
bash "$SCRIPTS/kanban-archive.sh" --dry-run # preview the monthly archive
```

---

## Init

If the status block shows "not initialized":

```bash
mkdir -p .kanban/archive .kanban/tasks
cat > .kanban/board.md << 'BOARD'
# Kanban Board
<!-- Updated: YYYY-MM-DD -->

## Backlog

## Todo

## Doing

## Verify

## Done

## Blocked
BOARD
```

Then inject the kanban guide into CLAUDE.md (also copies the status and lint scripts into `.kanban/`):

```bash
bash "${CLAUDE_PLUGIN_ROOT}/skills/aio-kanban/scripts/kanban-inject.sh"
```

---

## Lanes

- **Backlog** — captured, not refined. Criteria may be rough or missing.
- **Todo** — refined: every criterion is a Gherkin scenario. Ready to start.
- **Doing** — being worked on. At most 2 (`KANBAN_WIP`).
- **Verify** — the work is finished and every check the agent can run has passed; what is left is a check only a specific environment or person can make (staging, production, a device, a live system, a human review). Not Blocked: nothing stops the work, it waits for its proof.
- **Done** — every criterion ticked with a proof.
- **Blocked** — the work itself cannot proceed.

---

## Formats — MUST use verbatim

### Board line (one per task, nothing after effort)

```
- [T-NNN](tasks/T-NNN-slug.md) Title — priority/effort
```

Reasons, owners and notes go in the task file, never on the board line.

### Task file (`.kanban/tasks/T-NNN-slug.md`)

```markdown
# T-NNN: Title
> One-line description

- **priority**: critical | high | medium | low
- **effort**: XS | S | M | L

## Criteria
- [ ] Scenario: Expired token is rejected
  - Given a token issued 2 hours ago with a 1-hour TTL
  - When the client calls GET /me with that token
  - Then the response is 401 with code "token_expired"
- [x] Scenario: Fresh token passes
  - Given a token issued 5 minutes ago
  - When the client calls GET /me with that token
  - Then the response is 200 with the caller's profile
  - Proof: `go test ./auth -run TestFreshToken` → ok (2026-12-15, a1b2c3d)

## Next
The one concrete step whoever picks this card up does first.

## Notes
(free-form — design sketches, links, discussion, dated log of what was tried)
```

Optional fields (add below `- **effort**`):
- `- **depends**: T-NNN` — needs that card's outcome first
- `- **branch**: feat/branch-name` — added on start
- `- **verify**: where and how` — required in Verify (e.g. "staging, after deploy: run the smoke suite")
- `- **blocked-by**: …` — required in Blocked, one of:
  - `T-NNN <why>` — another card must land first
  - `human: <who, which decision>` — waiting for a person
  - `external: <what>` — waiting for a system or vendor outside the repo
- `- **completed**: YYYY-MM-DD` — added when moved to Done
- `- **merged-into**: T-NNN` / `- **superseded-by**: T-NNN` — close a card whose work moved elsewhere or whose premise no longer holds (goes to Done with `completed`; open criteria are allowed)

**ID rule**: `T-NNN`, zero-padded, monotonic. NEVER reuse — count archived IDs too.
**Slug rule**: kebab-case from title, lowercase, alphanumeric+hyphen only, max 40 chars.

---

## Criteria are Gherkin scenarios

A card leaves Backlog only when each criterion is a scenario: `- [ ] Scenario: <behavior>`
followed by nested `- Given` / `- When` / `- Then` lines (`And` / `But` allowed;
`Scenario Outline:` with `Examples:` too). The lint rejects anything else on cards in
Todo, Doing, Verify and Blocked.

- **One behavior per scenario.** Two Thens about unrelated outcomes → two scenarios.
- **Declarative, not scripted.** "When the user signs in" — not "click #login, type, press Enter".
- **Observable Then.** Something an outsider can check: a response, a file, a log line, a number, a screenshot. "Then it works" is not a criterion.
- **Concrete data.** "Given a token issued 2 hours ago", not "Given an old token".
- **Proof on tick.** Ticking a criterion adds a nested `- Proof:` line with the evidence (command and result, log line, measurement, artifact path) and the date or commit. A green test run proves the test; prove the behavior.

For deeper Gherkin review (Example Mapping, anti-patterns), use the `aio-gherkin-refine` plugin.

---

## Workflow Rules

1. **Add**: next ID = highest T-NNN on the board, in `tasks/` or in `archive/`, + 1. Create the file, insert the board line under **## Backlog**.
2. **Refine**: rewrite criteria as Gherkin scenarios → move to **## Todo**.
3. **Start**: move to **## Doing**, add `- **branch**: …` and a `## Next` section. NEVER exceed 2 in Doing.
4. **Work**: tick each criterion as it passes, with its `Proof`. Keep `## Next` current. Reference the card in commits: `T-NNN` in the subject or a `Refs: T-NNN` trailer.
5. **Verify**: finished but the last proof needs an environment or person you cannot reach now → move to **## Verify** with `- **verify**: …`. Batch Verify cards into one verification pass instead of leaving them scattered.
6. **Complete**: ALL criteria ticked with proof → move to **## Done**, add `- **completed**: YYYY-MM-DD`.
7. **Block**: the work cannot proceed → move to **## Blocked** with a typed `blocked-by`. When the lint reports `blocker-done`, unblock at once; `blocked-by-unstarted` means pull the blocker forward or drop the block.
8. **Close stale premises**: when the design changes under a card, rewrite it for the new design or close it with `superseded-by` / `merged-into`. A card describing a model that no longer exists is worse than no card.
9. **Archive**: monthly, `bash "$SCRIPTS/kanban-archive.sh"` moves Done cards from earlier months (by `completed`) and their files to `.kanban/archive/YYYY-MM/` (`--all` for every Done card, `--dry-run` to preview).
10. **Timestamp**: every board write updates `<!-- Updated: YYYY-MM-DD -->`.

---

## Lint

`kanban-lint.sh` runs inside the status block and on demand. Errors (`x`, exit 1):
malformed or duplicate board lines, a board line without its file or a file without its
line, Doing over the WIP limit, Done without `completed` or with open criteria, non-Gherkin
criteria outside Backlog, Blocked without `blocked-by`.
Warnings (`!`): blank lines inside a lane, ticked criteria without `Proof`, Doing without
`## Next`, Verify without `verify`, blockers already Done or not started, cards in
Doing/Verify/Blocked untouched for `KANBAN_STALE_DAYS` (default 7, from git history),
`depends` on unknown IDs. Each rule prints a one-line fix.

A board with legacy cards will light up at first: fix the cards you touch, archive old
Done work, and keep the error count going down.

---

## Session Protocol

- **Start**: read the status block (counts, cards in flight, lint). Open the task files of Doing cards and follow their `## Next`. Check Verify and Blocked for cards you can move.
- **End**: update the cards you worked on (`## Next`, ticks with proof, lane), update the board timestamp, and re-run `kanban-lint.sh` until it reports no errors on your cards.

---

## Why index + per-task files

A flat board grows unbounded — task notes, design sketches, discussion all pile into one file. The index split keeps the board scannable (one line per task) while letting each task grow freely in its own file. Sub-agents and the `aio-kanban-monitor` skill rely on this split.

---

## Companion: auto-dispatch

The `aio-kanban-monitor` skill watches `.kanban/board.md` and auto-spawns a sub-agent for any task in a chosen column whose content matches a free-text goal. See its SKILL.md for details.

---

## Companion: `aiokan` terminal UI (optional)

This plugin ships a Go TUI at `${CLAUDE_PLUGIN_ROOT}/skills/aio-kanban/tui/` so a human can watch and steer the same board beside the agent — vim keys + mouse, in any terminal pane.

**Two panes**: the left lists every task grouped by lane (Backlog → Blocked); the right renders the selected task's markdown body live (glamour). It reads and writes the **exact** `.kanban/` format above (board lines relocated verbatim, Done stamps `completed`, Blocked stamps `blocked-by`, timestamp refreshed), with atomic writes and a staleness guard so it never clobbers an edit the agent makes while it is open.

Install it globally once:

```bash
cd "${CLAUDE_PLUGIN_ROOT}/skills/aio-kanban/tui" && go install .
```

Then run `aiokan` from any repo with a `.kanban/board.md`. Keys: `j/k` select · `shift+↑/↓` move lane · `tab` focus preview · `d` delete (confirm modal, removes card + file) · `r` reload · `q` quit; mouse click selects, wheel scrolls the focused pane. Full docs in that folder's `README.md`. Requires Go 1.26+; the board protocol works fully without it.
