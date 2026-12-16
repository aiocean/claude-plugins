# Measurement protocol

## Establish a comparable baseline

Record UTC date, commit and dirty scope, lockfile digest, OS/architecture, CPU and memory limits, filesystem, invocation directory, exact command and selected targets, compiler commit and Cargo version, profile, feature flags, linker, jobs, relevant config and wrapper identity. Note shared target, separate build directory, restored CI cache, source cache and concurrent workloads. Keep values that contain credentials private.

Measure the real command first. If it bundles, signs, copies or launches an app, time Cargo and the surrounding stages separately. Use the same executable and flags in both arms. For a plain trusted Cargo project, an example diagnostic run is

```sh
out=$(mktemp -d)
cargo build --locked --timings --message-format=json > "$out/events.jsonl" 2> "$out/build.log"
status=$?
printf 'exit=%s\n' "$status"
python3 "$SKILL/scripts/events.py" "$out/events.jsonl"
```

Adapt the example to the project's command and policy. Keep exit status and stderr. A failed or interrupted build is diagnostic evidence only. Save the matching timestamped report before another run. For cause tracing, collect a separate replay with `CARGO_LOG=cargo::core::compiler::fingerprint=info` on the command that first encounters the change. Check support for that Cargo version. A second clean replay can lose the original cause. Trace logging and verbose output can distort measurements and contain sensitive data.

## Select scenarios by symptom

| Scenario | Controlled comparison | Inspect |
|---|---|---|
| Warm no-op | Prime once, repeat exactly without edits | Lock waits, repeated scripts, missing outputs, non-Cargo work |
| Local edit | Alternate two equivalent small body edits in a disposable copy | Edited unit, dependents, link, observed latency |
| Dependency edit | Compare a private body change with a public API change separately | Fan-out, generated files, codegen |
| Selection switch | A → B → A, then repeat with both warm | First encounter of a variant versus recurring invalidation |
| Fresh worktree | Same revision in a new path with isolated outputs, compare cache off/on if permitted | Source fetch, path sensitivity, cacheable requests, bytes restored |
| Concurrent agents | Same fixed tasks serially and concurrently under a resource cap | Makespan, per-task delays, lock waits, peak memory and disk |
| CI | Matched runners and inputs with restore/save cost included | End-to-end duration, cache key churn and upload volume |

Keep source download, cold outputs, warm compiler cache and warm incremental state distinct. Never erase the user's cache to simulate cold. Use disposable environments only where allowed. Keep existing build variables intact when project rules require them. Stop if a trial risks exhausting disk or memory.

## Judge changes

Change one variable. Prime both conditions independently, alternate order, aim for at least three comparable measured samples per arm for warm trials. For expensive runs disclose sample limits. Report individual times, median and range. Use (baseline median − candidate median) / baseline median for relative time saved when baseline is positive. Treat differences within run-to-run variation as inconclusive. Capture CPU, peak RSS with platform units and process scope, output size and cache-stat deltas where available. Attribute shared counters only in isolated runs.

For each saved scan compare reports by filename and content, then profile, compiler, targets and features. The latest alias may duplicate a timestamped report. Keep a small ledger alongside JSON with scenario, comparison arm, exact command, revision, inputs, raw times, exit, proof paths and unresolved confounders. Compare equivalent rows only. A static scan cannot reconstruct all of these.

Before adopting, repeat the original slow path, relevant tests and release/CI checks per repo. Check runtime on a representative workload such as UI interaction or server throughput. Verify lockfile, feature behavior and shipped artifacts. Preserve unrelated edits. Revert only trial changes if benefits disappear or a guardrail fails.

The event helper counts Cargo compiler-artifact messages by freshness, including multiple targets of one package. A nonfresh artifact can still benefit from a compiler cache. Build script messages can describe reused output. Check logs before claiming a script ran. Inspect skipped lines and reject mixed, incomplete or failed streams even when some artifacts look valid.

### Repeat a scan

Keep the same workspace, wrapper, package order and target. Use distinct output paths to preserve the baseline.

```sh
python3 "$SKILL/scripts/scan.py" . --graph APP HOST > "$out/before.json"
# After the intended change
python3 "$SKILL/scripts/scan.py" . --graph APP HOST --baseline "$out/before.json" > "$out/after.json"
```

Inspect `comparison`. Only the root manifest and lock are hashed. Member manifests, source, effective config, compiler binaries and environment values can change independently. A path or revision change may appear as removed and added labels. A new filename in the selected window alone proves no speedup.

## Native build analysis

Confirm an installed nightly with `rustup toolchain list` and inspect the project wrapper. Use a disposable workspace if build-dir settings direct intermediate outputs elsewhere. Do not compare nightly numbers to stable as evidence for a code change. This tool uses a separate target under target/audit-nightly and frozen resolution. Cargo persists local JSONL logs including command arguments in CARGO_HOME/log. Avoid sensitive arguments.

```sh
# Plain Cargo, installed Rustup nightly, no conflicting wrapper
RUSTUP_TOOLCHAIN=nightly python3 "$SKILL/scripts/reports.py" --cargo "$HOME/.cargo/bin/cargo" -- build -p APP -j1
# Project wrapper that already implements the same flags and isolation
python3 "$SKILL/scripts/reports.py" --configured --cargo scripts/cargo-analysis -- build -p APP -j1
```

Choose one form. Repeat it unchanged, then run after a representative edit. Omit the trailing command for a session listing. Use `--id SESSION` in its place to replay an exact session. Before/after attribution requires one new visible session. Avoid concurrent recording in the same workspace. On ambiguity check the JSONL command, working directory and compiler before choosing an ID. Keep failed attempts separate.

The helper enables both `-Zbuild-analysis` and `--config build.analysis.enabled=true`. The first flag alone can leave no session. Generated HTML lives under the analysis target. Use scan.py with `--timings target/audit-nightly/cargo-timings`. These unstable interfaces can change. Check [current Cargo guidance](https://doc.rust-lang.org/nightly/cargo/reference/unstable.html#build-analysis) and verify actual files.
