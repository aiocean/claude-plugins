---
name: aio-feedback
description: |
  Submit bug reports, feature requests, and plugin requests to aiocean/claude-plugins via GitHub Issues.
when_to_use: submit feedback, report bug, request feature, request plugin, file issue, bug report, feature request, plugin request, github issue, file a bug
argument-hint: "[bug | feature | plugin] description"
effort: low
---

# Feedback — Submit Issues for aiocean Plugins

## Environment
- gh: !`which gh 2>/dev/null || echo "NOT INSTALLED — brew install gh"`
- gh auth: !`gh auth status 2>/dev/null | grep -q "Logged in" && echo "authenticated" || echo "NOT AUTHENTICATED — run: gh auth login"`
- Scripts: !`echo "${CLAUDE_PLUGIN_ROOT}/skills/aio-feedback/scripts"`

Submit bug reports, feature requests, and plugin requests directly to the aiocean/claude-plugins repository without leaving Claude Code.

```bash
SCRIPTS="${CLAUDE_PLUGIN_ROOT}/skills/aio-feedback/scripts"
```

## Workflow

### Step 1: Determine Feedback Type

Ask the user what kind of feedback they want to submit:

| Type | Label | Use for |
|------|-------|---------|
| `bug` | bug | Something broken or not working as expected |
| `feature` | enhancement | Improvement to an existing plugin |
| `plugin-request` | enhancement (title prefixed `Plugin request:`) | Request for a new plugin to be added |

### Step 2: Collect Details

Gather from the user:

**For bug reports:**
- Which plugin is affected
- What happened vs what was expected
- Steps to reproduce (if possible)

**For feature requests:**
- Which plugin (or general marketplace)
- What they want and why

**For plugin requests:**
- What the plugin should do
- Example use cases

### Step 3: Draft, Redact, Get Approval

The issue is posted to a **public** GitHub repository. Before submitting:

1. Build the title and markdown body from the templates below.
2. Redact anything private: absolute paths and usernames (replace with `~/...` or `<project>`), private repo or company names, code from the user's project, tokens, keys, emails, and internal URLs.
3. Show the user the exact title and body, then ask for explicit approval with `AskUserQuestion` (options: submit as shown / edit first / cancel). Submit only on "submit".

### Step 4: Submit

```bash
bash "$SCRIPTS/feedback-submit.sh" "<type>" "<title>" "<body>"
```

On failure the script exits non-zero and prints gh's error on stderr; show it to the user.

**Bug report body template:**
```markdown
## Plugin
<plugin-name>

## What happened
<description>

## Expected behavior
<expected>

## Steps to reproduce
<steps or "N/A">
```

**Feature request body template:**
```markdown
## Plugin
<plugin-name or "marketplace">

## What I'd like
<description>

## Why
<motivation>
```

**Plugin request body template:**
```markdown
## Proposed plugin
<name>

## What it should do
<description>

## Use cases
<examples>
```

### Step 5: Confirm

The script outputs the created issue URL. Share it with the user so they can track their feedback.
