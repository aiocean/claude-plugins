---
name: aio-code-review
description: |
  Single-pass code review with an LGTM verdict, plus the Google eng-practices playbook it applies — reviewer (8-dimension checklist, when to approve, severity-labeled comments, handling pushback) and PR/CL author (CL descriptions, splitting changelists, responding to comments). The default skill for "review my PR / review this diff / is this safe to merge". Optional opt-in multi-agent workflow (profile the project's tooling and conventions, mechanical + semantic tracks, verified findings) when the user asks for it. For a deep parallel fleet review (security / architecture / performance agents) use aio-review-deep; for a quick pre-commit check against the snapshot baseline use aio-review-quick; for PR operations (create, merge, comment, list) use aio-github.
when_to_use: code review, review my pr, review this pr, review mr, review my diff, review this diff, diff review, is this safe to merge, lgtm, lgtm threshold, should I approve, approve pr, review comments, nit comment, pr description, cl description, split pr, split changelist, respond to review, review pushback, hotfix review, emergency review, CL author, PR author, merge request review, code health, review workflow
argument-hint: "PR/diff ref, or role (reviewer | author), or tier (lean | standard | maximal) for the opt-in workflow"
effort: medium
---

# Code Review

A **CL** (changelist) is one self-contained change under review — equivalent to a PR / MR. **LGTM** = "Looks Good to Me" (reviewer's approval). **Nit:** = optional polish, won't block.

This skill does two things:

- **Runs a review** — a single-pass review of a diff/PR ending in an LGTM verdict (the default when there's code in front of you). An opt-in multi-agent workflow exists for when the user asks for it. See **Run a review** below.
- **Coaches a role** — the reviewer / author playbook. It's the rubric every review applies *and* your reference for reviewing by hand.

Full principles and rationale: `references/01-overview.md`.

**Which review skill:** this one for a normal "review my PR / diff" and for reviewer/author guidance. The user asks for a deep, fleet or parallel review → `aio-review-deep`. A quick pre-commit check of your own work against the snapshot baseline → `aio-review-quick`. PR operations (create, merge, list, comment) → `aio-github`. The built-in `/code-review` command is a correctness bug-hunt over the diff; use it when the user invokes it by name.

## Pick the lane first

| User signal | Lane | Start with |
|---|---|---|
| "review this PR / check my diff / is this safe to merge" (code is present) | **Run a review** | single-pass review below |
| "run the review workflow / multi-agent review with this skill" or a tier named (`lean` / `standard` / `maximal`) | **Run a review**, workflow mode | the opt-in workflow below |
| "how should I review / what do I look for / should I approve" (no diff, wants guidance) | **Reviewer** playbook | the 8-point checklist below |
| "writing a PR description / split my change / respond to review comments" | **Author** playbook | the author sections below |
| "is this an emergency / can we skip review" | either | the emergency section + `references/02-emergencies.md` |
| Unclear | ask once; default **Run a review** (single pass) if a diff exists, else **Reviewer** | — |

## Run a review

### 1. Scope the change

- **Local change** — `git diff --name-only <base>` for the changed files; note the base ref (working tree vs `HEAD`, or `origin/main...HEAD`).
- **GitHub PR** — review the PR's code, not whatever is checked out. Read it with `gh pr diff <n>` (files: `gh pr diff <n> --name-only`). To run the project's tools on it, check it out in a separate worktree so the user's checkout stays untouched:
  ```bash
  git worktree add --detach /tmp/pr-<n> && cd /tmp/pr-<n> && gh pr checkout <n> --detach
  BASE_REF=$(gh pr view <n> --json baseRefName -q .baseRefName)
  git fetch origin "$BASE_REF" && BASE=$(git merge-base "origin/$BASE_REF" HEAD)
  ```
  Remove it afterwards with `git worktree remove /tmp/pr-<n>`.

### 2. Single-pass review (default)

1. **Run the project's own checks, read-only.** Use the lint / type-check / test commands the repo configures (package.json scripts, Makefile, CI workflow). Only check-only modes: `prettier --check`, `cargo fmt --check`, `ruff format --check`, `gofmt -l`, linters without `--fix`. Never run a command that rewrites files. Run test suites one at a time.
2. **Read the diff in the reviewer sequence** (broad view → main parts → the rest) and apply the **8-dimension checklist** below, plus the conventions of the surrounding code.
3. **Verify each finding against the real code** before reporting it — open the file, confirm the line and the behavior. Drop anything you cannot confirm; a false positive erodes trust more than a missed nit.
4. **Report** in the eng-practices vocabulary — LGTM verdict against The Standard (approve | approve-with-comments | request-changes), blocking items vs `Nit:` / `Optional:` / `FYI:`, what's good, each comment about the code with a concrete fix.

### Agent-written diffs: set depth by how the code is verified

An agent writes code faster than anyone can read it, so decide where your attention goes before reading. Ask what checks this change besides you:

| The change | Depth |
|---|---|
| Matches a reviewed reference (a port, bindings, a protocol other implementations already pass) and a check compares its behavior against that reference | Read the parity check and the tests; sample the code. A bug found here usually lives in the reference: fix it there and re-run. |
| Clear spec, and tests, fuzzing or types catch the failure modes that matter | Main parts and tests in full; skim the rest. |
| Foundational code others build on, security or data handling, or no independent check | Every line. |

State the depth you chose and why in the report. A change with no independent check always gets every line.

Agents leave these defects even in code that passes its checks; look for each one:

- **Duplicated work** — the same computation or lookup done twice, or an existing helper re-implemented.
- **Special-cased fix** — the reported input is handled while the general cause stays.
- **One platform** — tested where the agent ran only; another OS, architecture, locale or timezone untouched.
- **User friction** — a new setting to configure, an extra setup step, a prompt that interrupts.
- **Churn** — moves and renames with no named reason, which grow the diff and hide the real change.

### 3. Opt-in: the multi-agent workflow

Run it only when the user asks for it (or names a tier) **and** the Workflow tool is available in this session. It costs many agents: at `standard`, 3 profile agents + one per detected tool + 6 lenses × up to 2 rounds + one verify agent per finding + 1 synthesis agent. State that estimate and confirm before launching.

It profiles the project (understanding · tooling · conventions, in parallel), runs a **Mechanical** track (the repo's tools in check-only mode) and a **Semantic** track (6 lenses covering the 8 dimensions plus house conventions), then **Consolidates**: dedup, adversarially verify every finding, severity-rank, LGTM verdict.

Run it by passing the script in `references/review-workflow.md` inline to the Workflow tool with `args = { scope, base, files, tier, diffCmd }` (`diffCmd` = `gh pr diff <n>` for a PR). Tiers: `lean` (quick spot-check), `standard` (default), `maximal` ("thorough / audit / spare no cost").

**Workflow tool not available** (subagent, or not enabled) → do the single-pass review above. For a parallel fleet review without the Workflow tool, point the user to `aio-review-deep`.

## The Standard (the senior principle — memorize)

**Approve a CL once it definitely improves the overall code health of the system, even if the CL isn't perfect.**

There is no "perfect" code, only *better* code. Seek continuous improvement, not polish. **Never approve a CL that *worsens* code health** — only emergencies justify that.

Underlying principles:
- Technical facts and data overrule opinions and personal preferences.
- The style guide is the absolute authority on style.
- Software design is almost never pure preference — weigh on engineering principles, not vibes.
- When no other rule applies, prefer consistency with surrounding code.

Deep dive: `references/reviewer-01-standard.md`.

## Reviewer — every review touches 8 things

These eight dimensions are your checklist in a single-pass review. The opt-in workflow's **Semantic** phase covers them with 6 lenses (naming, comments and docs share one lens; style is checked as consistency with house conventions).

1. **Design** — does the change belong here? Does it fit the system?
2. **Functionality** — does it do what was intended, and is that good for users? Think about edge cases, concurrency, UI impact.
3. **Complexity** — could it be simpler? Watch for **over-engineering** (solving problems the dev *speculates* might appear later).
4. **Tests** — present in the same CL (unless emergency), correct, useful, not over-complex. Tests are code; they must be maintainable too.
5. **Naming** — long enough to communicate, short enough to read.
6. **Comments** — explain *why*, not *what*. Different from documentation (which describes purpose/usage).
7. **Style** — the style guide is the absolute authority. Personal preferences → prefix `Nit:`. Style-only changes belong in a separate CL.
8. **Documentation** — READMEs and generated reference docs updated when behavior changes.

Plus three discipline points: read **every line** assigned to you (with documented exceptions for multi-reviewer CLs, and the depth table above for agent-written diffs); look at the broader **context** of the system; call out **good things**, not only defects — reinforcement teaches as much as critique.

Deep dive: `references/reviewer-02-what-to-look-for.md`.

## Reviewer — sequence (don't waste your own time)

1. **Broad view** — does the change make sense at all? If not, say so courteously and immediately; suggest what the author should have done instead. Don't waste their next-CL effort by staying silent.
2. **Main parts first** — find the file(s) carrying the major logic; review those first. Send any major design comments **immediately** — much of the rest may disappear once the design changes.
3. **The rest** — walk remaining files in a logical order (often tool order, or tests-then-code).

Deep dive: `references/reviewer-03-navigating-cl.md`.

## Reviewer — speed

- **Respond within one business day** when not in focused work. Team velocity > individual velocity.
- **Don't interrupt your own deep work.** Wait for a natural break — getting back into flow costs more than the author's wait.
- **LGTM-with-comments** to unblock when remaining items are trusted to the author or are clearly optional — especially across time zones.
- **Large CL → ask to split** before reviewing. If it truly can't be split, at least send broad design comments now so the author isn't blocked.

Deep dive: `references/reviewer-04-speed.md`.

## Reviewer — writing comments

- **Be kind.** Comment on the *code*, not the *developer*.
  - Bad: *"Why did **you** use threads here when there's obviously no benefit…"*
  - Good: *"The concurrency model adds complexity without a performance benefit that I can see. Best to keep this single-threaded."*
- **Explain why** — your intent, the principle, how the suggestion improves code health. Reasoning helps the author internalize, not just patch.
- **Label severity** so the author can prioritize:
  - `Nit:` — minor; technically you should fix it but it won't move the needle.
  - `Optional:` / `Consider:` — good idea, not required.
  - `FYI:` — future thought, not for this CL.
- **If the author has to explain code in the review tool, ask them to fix the code or add an in-code comment.** Review-tool explanations don't help future readers; the code does.

Deep dive: `references/reviewer-05-writing-comments.md`.

## Reviewer — handling pushback

- **First, ask if they're right.** They're often closer to the code than you are. If their point holds up on code-health grounds, drop the issue and tell them so.
- If they're not, explain again — acknowledge what they said, restate your reasoning, stay polite. Improving code health happens in small steps; a few rounds is fine.
- **Don't accept "I'll clean it up later."** It almost never happens — the dev moves on, the issue gets lost. Insist on cleanup *now*. If it truly must wait, file a bug, assign it to the author, and add a TODO referencing the bug.
- Persistent conflict → **escalate** (TL, maintainer, eng manager). Don't let the CL rot because two people can't agree.

Deep dive: `references/reviewer-06-handling-pushback.md`.

## Author — writing the description

Every description must answer **what** changed and **why**.

- **First line**: short, focused, **imperative** — *"Delete the FizzBuzz RPC and replace it with the new system"*, not *"Deleting…"*. This line stands alone in version-control history summaries.
- **Body**: the problem being solved, the chosen approach, known shortcomings, links to bugs / benchmarks / design docs. Inline enough context that future link-rot doesn't destroy the meaning.
- *"Fix bug."* / *"Phase 1."* / *"Add patch."* are **not** descriptions.
- **Re-read before submitting** — the CL may have changed significantly during review.

Deep dive: `references/author-01-cl-descriptions.md`.

## Author — keep CLs small

**One self-contained change.** ~100 lines is usually fine; ~1000 is usually too large; file count also matters (200 lines spread across 50 files is often too much). Small CLs review faster, review more thoroughly, introduce fewer bugs, are easier to merge and roll back, and waste less work when rejected.

Splitting strategies:
- **Stack** — write a small CL, send for review, immediately start the next based on it.
- **By files** — proto change separate from code change; code separate from config.
- **Horizontal** — split by stack layer (client / API / service / model) using shared stubs.
- **Vertical** — split by feature (multiplication / division) as parallel tracks.

Rules:
- **Refactorings go in separate CLs** from feature/bug changes.
- **Tests stay in the same CL** as the behavior change. Independent test additions/refactors can stand alone.
- **Don't break the build** between stacked CLs.

Deep dive: `references/author-02-small-cls.md`.

## Author — handling reviewer comments

- **Don't take it personally.** The goal is the codebase, not you. Never reply in anger — walk away if needed.
- **First question to yourself**: do I understand what the reviewer is asking? If not, ask for clarification before reacting.
- If the reviewer didn't understand the code → **fix the code** (or add an in-code comment). Don't explain only in the review tool — future readers won't see that.
- Disagree **collaboratively**, never combatively:
  - Bad: *"No, I'm not going to do that."*
  - Good: *"I went with X because of [pros/cons] with [these tradeoffs]. My understanding is Y would be worse because [reasons]. Are you suggesting Y better serves the original tradeoffs, that we weigh tradeoffs differently, or something else?"*

Deep dive: `references/author-03-handling-comments.md`.

## Emergencies (rare)

A real emergency is **small** AND one of: rescues a major launch, fixes a prod bug significantly affecting users, handles a pressing legal issue, closes a major security hole.

**Not** emergencies: ship-this-week-not-next, the dev has worked on this for ages, reviewers in another timezone, end-of-Friday, soft deadline, rolling back a build break.

In a real emergency, the reviewer prioritizes **speed and correctness-of-fix** above all else, and the CL jumps the queue. **After** the emergency, give the CL a thorough post-review.

A **hard deadline** = something disastrous happens if missed (contractual obligation, marketplace failure, once-a-year hardware ship window). Most deadlines are soft and don't justify cutting corners.

Deep dive: `references/02-emergencies.md`.

## Resolving conflicts (either role)

1. Try to reach consensus using the principles above as common ground.
2. Hard? Move to face-to-face or video — record the outcome as a CL comment for future readers.
3. Still stuck → **escalate** (TL, maintainer, eng manager). **Never let a CL sit because two people can't agree.**
