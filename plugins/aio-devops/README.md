::install-command
/plugin install aio-devops@aiocean-plugins
::

# aio-devops

**GitHub, GitLab, and git worktree workflows — unified in one plugin.**

Three skills for the places a change travels through: the remote host (GitHub or GitLab) and local parallel branches (git worktrees). Create a worktree for a feature branch, open a PR or MR from it, then watch or retry its CI pipeline, without leaving the session.

## Installation

```bash
/plugin marketplace add aiocean/claude-plugins
/plugin install aio-devops@aiocean-plugins
```

## Skills

### aio-github: GitHub operations via github-mcp

Pull requests, issues, repositories and file content through [`github-mcp`](https://github.com/nguyenvanduocit/github-mcp), a different tool from the official `gh` CLI.

> "create PR", "comment on PR", "approve and merge PR", "close issue", "read file from github repo"

| Area | Operations |
|---|---|
| Pull requests | List, get details, create, comment, approve (optionally merge via `merge_method`) |
| Issues | List, get, comment, close, reopen |
| Repositories | List, get metadata |
| Files | Get file content at any ref |

There are no release, branch, star, fork or Actions tools. Code review of a PR belongs to aio-code-review / aio-review-deep.

Setup: `go install` the server, then register it with `GITHUB_TOKEN` taken from your environment (`claude mcp add --scope user ...` or `"${GITHUB_TOKEN}"` in `.mcp.json`). Never commit a literal token. A `github-cli` binary is the fallback when MCP is not configured.

---

### aio-gitlab: GitLab operations via gitlab-mcp

Merge requests, pipelines, CI jobs, branch protection, commits, files, CI/CD variables and Git Flow through [`gitlab-mcp`](https://github.com/nguyenvanduocit/gitlab-mcp), including self-hosted GitLab via `GITLAB_URL`.

> "create MR", "accept MR", "trigger pipeline", "retry job", "failed pipeline", "protect branch on gitlab"

| Area | Tools |
|---|---|
| Merge requests | `manage_merge_request` (list, get, create, update, accept, rebase, changes), `manage_merge_request_comments`, `manage_merge_request_pipeline`, `get_mr_commits` |
| Pipelines and jobs | `manage_pipelines` (list, get, trigger), `manage_jobs_list`, `manage_job_actions` (get, cancel, retry, play) |
| Repository | `manage_repository_files`, `manage_commits`, `commit_operations`, `manage_branch_protection` |
| Git Flow | `gitflow_create_branch`, `gitflow_finish_branch`, `gitflow_list_branches` |

Tools are action-based, address projects by `project_path`, and every write needs `confirmed: true`. Setup needs `GITLAB_TOKEN` and `GITLAB_URL`, read from your environment. A `gitlab-cli` binary is the fallback (no Git Flow commands).

---

### aio-worktree: named git worktrees for parallel work

Each feature or each parallel agent gets its own `{repo}--wtr-{name}` folder on a `wtr-{name}` branch.

> "create worktree", "one worktree per agent", "sync worktree", "worktree merge", "remove worktree", "spotlight preview"

Scripts live in `skills/aio-worktree/scripts/`:

| Script | What it does |
|---|---|
| `worktree-create.sh` | Create a worktree on a `wtr-` branch |
| `worktree-list.sh` | List all worktrees with branch, HEAD and clean/dirty state |
| `worktree-sync.sh` | Rebase the worktree onto main, then fast-forward main (same hash, linear history) |
| `worktree-merge.sh` | Merge commit to or from main (`to-parent` / `from-parent`); aborts cleanly on conflict |
| `worktree-spotlight.sh` | One-way live file copy into the main checkout for hot reload |
| `worktree-spotlight-status.sh` | Check whether spotlight is running |
| `worktree-remove.sh` | Remove a registered `wtr-` worktree and its branch; refuses the main checkout and any other directory |
| `worktree-cleanup.sh` | Discard all changes in a checkout after a spotlight crash (`--yes` for non-interactive use) |

For throwaway per-agent isolation, the harness's built-in worktree tools are enough; use these scripts for named worktrees that sync into main.

## Typical workflow

```
Create a worktree for the feature:
  aio-worktree → worktree-create.sh feature-auth

Work and commit in the worktree, then open a PR:
  aio-github  → github_create_pr(owner, repo, title, head: "wtr-feature-auth", base: "main")

On GitLab, find and retry a failed job:
  aio-gitlab  → manage_job_actions(action: "retry", project_path: "org/repo", job_id: 200, confirmed: true)

When the work is merged, remove the worktree:
  aio-worktree → worktree-remove.sh feature-auth
```
