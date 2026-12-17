::install-command
/plugin install aio-codeflow@aiocean-plugins
::

# aio-codeflow

**A complete code-development workflow for Claude Code — from first exploration to merged PR.**

Most AI coding tools are reactive: you describe a problem, they attempt a fix, you iterate in the dark. aio-codeflow is structured differently. It treats software development as a sequence of distinct phases — discover, map, plan, snapshot, implement, review, debug, document — where each phase produces a precise output that feeds the next. The result is a workflow where Claude understands your codebase before touching it, plans before coding, and validates before claiming done.

## Why this plugin?

Four problems motivated this plugin.

**Understanding precedes correctness.** Changes made without knowing the codebase tend to break callers, duplicate existing logic, or fight the framework. Every skill in this plugin that touches code first runs semantic search and symbol analysis via GitNexus. Discovery is not optional — it is built into the workflow.

**Planning and implementation are different cognitive modes.** aio-plan produces a written, scope-bounded plan before a single file is edited. That plan names the exact files, the exact functions, and the explicit non-goals. This separation prevents the most common failure mode: gradual scope creep where each small drift compounds until the final change doesn't match the original intent.

**Review should be adversarial, not ceremonial.** aio-review-deep dispatches a fleet of specialized agents in parallel — security reviewer, verifier, quality analyst, architect — each seeing the same GitNexus blast-radius data, then a critic meta-reviewer challenges every finding for false positives and missed blind spots. This is structurally different from asking Claude to "review this file."

**Root cause before patch.** aio-debug enforces a circuit-breaker: three failed fix attempts without a new strategy triggers an explicit pause, a re-read of all evidence, and an architectural question before any fourth attempt. Debugging by guessing is not allowed.

## Installation

```bash
# Add the marketplace (one-time)
/plugin marketplace add aiocean/claude-plugins

# Install the plugin
/plugin install aio-codeflow@aiocean-plugins
```

## Workflow

The 9 skills form two primary pipelines that share infrastructure (GitNexus for semantic search, LSP for type-precise analysis):

```
FEATURE DEVELOPMENT PIPELINE
─────────────────────────────
npx gitnexus analyze ──► aio-discover ──► aio-map ──► aio-plan ──► aio-snapshot
(index once)             (find code)   (structure)   (write plan)  (baseline)
                                                                         │
                                                                   [ implement ]
                                                                         │
                                                    aio-review-quick ◄──┘
                                                         │
                                                 aio-review-deep  ──► merge


BUG / STUCK PIPELINE
──────────────────────
aio-rubber-duck ──► aio-debug ──► aio-code-review ──► merge
(articulate)       (4-phase fix)    (validate)


DOCUMENTATION PIPELINE
───────────────────────
npx gitnexus analyze ──► aio-doc-writer
(index)                  (write all docs from knowledge graph)
```

## Skills

### aio-discover

> "discover", "find code", "how does X work", "where is", "what handles", "explore code"

Step 1 of the discover -> map -> plan trio. Runs 3-5 parallel semantic searches against the GitNexus knowledge graph to locate all relevant files before any implementation begins. Returns a scored discovery map: highly relevant files (similarity >0.65), related context (0.55-0.65), and a key insight summarizing what the codebase reveals about the area. Always ends with a prompt to continue to aio-map.

### aio-map

> "map dependencies", "blast radius", "who calls this", "trace references", "call graph"

Step 2. Takes the files from aio-discover and builds a full structural picture: symbol inventory, import graph, dependent files, and blast radius. Uses GitNexus `context` and `impact` for fast file-level analysis, then LSP `lsp_find_references` and `lsp_hover` for function-level precision. LSP is authoritative when the two sources disagree. Output is a dependency graph and explicit blast radius — which files break if you change this function.

### aio-plan

> "plan implementation", "how should I implement", "approach", "plan feature", "task breakdown"

Step 3. Synthesizes discovery and mapping into a scope-bounded implementation plan. Before writing anything, it checks GitNexus for existing implementations (to prevent duplication) and existing conventions (to match patterns). The plan names exact files, exact functions, explicit risks, and an explicit NOT Doing section. After approval, it hands off to subagent-driven execution for multi-file changes or inline execution for simpler ones. Includes a re-anchoring protocol: before each task, re-read the plan and verify scope has not drifted.

### aio-snapshot

> "create snapshot", "baseline", "before I start coding", "save state"

