::install-command
/plugin install aio-kanban@aiocean-plugins
::

# aio-kanban

**A Markdown kanban board that lives in your repository and survives every session — now with auto-dispatch.**

Most AI agents lose track of what they were doing between sessions. They restart with no memory of what is in progress, what is blocked, or what was finished last week. This plugin solves that with a single, version-controlled index file — `.kanban/board.md` — plus per-task files at `.kanban/tasks/T-NNN-slug.md` that hold the full body of each task.

The board is plain Markdown. You can read and edit it without Claude. Git tracks its history. No external tools, no database, no sync service.

> **v4.0.0 changes the protocol.** A sixth lane, **Verify**, sits between Doing and Done; acceptance criteria must be Gherkin scenarios before a card leaves Backlog; a lint report runs on every load. v3 boards keep loading — the TUI adds the empty `## Verify` section on its first write — but the lint flags v3-style criteria on Todo/Doing/Verify/Blocked cards until they are rewritten. Fix the cards you touch and archive old Done work with `kanban-archive.sh`.

## Install

```bash
/plugin install aio-kanban@aiocean-plugins
```

## How it works

The board (`.kanban/board.md`) has six lanes — Backlog, Todo, Doing, Verify, Done, Blocked — and is a pure **index**: one line per task pointing at the task's own file. **Verify** holds work that is finished and waits only for a check a specific environment or person must make (staging, production, a device, a human review), so it never hides among real blockers.

```markdown
# Kanban Board
<!-- Updated: 2026-05-26 -->

## Doing
- [T-042](tasks/T-042-add-auth.md) Add JWT authentication — high/M

## Todo
- [T-052](tasks/T-052-rate-limit.md) Rate limit per endpoint — high/S
```

Each task file (`.kanban/tasks/T-NNN-slug.md`) holds the full body — description, acceptance criteria, optional dependencies, notes, design sketches:

```markdown
# T-052: Rate limit per endpoint
> Per-IP rate limiting on /api/* with admin bypass

- **priority**: high
- **effort**: S

## Criteria
- [ ] Scenario: A client over the limit is throttled
  - Given a client that made 100 requests to /api/items in the last minute
  - When it makes one more request
  - Then the response is 429 with a Retry-After header
- [x] Scenario: Admins bypass the limit
  - Given an admin token that made 500 requests in the last minute
  - When it calls /api/items
  - Then the response is 200
  - Proof: `bun test rate-limit` → 6 pass (2026-12-15, a1b2c3d)

## Next
Wire the limiter into /api/export.

## Notes
…
```

IDs are monotonic and never reused. The board enforces a WIP limit of two tasks in Doing at any time. The board stays short and scannable; each task grows freely in its own file.

## Gherkin criteria with proof

A card leaves Backlog only when every criterion is a `Scenario:` with nested `Given` / `When` / `Then` lines: one observable behavior each, concrete data, a Then an outsider can check. Ticking a criterion adds a `Proof:` line with the evidence. "Then it works" is not a criterion, and a ticked box without proof is a claim, not a result.

## Lint and archive

`kanban-lint.sh` runs inside the status block every time the skill loads (and on demand, exit 1 on errors). It catches what agents drift on in practice: malformed board lines, board lines without files and files without lines, the WIP limit, Done without `completed` or with open criteria, non-Gherkin criteria, Blocked without a typed `blocked-by` (`T-NNN …`, `human: …`, `external: …`), blockers that are already Done or never started, ticked criteria without proof, Doing without a `## Next` step, and cards in flight untouched for `KANBAN_STALE_DAYS` (default 7, read from git history). Every rule prints a one-line fix.

`kanban-archive.sh` moves Done cards from earlier months — and their task files — into `.kanban/archive/YYYY-MM/` (`--all`, `--dry-run`).

## Session protocol

Every session opens with reading the board. Every session ends with writing it back — moving completed task lines, adding blockers, updating the timestamp. This discipline is what makes the board useful: it reflects actual state, not aspirational state.

At the start of a session, Claude will:
- Resume any Doing tasks (opening their task files)
- Check Blocked tasks for resolved blockers
- Pull the next Todo into Doing if capacity allows

## Auto-dispatch (companion skill `aio-kanban-monitor`)

Once your board is populated, the bundled **`aio-kanban-monitor`** skill turns one Claude session into a headless executor:

```
/aio-kanban-monitor Todo "ship v2 release"
```

This watches `.kanban/board.md` via `fswatch`. For every task in the Todo column whose content matches the free-text goal `"ship v2 release"` (judged inline by the monitor), it spawns a sub-agent with a fully self-contained prompt — task body, mission, kanban protocol, lifecycle steps. The sub-agent owns the task's move through Doing → Done.

The typical two-session workflow:
- **Session A** runs `/aio-kanban-monitor` and quietly executes Todo tasks as they appear.
- **Session B** is you, triaging — reading GitHub issues, Slack threads, etc. — and writing new task files into Todo.

Both sessions coordinate via `.kanban/board.md` alone. No locks, no queue, no extra service.

`fswatch` is required for the monitor: `brew install fswatch` (or `apt-get install fswatch` / `pacman -S fswatch`).

## Archive

Completed tasks accumulate in Done until you run an archive operation, which moves both their board lines and their task files to `.kanban/archive/YYYY-MM/`. The board stays short; the history is preserved.

## Trigger phrases

> "kanban", "show board", "what's next", "add task", "init kanban", "task status", "move task", "archive done", "track progress", "prioritize", "monitor kanban", "watch board", "auto dispatch tasks", "kanban worker"
