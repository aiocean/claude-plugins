# Expert Frameworks for BDD and Gherkin

Load this when deciding the abstraction level of scenarios, when a feature grows past ~20 scenarios, or when choosing which practice fits the situation. Core writing rules live in `writing-guide.md`; review gates live in `review-checklist.md`. The book summaries below are paraphrases, not quotations — do not present them to the user as quotes.

## BDD in Action (John Ferguson Smart) — Layered Scenarios

Scenarios operate at different abstraction levels. Match the level to the audience:

**Business layer** (high abstraction — what the business cares about):
```gherkin
Scenario: Premium customers get free shipping
  Given Alice is a premium customer
  When she places an order
  Then shipping is free
```

**Functional layer** (mid abstraction — how the feature behaves):
```gherkin
Scenario: Free shipping threshold for premium tier
  Given Alice's account has premium status
  When she completes checkout with $50 of items
  Then the order total equals the item total with no shipping charge
```

**Technical layer** (low abstraction — belongs in unit tests, NOT Gherkin):
```gherkin
# DON'T DO THIS IN GHERKIN
Scenario: ShippingCalculator returns 0 for premium tier
  Given a ShippingCalculator with premium rate = 0
  When calculate(50) is called
  Then the result is 0
```

Keep Gherkin at the business or functional layer. If a scenario names classes, functions, tables or endpoints, move it to a unit or integration test.

## ATDD by Example (Markus Gärtner) — Granularity

- **Acceptance level** (Gherkin): coarse-grained business rules, one scenario per rule example.
- **Unit level** (code tests): every input combination, error handling, internal state.

Heuristic: if a single feature needs 20+ scenarios, it is probably unit tests written in Gherkin syntax. Keep the scenarios that each illustrate a distinct business rule; push the input-combination cases down to unit tests.

## Specification by Example (Gojko Adzic) — Scope and Living Documentation

- **Derive scope from goals**: start from the business goal ("increase checkout conversion"), derive the capability ("fewer checkout steps"), then specify it. A Feature with no traceable goal is a candidate for deletion.
- **Living documentation**: Gherkin that is executed against the real system stays accurate. A scenario that no longer matches actual behavior, or that has been failing unfixed, misleads the team — treat it as a defect to fix or delete.

## When to Apply Which Practice

| Situation | Apply | Where |
|-----------|-------|-------|
| Starting a feature from a vague requirement | Example Mapping | `mental-models.md` |
| Checking a scenario from Dev / QA / BA angles | 3 Amigos | `mental-models.md` |
| Finding unknowns before a sprint | Deliberate Discovery | `mental-models.md` |
| Deciding abstraction level | Layered Scenarios | this file |
| Feature has 20+ scenarios | Granularity heuristic | this file |
| Feature has no clear business goal, or stale scenarios | Specification by Example | this file |
| Checking overall scenario quality | Quality gates + scoring | `review-checklist.md` |
