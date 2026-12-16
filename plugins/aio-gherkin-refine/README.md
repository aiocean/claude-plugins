::install-command
/plugin install aio-gherkin-refine@aiocean-plugins
::

# aio-gherkin-refine

Requirements that look clear on the surface almost always contain hidden ambiguity: edge cases no one considered, business rules that conflict, terminology that means different things to different team members. Gherkin is the discipline of making that ambiguity visible before it reaches production. Writing it well forces a conversation that shallow acceptance criteria never do.

This plugin brings that discipline to Claude. It acts as a BDD practitioner who can sit down with a vague requirement and work it into unambiguous, executable scenarios — or review existing Gherkin and flag where scenarios are too broad, too imperative, or testing the wrong thing.

## Two modes

**Write mode** takes a requirement (as vague as "users should be able to reset their password") and applies Example Mapping to extract the business rules, derive concrete examples for each rule, and surface the open questions that need answers before implementation can start. The output is a Feature file with one Gherkin `Rule:` block per business rule and declarative scenarios under each, not UI steps.

**Review mode** takes existing Gherkin and audits it against a catalog of anti-patterns: scenarios that test implementation details instead of behavior, imperative step sequences that should be single declarative steps, Background blocks that contain state relevant to only some scenarios, Scenario Outlines used where separate named scenarios would be clearer. Each issue gets a before/after rewrite, and the file ends with a score against 11 quality gates.

The guiding question throughout is the 3 Amigos test: would a developer, a QA engineer, and a product owner each read this scenario and come away with the same understanding?

## Core principles the skill enforces

Declarative over imperative. `When I submit the order` is a behavior. `When I click the Submit button and wait for the confirmation modal` is a UI script — fragile and divorced from meaning.

One rule per scenario. If a scenario requires two `And` steps that address different concerns, it is testing two things. Split it. Keep scenarios at 3-5 steps; more than 8 means split.

Domain language throughout. Scenarios written in business terms survive UI redesigns. Scenarios written in UI terms do not.

Independent scenarios. Each must stand alone. Shared state between scenarios creates ordering dependencies that make suites unreliable.

## Install

```bash
/plugin install aio-gherkin-refine@aiocean-plugins
```

Trigger phrases: "write gherkin", "review gherkin", "refine requirements into scenarios", "write acceptance criteria", "improve scenarios", "Given When Then", ".feature file", "scenario outline", "cucumber", "BDD", "acceptance tests", "specification by example", "example mapping", "three amigos".

## Reference material bundled with the skill

The skill includes four reference documents loaded on demand:

- **mental-models.md** — Example Mapping, 3 Amigos facilitation, Deliberate Discovery
- **writing-guide.md** — Declarative style, `Rule:` blocks, Scenario Outline vs named scenarios, Ubiquitous Language, Background rules
- **review-checklist.md** — 13 anti-patterns with before/after rewrites, quality gates, scoring
- **expert-frameworks.md** — Layered scenarios (BDD in Action), granularity (ATDD by Example), scope and living documentation (Specification by Example), practice-selection table
