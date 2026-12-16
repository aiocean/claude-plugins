---
name: aio-rust-build-audit
description: Diagnose Rust and Cargo build latency, unexpected recompilation, slow incremental edits, feature or toolchain drift, CI and Git worktree cache reuse. Use for Rust build scans, compile-time optimization, checklists, Markdown reports, before/after benchmarks and evidence-based evaluation of compiler tools (build chậm, phân tích build lại, tối ưu Cargo). Skip ordinary Rust edits and runtime-only profiling.
when_to_use: |
  Rust build audit, Cargo timings, fingerprint diagnostics, profile comparison, feature drift,
  integration test linking, worktree contention, build regression, benchmark Cargo, phân tích build chậm
argument-hint: "workspace path and workflow to inspect"
effort: high
---

# Rust build audit

Answer three questions in the user's language. Which workflow costs time? What actually ran, and why? Which smallest change would improve that workflow without sacrificing correctness?

## Choose scope

- **Scan / analyze** uses existing evidence by default. Inspect the project instructions, workspace root, invocation directory, scripts, editor tasks and CI first. Identify one concrete slow command and a cheap control. If unspecified, infer from available evidence and label the assumption. Keep missing facts unknown.
- **Research** adds current primary sources and project comparisons using [the experiment guide](references/experiments.md). Respect offline requests.
- **Benchmark / apply** follows [the measurement protocol](references/measure.md) when requested. Separate baseline, reversible trial, verification and adoption. Respect local build rules. A scan alone gives no reason to build, install, change configuration, switch a toolchain, move targets, clean caches or edit a lockfile.

## Start with the portable kit

Use [the kit guide](references/kit.md) for commands, constraints and artifact handling. For a complete audit start with [the checklist](assets/checklist.md). Run from the workspace root. Set SKILL in each shell invocation.

```sh
SKILL="${CLAUDE_PLUGIN_ROOT}/skills/aio-rust-build-audit"
OUT=$(mktemp -d)
python3 "$SKILL/scripts/audit.py" scan --out "$OUT/scan" -- .
```

The entry point wraps scan.py and bench.py. Use bench modes ab, profiles, tests or worktrees only for authorized experiments. Use report to combine existing JSON evidence without executing Cargo. The bundled scripts/cargo-analysis works independently of project-specific wrappers. Complete the [report](assets/report.md), [before/after](assets/before-after.md), [worktree](assets/worktrees.md) and [ledger](assets/ledger.csv) sections as relevant. Keep unknowns explicit and give the user the final interpretation in their language.

## Collect evidence

Run Python 3.11+ from the project with SKILL pointing to this skill directory. The default helper reads local files only and writes JSON to stdout. Keep saved reports private, outside the checkout. Paths and dependency names may identify internal projects.

```sh
python3 "$SKILL/scripts/scan.py" .
```

Pass the workspace directory in place of the dot. In a monorepo scan each relevant Cargo root separately. Inspect the reported config candidates and pin files locally. Manifest profiles are declarations. Resolve inheritance, package and build overrides, flags and environment precedence before describing effective settings. Check actual target and build directories. Use `--timings /path/to/cargo-timings --limit 8` for custom locations. Empty results mean no reports found there. If Python is unavailable use the same evidence manually.

For trusted projects with a usable installed toolchain and local sources, inspect the entry point before executing it. Compare shell and project Cargo versions, `rustc -Vv`, rustup selection if applicable, wrappers and target triples against actual build logs. Avoid triggering toolchain downloads. Record which contexts remain unchecked. A PATH discrepancy is a risk until linked to a real invocation.

For a single package use `--graph APP`. To compare two package selections run e.g.

```sh
python3 "$SKILL/scripts/scan.py" . --graph APP HOST --cargo ./scripts/cargo
```

Replace names and omit `--cargo` for ordinary Cargo. Graph mode runs frozen Cargo tree, which may invoke rustc, rustup or wrappers. It compares default features with normal and build edges. Use `--target TRIPLE` when needed. Use `--include-dev` for a test-oriented view. For feature variants use `--no-default-features`, `--features a,b` (one package per scan) or `--all-features`. Two packages are queried independently. Replay combined workspace selections manually. The baseline comparison skips graphs with different requests. For intentional selection changes add `--contrast --baseline FILE` with the same packages and Cargo executable. Label the changed variable and check for source drift. If frozen resolution fails preserve the partial report and explain the gap. Keep the lock intact.

## Run diagnostics when requested

For an authorized build investigation use [the native report workflow](references/measure.md#native-build-analysis) when a compatible nightly is installed and the experiment permits a separate toolchain. The helper runs sessions, rebuilds and timings for the same ID. Keep the pinned baseline. On stable use fingerprint logs, artifact events and timings. If a user requests all build techniques, explicitly evaluate all four trials in [the experiment matrix](references/experiments.md#applied-trials) and report inapplicable cases. A scan stays read-only.

## Diagnose

1. Separate elapsed time, compiled units, Cargo freshness, compiler cache hits, incremental reuse and packaging. A long build can be mostly fresh. For timings inspect the timeline and overlapping units before attributing elapsed time. Never sum parallel durations as wall time.
2. Match observations by command, profile, compiler, revision, target, dependency source and features. Do not assign today's graph to an old timing. Compare dirty reasons with the earliest changed input. Separate downstream consequences from the trigger.
3. Compare the graph's package labels and **sets of feature variants**. Counts describe candidates. Tree output can merge contexts or abbreviate source identities. Confirm important differences with inverse feature edges, package IDs and actual unit evidence. Never report graph differences as recompilation counts.
4. For workspace, test, host/target, build script, macro, profile, CI and toolchain issues, use the [case guide](references/cases.md) to choose a discriminating check. Choose the matching branch in [experiments](references/experiments.md). Prioritize repeated cost on the user's critical path. Consider frequency, confidence, runtime impact, disk and reversibility. State what would falsify the leading hypothesis.
5. For follow-up scans compare saved snapshots under matched conditions using [measurement](references/measure.md). Preserve previous evidence. Explain incomparable samples separately.

## Deliver

Lead with the workflow and strongest finding. Include a compact table of observation, source (file or command), confidence, competing explanation and next check. Separate measured results, historical observations, hypotheses and targets. Rank up to three experiments with expected mechanism, success metric, downside and rollback. Give reproducible commands with real project values. State what ran, changed or remains unverified. Redact secret values, private URLs and absolute paths when sharing externally.
