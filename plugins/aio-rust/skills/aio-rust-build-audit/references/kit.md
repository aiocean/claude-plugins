# Portable kit

Requires Python 3.11+ with the standard library. Set SKILL to the installed aio-rust-build-audit directory. Run from a Cargo workspace root. Examples use a POSIX shell. Python entry points also accept Windows paths. The optional shell wrapper requires Bash and an installed Rustup nightly.

## One directory per result

```sh
SKILL="${CLAUDE_PLUGIN_ROOT}/skills/aio-rust-build-audit"
OUT=$(mktemp -d)
python3 "$SKILL/scripts/audit.py" scan --out "$OUT/initial" -- .
```

The default scan reads local files and writes only its new output folder. All commands require a new output directory. Use a private location outside the project. The result includes report.md, checklist.md, ledger.csv and raw JSON for scans or benchmarks. The report is an evidence draft. Complete the decision record and checklist in the user's language. Never mark a check complete based on the template alone.

Replace APP, HOST, PROFILE and paths below. Use `--cargo ./scripts/cargo` after the separator if a project requires a reviewed wrapper. Direct scripts expose their own `--help`. When project rules conflict, follow the project and record the deviation.

## Graph and snapshot comparison

```sh
python3 "$SKILL/scripts/audit.py" scan --out "$OUT/build" -- . --graph APP HOST
python3 "$SKILL/scripts/audit.py" scan --out "$OUT/dev" -- . --graph APP HOST --include-dev --contrast --baseline "$OUT/build/scan.json"
```

For a later regression scan keep identical graph arguments and omit --contrast. Use a separate fresh directory. Do not infer a speed change from graph differences.

## Authorized trials

Frozen trials require an existing Cargo.lock even for dependency-free packages, plus cached sources and an installed toolchain. Missing inputs should be reported. These execute the project and its build scripts with frozen dependency resolution. Use only trusted projects. Review effective Cargo and rustup settings, disk budget, build-dir and path dependencies first. New targets can cause cold builds. Each run saves stdout events and stderr logs. Benchmarks prime once, alternate order and measure three times by default. Set --runs and -j as needed. Avoid concurrent benchmarks on a busy machine.

```sh
# Compare two prepared source variants with the same edit
python3 "$SKILL/scripts/audit.py" bench --out "$OUT/ab" -- ab . ../candidate -p APP --edit crates/app/src/lib.rs

# One workspace and one candidate override
python3 "$SKILL/scripts/audit.py" bench --out "$OUT/debug" -- ab . -p APP --config 'profile.dev.debug=false' --edit src/lib.rs

# Original profile, per-package level 0, LTO off
python3 "$SKILL/scripts/audit.py" bench --out "$OUT/profiles" -- profiles . -p APP --profile PROFILE --edit src/lib.rs

# Compare top-level integration targets tests/login.rs and tests/logout.rs
python3 "$SKILL/scripts/audit.py" bench --out "$OUT/tests" -- tests . -p APP --tests-dir tests --suites login logout

# Existing comparable checkouts, separate outputs and bounded parallel execution
python3 "$SKILL/scripts/audit.py" bench --out "$OUT/worktrees" -- worktrees . ../wt2 ../wt3 -p APP --workers 2 -j 1
```

- Without --edit, ab and profiles measure warm no-op commands. For profiles choose an optimized profile with multiple codegen units. Verify the candidate settings differ. Use --level 1 for a level 1 trial.
- With --edit the helper appends an anonymous constant to a copied .rs file, replacing only the synthetic edit between samples. It never edits original source. Select a compiled module where an item is legal. Check the nonfresh target list against the intended workload.
- Tests mode copies the project twice, groups the selected top-level files as modules, touches both sets and verifies case IDs via libtest --list. This executes test binaries for discovery. It does not run the actual suite. Run both suites separately before adoption, including isolation-sensitive and ignored cases as appropriate. Custom harnesses, explicit targets, path-dependent fixtures and cross targets need manual handling.
- Copied trials exclude directories named .git, target, node_modules, .venv and __pycache__. Other files including untracked and private files are copied. Symlinks are rejected. Git-derived build scripts, external path dependencies, parent config and absolute wrappers can invalidate copied trials. For those use prepared disposable roots and manual edits. Never share the whole output directory.
- Worktrees mode uses existing roots. It primes each root serially, then compares the same warm tasks under both schedules. Batch times include event parsing. Check revision, dirty state, native SDK, cache statistics and peak memory separately. For cold concurrency follow measure.md. Each worker can use its own Cargo jobs.
- The ledger records samples. Manually fill unavailable resource metrics. Inspect exit status, raw samples and overlapping ranges. A positive saving means lower median elapsed time. Three samples are a quick check. Separated ranges alone do not establish causality.
- Stop on a failed build. Preserve its directory. Resolve the cause and use a new directory. Remove only owned scratch copies and targets once evidence is saved.

## Nightly and stable diagnostics

```sh
# Use the bundled wrapper from the project root
python3 "$SKILL/scripts/reports.py" --configured --cargo "$SKILL/scripts/cargo-analysis" --json "$OUT/session.json" -- build -p APP -j1
"$SKILL/scripts/cargo-analysis" report sessions
"$SKILL/scripts/cargo-analysis" report rebuilds --id SESSION
"$SKILL/scripts/cargo-analysis" report timings --id SESSION
python3 "$SKILL/scripts/audit.py" scan --out "$OUT/nightly" -- . --timings target/audit-nightly/cargo-timings
```

Use AUDIT_NIGHTLY for a specific installed nightly. AUDIT_CARGO may point to a project wrapper honoring RUSTUP_TOOLCHAIN. If the project already supplies an isolated analysis wrapper use it directly with --configured. Do not layer two analysis wrappers. For stable follow [the measurement protocol](measure.md) and process JSONL logs with events.py.

## Aggregate evidence

```sh
python3 "$SKILL/scripts/audit.py" report --out "$OUT/summary" "$OUT/build/scan.json" "$OUT/dev/scan.json" "$OUT/profiles/bench.json"
```

Include only available files. JSON output from events.py and reports.py --json is also supported. The aggregate keeps separate experiment tables. Check sources, absolute paths, package names and command arguments before sharing. Fill missing metrics and replace pending decisions with a supported recommendation or an explicit unknown.
