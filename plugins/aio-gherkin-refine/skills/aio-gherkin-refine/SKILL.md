---
name: aio-gherkin-refine
description: |
  BDD field guide for writing and reviewing Gherkin. Use when the user asks to write, refine or review Gherkin / Given-When-Then scenarios, acceptance criteria, or .feature files, to turn a requirement into executable scenarios, or to run Example Mapping / a 3 Amigos pass on a story.
when_to_use: write gherkin, review gherkin, refine requirements into scenarios, write acceptance criteria, improve scenarios, given when then, .feature file, feature file, scenario outline, gherkin rule keyword, cucumber, BDD, behavior-driven development, acceptance tests, specification by example, example mapping, three amigos, 3 amigos
argument-hint: "Requirement text or feature file to refine"
effort: medium
---

# aio-gherkin-refine

Turns a requirement into clear Gherkin scenarios and reviews existing Gherkin for quality. Serves developers, BA/QA/Product, and Claude agents.

## Mode Detection

**REVIEW mode** — the user pastes existing Gherkin or a `.feature` file, or says "review", "improve", "check my scenarios":
1. Load `references/review-checklist.md`
2. Rate each scenario: ✅ Good / ⚠️ Needs Work / ❌ Rewrite
3. Show before/after for each issue with explanation
4. End with the quality score (see Scoring in the checklist) and top 3 improvements

**WRITE mode** — the user gives a requirement or story and asks to write, create or draft scenarios / acceptance criteria:
1. Load `references/mental-models.md` — use Example Mapping to extract rules/examples/questions
2. Load `references/writing-guide.md` — apply declarative style and naming conventions
3. Draft the Feature file: one `Rule:` per business rule, happy path + at least one failure scenario per rule that can fail
4. Present to user for confirmation before implementing

**Both Gherkin and a new requirement present:** default to WRITE mode, offer REVIEW as an option.

## Example Mapping Quick-Start (WRITE mode)

Before writing any Gherkin, run a mini Example Mapping session:

```
Story: [what the user wants]
  Rule 1: [business rule derived from story]
    Example: [concrete example that tests this rule]
    Example: [edge case]
  Rule 2: [another rule]
    Example: [...]
  Questions: [anything unclear — ask user before proceeding]
```

If a single rule needs more than 4 examples, the rule is too broad — split it.

## Output Format

Always use fenced code blocks with `gherkin` syntax. Each Example Mapping rule card becomes a `Rule:` block (Gherkin 6+); each example card becomes a Scenario inside it:

```gherkin
Feature: [noun phrase — what capability this describes]

  Background:  # only if ALL scenarios share this context
    Given [shared precondition]

  Rule: [one business rule, stated as a sentence]

    Scenario: [complete sentence describing the example]
      Given [initial context — who, what state]
      When [the action that triggers behavior]
      Then [the observable outcome]

    Scenario: [failure or alternative case]
      Given [different context]
      When [same or different action]
      Then [different outcome]

  Rule: [next business rule]
    ...
```

If the user's Cucumber implementation does not support `Rule:`, drop the `Rule:` lines and keep the rule sentence as a comment above its scenarios.

After presenting Gherkin, always ask: "Does this capture what you need? Any scenarios to add or modify?"

## Key Principles

- **Declarative over imperative**: `When I submit the order` not `When I click the Submit button`
- **One rule per scenario**: if you need `And` to link unrelated actions, split the scenario
- **Domain language**: use business terms, not UI or technical terms
- **Independent scenarios**: each scenario must stand alone — no shared state between scenarios
- **Short scenarios**: 3-5 steps is ideal; more than 8 steps means split
- **3 Amigos check**: would a developer, QA engineer, and BA all understand this scenario?

## Deep References

- `references/mental-models.md` — Example Mapping, 3 Amigos, Deliberate Discovery (WRITE mode step 1)
- `references/writing-guide.md` — Declarative style, naming, `Rule:`, Scenario Outline, Background, Ubiquitous Language (WRITE mode step 2)
- `references/review-checklist.md` — Anti-patterns catalog, quality gates, scoring (REVIEW mode step 1)
- `references/expert-frameworks.md` — load when deciding the abstraction level of scenarios, when a feature grows past ~20 scenarios, or when choosing which practice to apply
