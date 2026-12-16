# Rust build audit checklist

Mark each relevant item done with a file, session ID or command. For skipped items record N/A and the reason. Leave unresolved facts unknown.

## Scope and baseline
- [ ] Identify the user's slow workflow, frequency, comparison and acceptable tradeoffs.
- [ ] Record workspace root, working directory, commit, dirty changes and lock digest.
- [ ] Check project instructions, wrapper, shell, editor and CI commands. Verify effective compiler, host, target, flags and linker.
- [ ] Check profile inheritance, package overrides, build overrides, resolver, MSRV and feature selection.
- [ ] Check cache paths, explicit build-dir, available disk, CPU, memory and concurrent jobs.
- [ ] Confirm which commands may execute project code. Keep logs and copied inputs private.

## Diagnose
- [ ] Separate download, compile, link, tests, packaging and waiting for locks.
- [ ] Match timing reports to commands. Inspect overlapping units and unblocking edges.
- [ ] Identify first dirty input using fingerprints or a matching native session.
- [ ] Compare package selections, dev edges, target-specific dependencies and feature variants.
- [ ] Check generated files, persistent OUT_DIR, native builds and script rerun triggers.
- [ ] Distinguish Cargo freshness, compiler cache statistics and incremental reuse.

## Experiments
- [ ] A. Rank generic copies and total IR, then measure a concrete helper trial.
- [ ] B. Compare split and grouped test executables, case IDs, isolation and actual test results.
- [ ] C. Check effective package optimization and repeat a representative edit.
- [ ] D. Check LTO eligibility, measure compile, link and runtime.
- [ ] E. Record and replay native sessions when supported. Otherwise document stable evidence.
- [ ] Compare cold output, warm no-op, edit and A → B → A separately.
- [ ] For multiple roots, compare serial and bounded concurrent makespan, cache counters and contention.
- [ ] Check relevant upstream evidence if research was requested. Record date and platform.

## Decision
- [ ] Verify matched inputs, exits, invalidation, outliers, sample counts and raw evidence.
- [ ] Run affected tests, doctests, packaging and representative runtime checks as applicable.
- [ ] State the strongest finding, competing explanations and what remains unverified.
- [ ] Rank next actions by repeated cost, confidence and risk. Specify rollback and acceptance metric.
- [ ] Check lock and working tree changes. Review artifacts for confidential data before sharing.