A lightweight prerequisite for aio-review-quick. Runs `npx gitnexus analyze` to record the current codebase state as a baseline. After implementation, aio-review-quick uses `detect_changes()` against this baseline to enumerate exactly what was added and modified — which functions, which files — rather than relying on git diff alone.

### aio-review-quick

> "check my changes", "before I commit", "validate changes", "post-implementation review", "pre-commit check"

A fast post-implementation sanity check, calibrated for single-developer review before committing. Runs GitNexus change detection against the snapshot baseline, duplication search for any new code blocks (flagging similarity >0.75), convention check, and LSP type diagnostics. Output is a structured checklist: logic in correct layer, no duplicated business logic, proper fix not a workaround, easy to change tomorrow. For deeper review before merging, escalate to aio-review-deep.

### aio-review-deep

> "deep review", "before merge", "multi-agent review", "security + architecture review", "fleet review"

A full pre-merge gate. Dispatches parallel specialized agents — security reviewer (OWASP Top 10, secrets scan), verifier (fresh test and type-check output), quality analyst (logic, coupling, SOLID), architect (when changes cross 3+ modules). Each agent receives the full GitNexus context: symbol inventory, dependency graph, blast radius, and pattern consistency analysis for the changed files. A critic meta-reviewer runs last: it receives all findings, eliminates false positives, calibrates severity, and produces a final APPROVE / REQUEST CHANGES / COMMENT verdict with a confidence score. Domain-specific skills (golang-mastery, react-minimal-effects, xstate) are auto-invoked when their languages or frameworks are detected.

### aio-debug

> "debug", "fix bug", "investigate error", "not working", "failing test", "root cause"

A four-phase debugging orchestrator: Understand Context (reproduce the report yourself, aio-discover, aio-map for cross-module bugs) -> Investigate Root Cause (systematic-debugging) -> Implement Fix (TDD: red-green-refactor; a fix you cannot explain is reverted) -> Verify and Review (verification-before-completion + aio-code-review). The iron law: no code changes before root cause is confirmed with evidence. The circuit breaker: after three failed fix attempts, execution stops, all attempts are summarized, the architecture is questioned, and the user chooses a fundamentally different approach before any fourth attempt. A table in the skill maps bug complexity to which phases to use at full depth.

### aio-rubber-duck

> "rubber duck", "be my rubber duck", "let me explain", "I'm stuck", "help me think", "talk me through"

Role inversion: Claude becomes the duck, not the solver. The user narrates their problem step by step; Claude asks one probe at a time to surface the assumption that is hiding the bug. It does not read files, run tools, or propose hypotheses unless the walk-through and five probes produce no insight — at which point it breaks character explicitly and offers a handoff to aio-debug. Useful when you already have more context than any tool but need to externalize your reasoning. When rubber duck succeeds, handoffs are precise: clear small fix -> write it; large or risky fix -> aio-debug; architectural doubt -> aio-plan; needs validation -> aio-review-quick.

### aio-doc-writer

> "analyze codebase", "document architecture", "generate docs", "what does this codebase do", "module docs"

Architecture documentation powered by the GitNexus knowledge graph and LSP. Oracle (Claude acting as sole author) reads the graph — clusters, hubs, execution flows, dependency edges — enriches with LSP type information and direct source reading, then writes all documentation from scratch. Output includes per-module docs with design rationale, failure modes, blast radius, and safe-change guidance; a CODEBASE_MAP.md index; and an interactive D3 graph viewer (graph.html). Every non-trivial claim carries an inline `path:line` evidence citation and a confidence rating. Unknown things are written as Unknown with a concrete verification step — never as confident assertions.

## Example end-to-end scenarios

### Adding a new feature

```
You: ! npx gitnexus analyze
     → indexes codebase, builds knowledge graph

You: /aio-discover "how does authentication work"
     → finds auth files, scores by relevance, outputs map

You: /aio-map src/auth/session.ts src/middleware/auth.ts
     → dependency graph, blast radius per function

You: /aio-plan "add OAuth2 provider support"
     → scoped plan with file list, risks, NOT Doing section

You: /aio-snapshot
     → baseline recorded before implementation

    [ implement the plan ]

You: /aio-review-quick
     → change detection vs baseline, duplication check, type diagnostics

You: /aio-review-deep
     → fleet review before merge, security + architecture + critic
```

### Debugging a regression

