---
name: aio-make-it-work
description: |
  Assess an existing app or codebase, prioritize product gaps against architecture
  work, and plan each feature using Make it work, Make it right, Make it fast later.
  Use for “đánh giá app hiện tại”, roadmap reviews, implementation, refactoring
  decisions, and deciding whether optimization is justified.
when_to_use: |
  make-it-work, make it right, make it fast later, assess this app, what to build next,
  architecture tradeoffs, overengineering, đánh giá dự án, ưu tiên gì, nên dừng gì, tối ưu sau
effort: high
---

# Make it work. Make it right. Make it fast later.

**Spend the next hour on the most important unmet user outcome.** For each
feature, find the first promise the product cannot yet keep. Work on that first.
A feature that works correctly, is maintainable and meets its requirements is
done. It may never need a performance project.

## Choose the job before touching the code

- **“Assess this app”, “đánh giá app hiện tại”, “what should we do next?”**
  Review the product **and** its architecture. Deliver a prioritized decision and
  an actionable plan for each material feature. Stay read-only. Do not turn the
  review into a commit, a board update, a benchmark campaign, or a request to
  choose between chores.
- **“Plan this feature.”** Trace its path through the existing system. Give the
  smallest useful sequence of changes and observable acceptance checks.
- **“Implement / fix this.”** Carry the requested behavior through verification.
  Use the priorities below inside the requested scope. Do not substitute another
  backlog item for the user's task.
- **“Refactor / optimize this.”** The user has selected the work. Establish what
  must remain true, then start at Right or Fast as appropriate.

Use the user's language. A short prompt calls for judgment about the project.
Do not require the user to inventory the app or choose a review format first.

## How to decide what comes first

Apply this order when several tasks compete. Explain exceptions with evidence.

1. **Protect the user.** Address data loss, wrong results, broken access boundaries,
   and hard requirements that make the intended use impossible. A prototype
   cannot excuse harm. A real-time deadline can belong here.
2. **Unblock the main journey.** Prefer a missing step that prevents completion
   over polishing a step that already works. Follow prerequisites first. If a
   design flaw blocks several flows, fix the smallest shared cause first.
3. **Make working behavior dependable.** Handle real failure, retry, recovery and
   consistency problems. Improve ownership and interfaces where they make the
   next required change safer or simpler.
4. **Defer speculative work.** Name the abstraction, rewrite, cache or performance
   experiment to pause. Give a concrete condition for reopening it.

Within a tier, weigh who is affected, how often, the cost of failure, available
workarounds and how much other work depends on it. Use effort to break close
ties. When a consequential fact is unknown, put the cheapest decisive check
ahead of an expensive fix. A board lane, recent commit, large file or passing
suite alone cannot decide priority.

## Assess an existing app

### 1. Reconstruct the product from the user's seat

Identify the intended users and the jobs they came to finish. Read the product
description, entry points, reported problems and current implementation. Map
the principal journeys, including normal completion, interruption and recovery.
Look for missing transitions even when there is no ticket for them.

For each material feature, write one observable promise. For example, “I can
abandon a draft without creating a record, then send once and find exactly one
conversation after reconnecting.” Trace the action through the UI or API,
state owner, persistence or external effect, and back to what the user sees.

Use a safe representative run or focused check when it resolves a real
uncertainty. Start with existing evidence. Avoid blocking other work with a full
build for a question a smaller check can answer. Respect project checks before
shipping changes. Keep these evidence levels distinct:

- **Observed** — name the action, environment and result actually witnessed.
- **Inferred** — cite the implementation path and what it predicts.
- **Unknown** — say what was not exercised and the precise check that resolves it.

A passing host test says nothing by itself about keyboard focus. If the GUI is
unavailable, continue with a bounded assessment. Never turn an open issue into
a reproduced bug, or an untested journey into a pass.

### 2. Review architecture through those same journeys

Ask where each decision belongs, which component owns the truth, what crosses
a boundary, and what happens if a request fails, repeats or arrives late.
Compare the cost of the next likely feature with the current design.

For each significant architectural finding, connect **specific evidence →
failure or change cost → smallest correction → behavior to preserve**. Identify
good boundaries worth keeping as well. Show a concrete example of duplication,
coupling, inconsistent state or fragile sequencing before proposing a split.
If a file is long but the change is localized, leave it alone.

Compare recent engineering effort with unresolved user outcomes. Identify
what has paid off, what was done too early, and what is missing. Explain the
opportunity cost. A build improvement can be justified when it unblocks daily
delivery. A fast build does not establish a responsive app. Check whether a
past decision addressed a real constraint before judging it in hindsight.

### 3. Return a decision and a plan

Lead with the most important gap, its consequence, and the **first action**.
Explain why it outranks the strongest alternative. If nothing is broken, say
which journeys are verified and where uncertainty remains. Avoid invented
scores and a single global “mostly done” verdict.

