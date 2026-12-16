---
name: aio-patch-anchor
description: |
  Find and navigate anchors in the extracted cli.js — wraps tools/cli-nav/{find-anchors,navigate,build-explorer}.cjs (acorn-based AST navigator). Used primarily for drift recovery when Claude version bumps shift the location of anchored patch points.
when_to_use: aio patch anchor, find anchor in cli.js, navigate cli.js, ast cli.js, drift recovery, find patch anchor, cli-nav, locate patch point, build cli explorer
argument-hint: "find [--kind=K] [--json] | navigate --find <string> | --fn <name> | --at <offset> | explorer"
effort: medium
---

# aio-patch-anchor — anchor discovery & AST navigation for cli.js

## Goal

Help write durable patches by surfacing structural / textual anchors in the extracted `dist/<arch>/cli.js`. Bridge between "I want to patch X" and "what's the invariant string near X I can anchor on".

## Usage

Every subcommand targets `dist/<arch>/cli.js`, where `<arch>` is `$ARCH` or, when unset, the host arch. Pass an existing cli.js path as the first argument to target another file.

```
/aio-claude-toolkit:aio-patch-anchor find [--kind=K] [--min=N]   # index invariant content-anchors (OTel names, prompt prose, tool descs)
/aio-claude-toolkit:aio-patch-anchor find --json                 # write dist/<arch>/anchors.json instead of printing
/aio-claude-toolkit:aio-patch-anchor navigate --find "<string>"  # enclosing fn + provenance of every occurrence of a string
/aio-claude-toolkit:aio-patch-anchor navigate --fn <name>        # callers + callees of a function
/aio-claude-toolkit:aio-patch-anchor navigate --at <offset>      # enclosing fn at a BYTE offset (not a line number)
/aio-claude-toolkit:aio-patch-anchor explorer [--out <html>]     # single-file HTML browser (default reports/<date>-cli-explorer.html)
```

`find` has no pattern argument: it indexes all anchors. To locate a specific string use `navigate --find`. `--kind` values: `otel-contract`, `ratelimit-contract`, `prompt-opening`, `tool-desc`, `reminder-template`, `directive-prose`, `prose`.

## Requires

- Scaffolded project (walk-up sentinel)
- `dist/<arch>/cli.js` already extracted (`aio-patch-extract` run before this)
- `node` (with `acorn`, `acorn-walk`, `eslint-scope` installed in `tools/cli-nav/node_modules/`)

If `tools/cli-nav/node_modules` is missing, anchor.sh runs `bun install` (preferred) or `npm install` in `tools/cli-nav/` first.

## Drift recovery workflow

1. Compile reports MISSING patch IDs.
2. For each missing ID, take a 3-5 word fragment of the patch's `old` field.
3. Run `/aio-claude-toolkit:aio-patch-anchor navigate --find "<fragment>"` to get its new offset and enclosing function. If the fragment no longer matches, shorten it or grep context: `rg -o '.{80}<fragment>.{80}' dist/<arch>/cli.js`.
4. Update `tools/pipeline/patches.json` `old` field with the surrounding invariant content.
5. Re-run `/aio-claude-toolkit:aio-patch-compile` (transitive — extract first if cli.js stale).

See `docs/repatching-playbook.md` (step-by-step re-anchoring recipe).

## Implementation

Invokes `${CLAUDE_PLUGIN_ROOT}/skills/aio-patch-anchor/scripts/anchor.sh "$@"`.
