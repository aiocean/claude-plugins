---
name: aio-worktree
description: |
  Create, list, sync, merge and remove named git worktrees (`{repo}--wtr-{name}` folders on `wtr-{name}` branches), so several features or several parallel agents each work on their own branch and directory. Sync uses rebase + fast-forward so the worktree and main end at the same commit hash. Spotlight mirrors a worktree's files into the main checkout for hot-reload preview, and cleanup restores the main checkout after a spotlight crash. Use when the user asks to create a worktree, work on several branches at once, give each agent its own worktree, sync or merge a worktree back to main, preview worktree changes with hot reload, or remove a worktree.
when_to_use: create worktree, git worktree, list worktrees, sync worktree, worktree merge, remove worktree, worktree cleanup, parallel branches, parallel agents separate branches, one worktree per agent, branch isolation, spotlight preview, hot reload preview from worktree, wtr- branch
effort: medium
argument-hint: <worktree-name>
---

# Git Worktree Management

Named, long-lived worktrees for parallel work on separate branches.

## Environment

- git: !`which git 2>/dev/null || echo "NOT INSTALLED"`
- fswatch (spotlight, optional): !`which fswatch 2>/dev/null || echo "NOT INSTALLED (spotlight falls back to 1s polling)"`

## Scripts Path

```bash
WT="${CLAUDE_PLUGIN_ROOT}/skills/aio-worktree/scripts"
```

Set this in every shell block that calls a script, then call scripts as `$WT/script-name`.

| Script                         | Purpose                                                   |
| ------------------------------ | --------------------------------------------------------- |
| `worktree-create.sh`           | Create a `wtr-` worktree and branch                        |
| `worktree-list.sh`             | List all worktrees with branch, HEAD and clean/dirty state |
| `worktree-sync.sh`             | Rebase worktree onto main, then fast-forward main          |
| `worktree-merge.sh`            | Merge commit between worktree branch and main              |
| `worktree-spotlight.sh`        | One-way live file copy into main for hot reload            |
| `worktree-spotlight-status.sh` | Check whether spotlight is running                         |
| `worktree-remove.sh`           | Remove a `wtr-` worktree and its branch                    |
| `worktree-cleanup.sh`          | Discard all changes in a checkout after a spotlight crash  |

**Parent branch:** sync and merge always target `main`, else `master`, else origin's default branch. That branch must be checked out in some worktree (normally the main checkout).

## Built-in worktrees or these scripts

If the harness offers its own worktree tools (`EnterWorktree`/`ExitWorktree`, or an Agent `isolation: worktree` option), use them for throwaway per-agent isolation that should disappear afterwards. Use these scripts when the user wants named worktrees that stay around, sync into main with the same commit hashes, or a hot-reload preview through spotlight.

## Workflow

### 1. Create

```bash
WT="${CLAUDE_PLUGIN_ROOT}/skills/aio-worktree/scripts"
$WT/worktree-create.sh <name> [source_ref]

$WT/worktree-create.sh feature-login          # from HEAD
$WT/worktree-create.sh hotfix-bug main        # from main
$WT/worktree-create.sh experiment abc123      # from a commit

# Creates folder ../{repo}--wtr-{name} on branch wtr-{name}
```

Run it from the main checkout. Run from inside another worktree, the folder name is built from that worktree's folder.

### 2. List

```bash
$WT/worktree-list.sh
```

### 3. Sync (rebase + fast-forward)

Run from inside the worktree. Commit first; sync works on commits, and both the worktree and main must be clean.

```bash
$WT/worktree-sync.sh
# Syncing: wtr-feature ↔ main
# Status: worktree +2 commits, parent +1 commits
# === Step 1: Rebase onto main ===
# === Step 2: Fast-forward main ===
# Sync complete!
# Both branches at: abc1234
```

1. Rebase the worktree branch onto main (main's new commits first, yours on top).
2. Fast-forward main to the worktree branch.

Both branches end at the same commit hash with linear history.

**Rebase conflict:** the script stops. Resolve the files, `git add` them, run `git rebase --continue`, then run `$WT/worktree-sync.sh` again.

### 4. Merge (merge commit instead of rebase)

Use sync by default. Use merge only when the user wants a merge commit, or when the worktree branch is already pushed and must not be rebased.

```bash
# From inside the worktree
$WT/worktree-merge.sh to-parent     # merge wtr-<name> into main (in main's worktree)
$WT/worktree-merge.sh from-parent   # merge main into wtr-<name>
```

On a conflict the script runs `git merge --abort` and exits 1, so nothing is left half-merged. Use sync, or run `git merge` by hand in the printed directory and resolve the conflict there.

### 5. Spotlight (temporary hot-reload preview)

Copies changed files from the worktree into the main checkout so the dev server running in main reloads. Nothing is committed.

```bash
# From the MAIN checkout, with run_in_background: true
$WT/worktree-spotlight.sh <worktree_path> . [excludes...]
$WT/worktree-spotlight.sh ../myrepo--wtr-feature . node_modules dist .env

$WT/worktree-spotlight-status.sh .   # running / stale / not running
```

- The main checkout must be clean before starting.
- Stop it with `kill <PID>` (shown by the status script). On exit it restores main to a clean state.

### 6. Remove

```bash
$WT/worktree-remove.sh <name_or_path> [--force]

$WT/worktree-remove.sh feature                  # finds the registered *--wtr-feature worktree
$WT/worktree-remove.sh ../myrepo--wtr-feature   # by path
```

- Only registered worktrees whose folder matches `*--wtr-*` are removed. The main checkout, plain directories and other worktrees are refused.
- Run it from outside the worktree being removed.
- Without `--force`: refuses when the worktree has uncommitted changes, and keeps the `wtr-` branch if it has commits not merged into main (sync first).
- `--force` discards uncommitted changes and deletes the branch even if unmerged. Get the user's confirmation before passing it.

## Parallel agents, one worktree each

```bash
WT="${CLAUDE_PLUGIN_ROOT}/skills/aio-worktree/scripts"
$WT/worktree-create.sh agent-frontend
$WT/worktree-create.sh agent-backend
```

1. Give each agent the absolute path of its own worktree and tell it to commit only there.
2. When an agent reports done, the lead runs `worktree-sync.sh` inside that worktree. Sync agents one at a time, in the order they finish.
3. A later sync rebases onto main, so it picks up the earlier agents' commits.
4. To bring a finished worktree level with main again, run `worktree-sync.sh` in it once more.

If the tasks touch disjoint files, a shared checkout is enough; use worktrees when agents might edit the same files.

## Error recovery

### Spotlight crashed and main is dirty

`worktree-cleanup.sh` discards **all** uncommitted changes and untracked files in the given checkout, including work that did not come from spotlight.

1. Show the user `git status --short` of the main checkout.
2. After the user confirms the discard in chat, run:

```bash
WT="${CLAUDE_PLUGIN_ROOT}/skills/aio-worktree/scripts"
$WT/worktree-cleanup.sh . --yes
```

Without `--yes` the script prompts on a terminal; with no terminal (an agent's shell) it changes nothing and exits 2.
