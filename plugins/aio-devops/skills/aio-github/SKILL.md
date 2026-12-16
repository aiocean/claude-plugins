---
name: aio-github
description: |
  GitHub pull request, issue, repository and file operations through the github-mcp MCP server (nguyenvanduocit/github-mcp, a different tool from the official `gh` CLI): list/get/create PRs, comment on a PR, approve a PR and optionally merge it, list/get/comment/close/reopen issues, list repos, get repo details, read a file at any ref. Use when the user gives a GitHub URL or asks to open a PR, post a PR comment, approve or merge a PR, triage or close an issue, or read a file from a GitHub repo. For reviewing the code in a PR use aio-code-review (single pass) or aio-review-deep (multi-agent, only when a deep review is asked for); for GitLab use aio-gitlab; for local branches and worktrees use aio-worktree.
when_to_use: github, github PR, create PR, open pull request, list PRs, get PR details, comment on PR, approve PR, merge PR, list issues, get issue, comment on issue, close issue, reopen issue, list github repos, github repo details, read file from github repo, github-mcp, github-cli
argument-hint: "owner/repo, PR or issue number, or action"
effort: low
---

# GitHub Skill

GitHub operations via [nguyenvanduocit/github-mcp](https://github.com/nguyenvanduocit/github-mcp). This is `github-mcp`, NOT the official `gh` CLI.

It covers 12 operations: repos (list, get), pull requests (list, get, create, comment, approve/merge), issues (list, get, comment, close/reopen) and file content. It has no tools for releases, branches, stars, forks, Actions or PR review comments on lines. If a request needs one of those and `gh` is installed, say so and ask before switching to `gh`.

## Environment

- Go: !`which go 2>/dev/null || echo "NOT INSTALLED"`
- github-mcp: !`which github-mcp 2>/dev/null || echo "NOT INSTALLED"`
- github-cli: !`which github-cli 2>/dev/null || echo "NOT INSTALLED"`
- GITHUB_TOKEN: !`[ -n "$GITHUB_TOKEN" ] && echo "SET" || echo "NOT SET"`
- MCP configured: !`cat .mcp.json 2>/dev/null | grep -q github-mcp && echo "YES" || echo "NO"`

## Install (only if NOT INSTALLED above)

Nothing installs automatically. Install with Go:

```bash
go install github.com/nguyenvanduocit/github-mcp@latest
go install github.com/nguyenvanduocit/github-mcp/cmd/github-cli@latest
```

Register the server. User scope keeps the token out of the repo:

```bash
claude mcp add --scope user --transport stdio --env GITHUB_TOKEN="$GITHUB_TOKEN" github -- github-mcp
```

Or a project `.mcp.json` that reads the token from the environment:

```json
{
  "mcpServers": {
    "github": {
      "command": "github-mcp",
      "env": {
        "GITHUB_TOKEN": "${GITHUB_TOKEN}"
      }
    }
  }
}
```

Never write a literal token into `.mcp.json`; the file is usually committed. `GITHUB_TOKEN` is a personal access token from https://github.com/settings/tokens. Restart Claude Code after configuring.

## MCP Tools

All numbers (`number`) are passed as strings.

| Tool | Parameters |
|------|-------|
| `github_list_repos` | `owner`, `type` (all/owner/public/private/member, default all) |
| `github_get_repo` | `owner`, `repo` |
| `github_list_prs` | `owner`, `repo`, `state` (open/closed/all, default open) |
| `github_get_pr_details` | `owner`, `repo`, `number` |
| `github_create_pr` | `owner`, `repo`, `title`, `head`, `base`, `body` (optional) |
| `github_create_pr_comment` | `owner`, `repo`, `number`, `comment` |
| `github_approve_pr` | `owner`, `repo`, `number`, `merge_method` (merge/squash/rebase; pass `""` to approve without merging) |
| `github_list_issues` | `owner`, `repo`, `state` (open/closed/all, default open), `include_body` (bool) |
| `github_get_issue` | `owner`, `repo`, `number` |
| `github_comment_issue` | `owner`, `repo`, `number`, `comment` |
| `github_issue_action` | `owner`, `repo`, `number`, `action` (close/reopen) |
| `github_get_file_content` | `owner`, `repo`, `path`, `ref` (optional branch/tag/SHA) |

**Merging:** the only merge path is `github_approve_pr` with `merge_method`. Always pass `merge_method`: the server reads it unconditionally, and omitting it returns a "Panic: interface conversion" result instead of approving. The tool submits an APPROVE review first, then merges, so it fails on your own PR (GitHub does not allow approving your own PR). Approving and merging are visible to others: confirm with the user before calling it.

## CLI (fallback if MCP is not configured)

```bash
github-cli list-repos --owner orgname
github-cli get-pr --owner org --repo project --number 42
github-cli create-pr --owner org --repo project --title "Feature" --head feature --base main --body "..."
github-cli create-pr-comment --owner org --repo project --number 42 --comment "Looks good"
github-cli approve-pr --owner org --repo project --number 42 [--merge-method squash]
github-cli list-issues --owner org --repo project --state open
github-cli comment-issue --owner org --repo project --number 10 --comment "Done"
github-cli issue-action --owner org --repo project --number 10 --action close
github-cli get-file --owner org --repo project --path src/main.go --ref main
```

Global flags: `--env <path>` (load a .env file with `GITHUB_TOKEN`), `--output text|json`. `github-cli <command> --help` lists a command's flags.

## Workflows

### PR follow-up (comment, approve, merge)
1. `github_list_prs(owner: "org", repo: "project", state: "open")`
2. `github_get_pr_details(owner: "org", repo: "project", number: "42")`
3. `github_create_pr_comment(owner: "org", repo: "project", number: "42", comment: "Feedback...")`
4. After user confirmation: `github_approve_pr(owner: "org", repo: "project", number: "42", merge_method: "squash")`

### Issue triage
1. `github_list_issues(owner: "org", repo: "project", state: "open")`
2. `github_get_issue(owner: "org", repo: "project", number: "10")`
3. `github_comment_issue(owner: "org", repo: "project", number: "10", comment: "Triaged")`
4. `github_issue_action(owner: "org", repo: "project", number: "10", action: "close")`
