# T-008: Publish Make it work
> Package the engineering principle and full Vietnamese explanation in aio-make-it-work 1.0.0.
- **priority**: medium
- **effort**: S
- **completed**: 2026-12-16

## Criteria
- [x] Scenario: Install a self-contained skill
  - Given the 1.0.0 plugin archive
  - When Claude validates its extracted contents
  - Then the skill is discoverable and the original explanation is included
  - Proof: 2026-12-16, Claude validated the extracted plugin, the skill matched the installed copy and the marketplace passed 628 checks.

## Next
Complete. Release tag aio-make-it-work--v1.0.0.
