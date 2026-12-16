---
name: aio-gitlab
description: |
  GitLab merge request, CI/CD pipeline, job, branch protection, commit, file, variable and Git Flow operations through the gitlab-mcp MCP server (nguyenvanduocit/gitlab-mcp), including self-hosted GitLab. Use when the user gives a GitLab URL or asks to list/create/accept/rebase an MR, comment on an MR, check MR pipelines, list or trigger a pipeline, retry/cancel/play a CI job, protect a branch, read a file or commits from a GitLab repo, manage CI/CD variables, or start/finish a Git Flow feature, release or hotfix on GitLab. For reviewing the code in an MR use aio-code-review; for GitHub use aio-github; for local branches and worktrees use aio-worktree.
when_to_use: gitlab, gitlab MR, merge request, create MR, accept MR, rebase MR, MR comments, MR pipeline, MR commits, gitlab pipeline, trigger pipeline, pipeline status, failed pipeline, retry job, cancel job, gitlab CI, gitlab-ci, gitlab branch protection, protect branch on gitlab, gitlab CI variables, gitflow on gitlab, gitlab release branch, gitlab hotfix, self-hosted gitlab, gitlab-mcp, gitlab-cli
argument-hint: "group/project, MR IID, pipeline or job ID"
effort: low
---

# GitLab Skill