```
You: /aio-rubber-duck "payments fail intermittently but I can't find why"
     → Claude prompts narration, one probe at a time
     → you realize the currency converter is called before locale is set

You: /aio-debug "currency converter called before locale initialization"
     → reproduces the bug, finds the root cause, writes failing test, applies fix,
       runs verification, reviews the diff, returns clean report
```

### Onboarding to a new codebase

```
You: ! npx gitnexus analyze --embeddings
     → indexes 13-language codebase, generates cluster files

You: /aio-doc-writer
     → writes CODEBASE_MAP.md, per-module docs, graph.html
     → every claim has path:line evidence and confidence score
```

## Prerequisites

- **Node.js >= 18** — required by GitNexus
- **GitNexus** — installed automatically via `npx gitnexus analyze` on first use; MCP server configured via `npx gitnexus setup` (details in [GitNexus setup](#gitnexus-setup))
- **LSP servers** — configure language servers for your project's language stack for aio-map, aio-review-quick, and aio-doc-writer to use LSP-precision analysis
- **oh-my-claudecode** — aio-review-deep dispatches OMC agents (security-reviewer, verifier, code-reviewer, critic); install OMC to unlock its full parallel review

## GitNexus setup

GitNexus indexes a codebase into a knowledge graph (symbols, imports, calls, functional clusters, execution flows) with hybrid BM25 + semantic search. It runs locally: no database, Docker, or API key. aio-discover, aio-map, aio-plan, aio-snapshot, aio-review-quick, aio-review-deep, and aio-doc-writer read this graph.

```bash
npx gitnexus --version                      # installed? (npx fetches it on first use)
npx gitnexus status                         # index status for this repo
npx gitnexus list                           # every indexed repo
npx gitnexus analyze --embeddings           # index; skips when the git commit is unchanged
npx gitnexus analyze --embeddings --force   # full rebuild
npx gitnexus clean                          # delete this repo's index (add --all --force for every index)
```

Always pass `--embeddings`: semantic search is the main value, and the vectors (snowflake-arctic-embed-xs) are generated locally. Add `--skills` to also generate per-area skill files into `.claude/skills/generated/`.

**Expose it over MCP** with `npx gitnexus setup`, or by hand:

```bash
claude mcp add gitnexus -- npx -y gitnexus@latest mcp
```

The index lives in `.gitnexus/` (GitNexus adds it to `.gitignore`; add it yourself if it does not) and `~/.gitnexus/registry.json` maps repo names to index paths, so one MCP server serves every indexed repo.

### Refresh the index from git hooks

Optional. Use git hooks only, refresh only on `master`, and run in the background behind a lock so git stays responsive. Install the snippet as `post-commit`, `post-merge`, and `post-checkout` in `.git/hooks/` and `chmod +x` each:

```bash
repo_root=$(git rev-parse --show-toplevel 2>/dev/null)
branch=$(git rev-parse --abbrev-ref HEAD 2>/dev/null)

if [ "$branch" = "master" ] && [ -n "$repo_root" ] && command -v npx >/dev/null 2>&1; then
    nohup sh -c '
        cd "$1" || exit 1
        lockdir=".git/gitnexus-refresh.lock"
        if mkdir "$lockdir" 2>/dev/null; then
            trap "rmdir \"$lockdir\"" EXIT
            npx gitnexus analyze --embeddings >> .git/gitnexus-hooks.log 2>&1
        fi
    ' sh "$repo_root" >/dev/null 2>&1 &
fi
```

Check it: on a non-`master` branch no `.git/gitnexus-hooks.log` appears; on `master` the log is created or appended. Hooks live in `.git/hooks/` and are not shared by commit.

### Troubleshooting

| Problem | Fix |
|---|---|
| `npx gitnexus: command not found` | Install Node.js >= 18 |
| Analysis looks stuck | Large codebases take time; add `--verbose` to watch progress |
| `status` shows stale | Re-run `npx gitnexus analyze --embeddings` |
| Index exists but queries come back empty | The git commit is unchanged; rebuild with `--force` |
| MCP tools missing | Re-run `npx gitnexus setup` or add the server by hand |
| Embeddings slow | Normal on the first run; keep them on |
| Start fresh | `npx gitnexus clean`, then `npx gitnexus analyze --embeddings` |
| Hook refresh not running | Confirm you are on `master`, the hook is executable, and read `.git/gitnexus-hooks.log` |
