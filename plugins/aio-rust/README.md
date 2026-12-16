# aio-rust

Install from Claude Code with these commands.

```text
/plugin marketplace add aiocean/claude-plugins
/plugin install aio-rust@aiocean-plugins
```

| Skill | Use it for |
|---|---|
| [aio-rust](skills/aio-rust/SKILL.md) | Writing Rust with strict Clippy checks |
| [aio-rust-build](skills/aio-rust-build/SKILL.md) | Configuring Cargo and managing build storage |
| [aio-rust-build-audit](skills/aio-rust-build-audit/SKILL.md) | Diagnosing rebuilds and measuring changes |
| [aio-rust-perf](skills/aio-rust-perf/SKILL.md) | Making programs faster, smaller and leaner, measured before and after |
| [aio-rust-api-migration](skills/aio-rust-api-migration/SKILL.md) | Verifying an API migration |

## Audit a Rust workspace

```text
/aio-rust:aio-rust-build-audit Scan this workspace using existing evidence only. Identify the slowest units and suggest the next measurement.
```

The default scan uses Python 3.11+ and its standard library. It reads the manifest and existing Cargo timings without running Cargo. The audit produces a Markdown report, a checklist, a CSV ledger and raw JSON. Review the evidence before making changes.

For trusted workspaces, request an A/B trial, profile comparison, integration test grouping experiment or multi-worktree benchmark. Frozen trials require a lockfile and cached dependencies. The optional Cargo session recorder uses Bash and an installed Rustup nightly. Copied trials can include private files. Keep the output directory local.

See the [kit guide](skills/aio-rust-build-audit/references/kit.md) for CLI examples, limits and how to combine reports.