GitLab operations via [nguyenvanduocit/gitlab-mcp](https://github.com/nguyenvanduocit/gitlab-mcp).

## Environment

- Go: !`which go 2>/dev/null || echo "NOT INSTALLED"`
- gitlab-mcp: !`which gitlab-mcp 2>/dev/null || echo "NOT INSTALLED"`
- gitlab-cli: !`which gitlab-cli 2>/dev/null || echo "NOT INSTALLED"`
- GITLAB_TOKEN: !`[ -n "$GITLAB_TOKEN" ] && echo "SET" || echo "NOT SET"`
- GITLAB_URL: !`echo ${GITLAB_URL:-NOT SET}`
- MCP configured: !`cat .mcp.json 2>/dev/null | grep -q gitlab-mcp && echo "YES" || echo "NO"`

## Install (only if NOT INSTALLED above)

Nothing installs automatically. Install with Go:

```bash
go install github.com/nguyenvanduocit/gitlab-mcp@latest
go install github.com/nguyenvanduocit/gitlab-mcp/cmd/gitlab-cli@latest
```

The server needs both `GITLAB_TOKEN` (personal access token, e.g. https://gitlab.com/-/profile/personal_access_tokens) and `GITLAB_URL` (e.g. `https://gitlab.com` or your self-hosted URL). Register it at user scope to keep the token out of the repo:

```bash
claude mcp add --scope user --transport stdio --env GITLAB_TOKEN="$GITLAB_TOKEN" --env GITLAB_URL="$GITLAB_URL" gitlab -- gitlab-mcp
```

Or a project `.mcp.json` that reads both from the environment:

```json
{
  "mcpServers": {
    "gitlab": {
      "command": "gitlab-mcp",
      "env": {
        "GITLAB_TOKEN": "${GITLAB_TOKEN}",
        "GITLAB_URL": "${GITLAB_URL:-https://gitlab.com}"
      }
    }
  }
}
```

Never write a literal token into `.mcp.json`; the file is usually committed. Restart Claude Code after configuring.

## Calling conventions

- Most tools are action-based: one tool, an `action` string, and an `<action>_options` object.
- Projects are addressed by `project_path` (e.g. `"group/project"`). Exception: `manage_project_variable` takes `project_id` (ID or path).
- `mr_iid` is a string; `pipeline_id` and `job_id` are numbers.
- Every write action (create, update, accept, rebase, comment, trigger, retry, cancel, play, protect, Git Flow) returns an error unless `confirmed: true` is passed. Confirm with the user first, then pass it.

## MCP Tools

### Projects

| Tool | Parameters |
|------|-------|
| `list_projects` | `group_id` (required), `search` |
| `get_project` | `project_path` |

### Merge requests

| Tool | Actions and parameters |
|------|-------|
| `manage_merge_request` | `action`: list, get, create, update, accept, rebase, changes. `project_path`, `mr_iid` (all but list/create). Options: `list_options{state}` (opened/closed/merged/all), `create_options{source_branch, target_branch, title, description}`, `update_options{title, description, target_branch, state_event, labels, ...}`, `accept_options{squash, should_remove_source_branch, merge_when_pipeline_succeeds, merge_commit_message}`, `rebase_options{skip_ci}`, `changes_options{unidiff}` |
| `manage_merge_request_comments` | `action`: list, create. `project_path`, `mr_iid`, `comment_options{comment}` |
| `manage_merge_request_pipeline` | `action`: list, create. `project_path`, `mr_iid` |
| `get_mr_commits` | `project_path`, `mr_iid` |

### Pipelines and jobs

| Tool | Actions and parameters |
|------|-------|
| `manage_pipelines` | `action`: list, get, trigger. `project_path`, `list_options{status}`, `get_options{pipeline_id}`, `trigger_options{ref, variables}` |
| `manage_jobs_list` | `project_path`, `pipeline_id` (omit to list project jobs), `scope` (array: failed, running, ...), `include_retried` |
| `manage_job_actions` | `action`: get, cancel, retry, play. `project_path`, `job_id` |

`manage_job_actions` `get` returns job details (status, stage, timing, URL), not the job log. Open the job's web URL for the log.

### Repository

| Tool | Actions and parameters |
|------|-------|
| `manage_repository_files` | `action`: get_content. `project_path`, `file_path`, `ref` (all required) |
| `manage_commits` | `action`: list, search, get_details, get_comments, post_comment, get_merge_requests, get_refs. `project_path`, `commit_sha`, `ref` (required for list), `list_options{since (required, YYYY-MM-DD), until}` |
| `commit_operations` | `action`: cherry_pick, revert. `project_path`, `commit_sha`, `branch` |
| `manage_branch_protection` | `action`: protect, unprotect, list, get_protection. `project_path`, `branch_name`, `protection_options{push_access_level, merge_access_level}` (`"0"` none, `"30"` developer, `"40"` maintainer) |

### Git Flow

| Tool | Actions and parameters |
|------|-------|
| `gitflow_create_branch` | `action`: create_feature, create_release, create_hotfix. `project_path`, `create_options{feature_name \| release_version \| hotfix_version, base_branch, development_branch, production_branch}` |
| `gitflow_finish_branch` | `action`: finish_feature, finish_release, finish_hotfix. `project_path`, `finish_options{feature_name \| release_version \| hotfix_version, target_branch, delete_branch}`. Finishing opens merge requests; it does not merge. |
| `gitflow_list_branches` | `project_path`, `branch_type` (feature, release, hotfix, all) |

### Other

| Tool | Purpose |
|------|-------|
| `gitlab_search` | `action`: global, group, project. `query`, `scope` (projects, merge_requests, commits, blobs, issues, ...), `context{group_id \| project_id}` |
| `manage_project_variable` / `manage_group_variable` | CI/CD variables: list, get, create, update, remove (`project_id` / `group_id`, `key`, `value`, `protected`, `masked`) |
| `list_groups`, `list_group_users` | Groups and members |
| `list_user_contribution_events` | `username`, `since`, `until` |
| `manage_deploy_tokens`, `list_all_deploy_tokens` | Deploy tokens |

## CLI (fallback if MCP is not configured)

```bash
gitlab-cli list-projects --group-id mygroup
gitlab-cli list-mrs --project group/project --state opened
gitlab-cli get-mr --project group/project --mr 42
gitlab-cli create-mr --project group/project --source feature-x --target main --title "Feature" --description "..."
gitlab-cli comment-mr --project group/project --mr 42 --comment "LGTM"
gitlab-cli list-mr-pipelines --project group/project --mr 42
gitlab-cli accept-mr --project group/project --mr 42 [--squash] [--remove-source-branch]
gitlab-cli list-pipelines --project group/project --status failed
gitlab-cli trigger-pipeline --project group/project --ref main [--variables KEY=VALUE,KEY2=VALUE2]
gitlab-cli list-jobs --project group/project --pipeline 100 --scope failed
gitlab-cli get-job --project group/project --job 200
gitlab-cli retry-job --project group/project --job 200
gitlab-cli get-file --project group/project --file src/main.go --ref main
gitlab-cli list-commits --project group/project --ref main --since 2026-01-01
```

Flags on every command: `--env <path>` (load a .env with `GITLAB_TOKEN` and `GITLAB_URL`), `--output text|json`. `gitlab-cli help` lists all commands. The CLI has no Git Flow commands; use the MCP tools for those.

## Workflows

### MR check and merge
1. `manage_merge_request(action: "list", project_path: "group/project", list_options: {state: "opened"})`
2. `manage_merge_request(action: "get", project_path: "group/project", mr_iid: "42")`
3. `manage_merge_request_pipeline(action: "list", project_path: "group/project", mr_iid: "42")`: verify CI passed
4. `manage_merge_request_comments(action: "create", project_path: "group/project", mr_iid: "42", confirmed: true, comment_options: {comment: "Approved"})`
5. After user confirmation: `manage_merge_request(action: "accept", project_path: "group/project", mr_iid: "42", confirmed: true, accept_options: {should_remove_source_branch: true})`

### Failed pipeline
1. `manage_pipelines(action: "list", project_path: "group/project", list_options: {status: "failed"})`
2. `manage_jobs_list(project_path: "group/project", pipeline_id: 100, scope: ["failed"])`
3. `manage_job_actions(action: "get", project_path: "group/project", job_id: 200)`: details and web URL for the log
4. After user confirmation: `manage_job_actions(action: "retry", project_path: "group/project", job_id: 200, confirmed: true)`