Give a compact map of the features reviewed. For each, show the user promise,
evidence and confidence, architectural cause or uncertainty, current stage,
and priority. Group closely related work when it shares a cause. Account for
features that already meet the bar without manufacturing work for them.

For **every feature needing action**, show the sequence explicitly. Use one
row per feature with Work, Right and Fast later columns, or a short block with
those three labels. Put the features in execution order. If space is tight,
combine the map and plan, keeping evidence and the three decisions visible.
A global list of priorities alone leaves the next implementer guessing.

For each feature fill in:

- **Work** — describe the first concrete change or investigation, where it
  belongs, what it depends on, and the user action that proves success.
- **Right** — name the invariant, a failure case, the smallest design change
  needed and a targeted regression check. Say what can stay as it is.
- **Fast later** — state “defer” and the symptom or requirement that would
  reopen it. If already justified, name the workload, baseline, metric and
  acceptance target. No invented budget or compulsory benchmark.

Before sending, check that someone could take each item directly into a
work session. Replace “improve error handling” with the event to simulate,
the state to preserve and how to check it. Distinguish a verified dependency
from two tasks that merely touch the same screen.

Close with **Now / Next / Stop or defer**. Name the first task someone can
start immediately, the dependency that unlocks the next, and what should stop
consuming time. Give deferred work a reason and a reopening trigger. Separate
repository housekeeping from product priorities. End with the decision when
the evidence is sufficient.

## Carry out the three stages

### 1. Make it work — prove the whole path

Choose the smallest end-to-end slice that solves a real case. Reuse existing
mechanisms. Wire input to a real effect and observable result. A button with
a stubbed backend proves only the button. Exercise the path and compare actual
and expected results. If it fails, follow the first broken transition before
adding options, generalizing interfaces or tuning code.

**Move on when** the intended user can complete the representative task and
you can point to evidence. Keep any unverified part explicit.

### 2. Make it right — earn confidence in the change

Separate changing behavior from reorganizing code so a regression can be
traced. Check the failure modes that matter for this feature. Remove accidental
complexity introduced by the first pass. Keep a single owner for each decision.
Extract shared machinery when real callers need the same rule. Recheck the
original path and the relevant edge cases after each material change.

Then use the feature the way its user will, start to finish, outside the tests.
Note the friction no check catches: an extra step, a setting that is hard to
find or set, a dialog that interrupts, an error that does not say what to do
next. How the journey feels is part of the requirement. Each friction point
becomes a Right item with the user action that shows it fixed, or a stated
reason to leave it.

**Stop here** when behavior, reliability, maintainability, the journey as the
user experiences it and actual constraints are satisfied. If a correctness
check fails, return to the broken step. Do not delay delivery for hypothetical scale or a prettier architecture.

### 3. Make it fast later — require a reason to enter

A measured bottleneck, an explicit performance target, or a reported slowdown
justifies investigation. A report is a reason to reproduce and measure first.
Include hard latency, capacity or memory requirements in acceptance from day one.

1. Define the affected workload and user cost. Capture a baseline under
   representative conditions. Distinguish cold from warm and waiting from work.
2. Locate the expensive operation. State what observation would disprove the
   hypothesis. Change one thing at a time where practical.
3. Repeat under comparable conditions and recheck correctness. Report the
   improvement and any trade-off in complexity, memory or reliability.
4. Keep the simplest change that meets the requirement. Drop ineffective
   experiments. Stop when the constraint is met.

## Worked assessment — a chat client

Suppose the host tests pass, a user reports empty conversations, and code
inspection shows that “New” immediately requests a persistent session. The
GUI has not been exercised. The team also proposes splitting a large reducer
and adding another build cache.

**Now — draft lifecycle.** Empty records are plausible from the call path.
First open New twice, leave without sending, and compare the sidebar with
persisted records. This outranks a reducer split because it checks an unwanted
write and determines where the next feature should attach.

- **Work:** If confirmed, keep the draft in the pane until first send. Verify
  that abandoning it creates zero records and sending once creates one.
- **Right:** Keep the host authoritative for persisted sessions. Preserve the
  draft on failure. Exercise double submission and reconnect. Verify one
  record, one delivered message and no lost input.
- **Fast later:** Defer. Investigate first-send latency if users report a delay
  or an agreed response budget is missed.

**Next — keyboard focus.** Work: open a draft and type without clicking.
Right: scope focus to the new pane and check that reopening a saved session
leaves another pane's draft intact. Fast later: defer unless input lag appears.
The draft transition determines when focus should move. Fixing persistence
alone does not prove focus works.

**Stop for now.** Leave the reducer intact unless tracing shows competing
owners or repeated change failures. Revisit build caching when representative
edit cycles show developers waiting on repeated compilation. If the unwanted
write cannot be reproduced, revise the ranking before redesigning persistence.

For the original Vietnamese essay, historical sources, decision diagram and
Rust examples, see [Make it work, make it right, make it fast later](references/make-it-work.md).
