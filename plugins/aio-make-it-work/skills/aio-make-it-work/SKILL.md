---
name: aio-make-it-work
description: |
  Use when implementing a feature, scoping a refactor, or deciding whether
  performance work belongs in the current change. Apply "make it work,
  make it right, make it fast later" to keep delivery focused.
when_to_use: |
  make-it-work, make it right, make it fast later, premature optimization,
  feature delivery, overengineering, làm cho chạy, làm cho đúng, tối ưu sau
effort: medium
---

## Make it work. Make it right. Make it fast later.

### 1. Make it work

- Deliver the requested behavior end to end.
- Choose the simplest viable implementation.
- Prefer working software over speculative architecture.
- Avoid abstractions for hypothetical future requirements.
- Verify that the feature works.

### 2. Make it right

- Ensure correctness and reliability.
- Handle relevant edge cases.
- Improve readability and maintainability.
- Remove unnecessary complexity.
- Keep abstractions proportional to demonstrated needs.
- Preserve verified behavior during refactoring.

### 3. Make it fast later

- Optimize only when measurements demonstrate a meaningful bottleneck or an explicit performance requirement is unmet.
- Establish a baseline before optimizing.
- Measure again after changes.
- Reject optimizations whose benefits do not justify their complexity.
- Keep performance investigations separate from feature delivery whenever possible.

### Definition of Done

> A feature is complete when it works correctly, is maintainable, and meets its actual requirements. Further optimization is optional until evidence establishes a need.

Treat explicit performance constraints as acceptance criteria from the start.
If the feature already meets the definition of done, stop there.

For the reasoning, decision diagram, historical sources and Rust examples,
read the [full original Vietnamese explanation](references/make-it-work.md).
