---
name: aio-plan
description: |
  Synthesize discovery and dependency mapping into a step-by-step implementation plan via planner agent. Step 3 of the codeflow discover → map → plan trio (after aio-discover and aio-map).
when_to_use: plan implementation, how should I implement, approach, strategy, plan feature, plan refactor, implementation plan, design approach, task breakdown, execution plan, feature planning
effort: high
argument-hint: "Feature or refactor to plan implementation for"
---

# Plan — Implementation Planning

## Environment
- GitNexus: !`npx gitnexus status 2>/dev/null && echo "AVAILABLE" || echo "NOT INSTALLED"`

Synthesize discovery and mapping results into a concrete, actionable implementation plan.

## Prerequisites

- Run `/aio-discover` and `/aio-map` first (or have equivalent understanding)
- GitNexus indexed (`npx gitnexus analyze`) for convention/duplication checks

## Workflow

### Step 1: Duplication check (GitNexus)

Search if similar features already exist using the GitNexus MCP `query` tool:

```
query("similar feature or pattern")
```

Prevents building what already exists.

### Step 2: Convention check (GitNexus)

Search for existing patterns to follow:

```
query("how are [similar things] implemented")
```

Examples: "tauri command structure", "hook cleanup pattern", "error handling in rust"

### Step 3: Context enrichment (GitNexus)

For each file you plan to modify, get full context:

```
context(file)
```

This reveals dependencies, dependents, and all symbols — helps identify:
- Functions that will be affected by your changes
- Files that import the file you're changing (blast radius)
- Existing symbols you can reuse instead of creating new ones

For the most critical change, check impact:

```
impact(file)
```

### Step 3b: Check the data model

If the state the feature touches is a struct of optional fields or flags that allow combinations that can never happen, plan the model change first, as T1 (an enum or tagged union with one variant per real state). Agents and humans then build the rest on a model that cannot represent a bad state; on a loose model they produce code that works but spreads state checks everywhere.

### Step 4: Write the plan

Split the work into tasks numbered T1..Tn. **Each task is one commit a person can review in one sitting** (aio-code-review's small-CL sizes: around 100 lines is fine, around 1000 is too many). A task too large to review splits by stacking, by layer or by feature. Several tasks may share a branch; each commit still stands alone. The numbers let a reviewer accept, reject or reorder a task by ID.

```
## Plan: [Feature/Fix Name]

### Goal
[One sentence: what and why]

### Discovery Summary
[Key findings from /aio-discover]

### Approach
[High-level strategy: which layer handles what]

### Changes

#### T1. `file path` — [what changes]
- [ ] Add/modify function `X` to do Y
- [ ] Update type `Z`
- Reason: [why this file]
- Review: [what the reviewer checks, and the command that verifies it]

#### T2. `file path` — [what changes]
- [ ] ...

### Risks
- **[Risk]**: [Mitigation]

### Convention Check
- Follows: [existing pattern found]
- Deviates: [if any, with justification]

### NOT Doing
[Explicitly list out-of-scope items]
```

### Step 5: Create baseline

Run `/aio-snapshot` before starting implementation.

### Step 6: Execution handoff

Show the plan to the user and wait for approval. Then hand the approved T1..Tn plan straight to an execution strategy; it is already the detailed plan, so do not re-plan it:

| Strategy | When | Skill to invoke |
|----------|------|----------------|
| **Subagent-driven** (recommended for complex) | Multi-file, 5+ steps | `/superpowers:subagent-driven-development` — fresh agent per task with inter-task reviews |
| **Inline execution** | Simple, 2-4 steps | `/superpowers:executing-plans` — batched tasks in current session |
| **Manual** | User wants control | Hand the plan to the user |

For both automated strategies, the plan transitions through:
```
/aio-plan → /superpowers:subagent-driven-development or /superpowers:executing-plans (execute)
          → /superpowers:verification-before-completion (verify)
          → /superpowers:finishing-a-development-branch (wrap up)
```

### Re-anchoring Protocol

**Before starting each task** in the plan, re-anchor to prevent context drift and scope creep:

1. **Re-read the plan** — go back to the Step 4 plan document and re-read the current task's specification (file path, changes, reason)
2. **Check scope** — ask: "Does what I'm about to do match exactly what the plan says?" If you've drifted into adjacent concerns, stop and refocus
3. **Verify assumptions** — if significant time has passed or multiple tasks are done, re-run `context(file)` on the file about to be changed to catch any changes from prior tasks
4. **No unplanned changes** — if you discover something that needs fixing but is NOT in the plan, document it as a follow-up item in the "NOT Doing" section. Do not act on it.

**When to re-anchor** (mandatory):
- Before each numbered task in the Changes section
- After any interruption or context switch
- After a subagent returns results (verify it stayed on-plan)
- When you catch yourself thinking "while I'm here, I should also..."

Re-anchoring adds ~10 seconds per task but prevents the #1 cause of plan failure: gradual scope creep where each task drifts slightly until the final result doesn't match the original intent.

## Principles

- Each business logic exists in ONE place only (SSOT)
- Logic that doesn't need UI goes in backend
- No workarounds — find root cause
- Every change must be easy to iterate on
- Don't add what isn't needed
