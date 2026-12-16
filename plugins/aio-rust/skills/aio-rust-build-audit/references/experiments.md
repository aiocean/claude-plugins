# Choose an experiment from evidence

## Rebuild causes

- **Unchanged command still does work.** Check fingerprint diagnostics, mtimes after checkout, generated inputs, environment changes, missing outputs, toolchain, target and flags. Compare editor, terminal, agent and CI invocation logs. Verify the actual rustc path selected by Cargo, including config overrides. If drift is confirmed, align entry points with the project pin and repeat twice. Keep system defaults untouched.
- **Build script or native dependency repeats.** Inspect build.rs, rerun-if-changed and rerun-if-env-changed coverage, source globs, generated output paths and external tool versions. Try writing only on content change. Verify a real input change still regenerates the expected output. Narrowing inputs incorrectly can silently produce stale builds.
- **Switching packages costs time.** Compare `cargo tree --frozen -p APP -e features -i DEP` across selections. Disambiguate versions. Check `cargo tree --frozen -d` separately for duplicate versions. Resolver, target, build/proc-macro and dev contexts matter. Test A → B → A before changing anything. Consider cargo-hakari only for repeated variant churn across a workspace. Check added dependencies, binary size, host portability and behavior of additive features. An occasional first build may be cheaper.
- **Umbrella features or Git revisions.** Trace requested → enabled features → compiled modules using tree, manifests, cfg gates and matching dep-info. Separate revision changes from feature changes. Test the smallest consumer-specific feature set with existing public behavior and CI combinations. For active co-development, compare pinned Git and a coherent set of local path overrides in an isolated checkout. Verify package source IDs, avoid duplicate types and keep the canonical lock and release graph intact.

## Expensive units with high freshness

- **Frontend heavy.** Investigate macro expansion, trait solving, generated code and dependency fan-out. Try narrower modules or isolate stable code behind a crate boundary only if edits invalidate it repeatedly. Measure the extra dependency edge. Consider compiler self-profiling in a separate compatible toolchain experiment.
- **Codegen heavy.** For a selected workspace package try `cargo llvm-lines -p APP --profile PROFILE` if supported. Match features and flags. For an external dependency reproduce in its owning workspace. Rank large generic instantiations by total IR and copies. Try moving shared logic into a non-generic function or reducing forced inlining. IR volume is a lead. Verify real elapsed time, binary size and runtime.
- **Final binary or linking dominates.** Compare check and build as distinct workloads. Isolate actual link time before changing linker, debug info, split debuginfo or LTO. Verify target format, native libraries, debugger, symbols, signing and deployment on the intended platform.
- **Profile experiment.** Preserve inheritance, panic strategy, assertions and overflow behavior. Test one of debug info, optimization level, incremental mode or codegen units at a time. Check whether path dependencies qualify for incremental reuse. Benchmark selective optimization of frequently executed macros or runtime-hot dependencies separately from reducing optimization of frequently edited code. Count the initial rebuild separately. Never transplant another project's profile wholesale.

## Multi-worktree and CI tools

Map output directories and existing wrapper chains first. Distinguish lock contention, redundant compilation, low cache eligibility, network restore time and resource saturation. Compare the simplest existing setup with one candidate using matched inputs. For individual caches inspect hits, misses, non-cacheable reasons and total requests. Keep cache trust boundaries and private source policy intact.

| Candidate to investigate | Gate before trial |
|---|---|
| sccache or Kache | Check exact rustc, OS/architecture, incremental and artifact support, path normalization, cache privacy and cold overhead |
| mr-boxington | Inspect target relocation, symlinks, eviction and concurrency defaults in a disposable checkout |
| Mitts or another build engine | Verify output parity, scripts, native dependencies, custom profiles, packaging and IDE integration |
| cargo-wizard | Review generated profile differences individually |
| Cranelift or alternate linker | Confirm backend availability, target support, runtime and debug tradeoffs. Isolate toolchain changes |

## Research on demand

Verify current versions, maintenance, compatibility and configuration against primary sources before recommending specific settings. Prefer pinned source links and record retrieval date. Check whether benchmarks use the same workload, hardware, cache warmth and denominator. Separate vendor claims from local results. Compare with a similar project and identify which differences limit transfer.

Start with Cargo documentation on [timings](https://doc.rust-lang.org/cargo/reference/timings.html), [build cache](https://doc.rust-lang.org/cargo/reference/build-cache.html), [profiles](https://doc.rust-lang.org/cargo/reference/profiles.html), [features](https://doc.rust-lang.org/cargo/reference/features.html), [build scripts](https://doc.rust-lang.org/cargo/reference/build-scripts.html) and [JSON messages](https://doc.rust-lang.org/cargo/reference/external-tools.html). Inspect [Zed](https://github.com/zed-industries/zed/blob/main/Cargo.toml) and [rust-analyzer](https://github.com/rust-lang/rust-analyzer/blob/master/Cargo.toml) for profile decisions. Follow upstream docs for [Hakari](https://docs.rs/cargo-hakari/latest/cargo_hakari/about/index.html), [llvm-lines](https://github.com/dtolnay/cargo-llvm-lines), [sccache](https://github.com/mozilla/sccache/blob/main/docs/Rust.md), [Kache](https://ninja.kunobi.com/docs/kache), [mr-boxington](https://mr-boxington.jdx.dev/getting-started) and [Mitts](https://docs.rs/mitts/latest/mitts/). Recheck candidates each time.

## Applied trials

In a disposable copy select real packages, profile and test targets. Keep the Cargo entry point and toolchain consistent across each pair. Use [the measurement protocol](measure.md). Record outcomes even when the original configuration wins.

| Trial | Execution | Reject or qualify when |
|---|---|---|
| Generic duplication | Run `cargo llvm-lines --frozen -p APP --lib` before and after extracting a concrete helper from a repeated generic function. Check downstream copies, total IR and functional tests. | IR alone cannot establish elapsed-time savings. Avoid extra abstractions for a single instantiation. |
| Multiple test executables | Use `cargo test --frozen -p APP --tests --no-run --message-format=json` to enumerate integration executables. Compare equivalent rebuilds after grouping modules in tests/integration/main.rs. Normalize module prefixes, compare case lists, execute the suite and update filters. | Check isolation, fixture paths, name collisions, CI selectors and the latency of editing one module. Preserve separate processes when required. |
| Package override | Compare the original with `cargo --config 'profile.dev.package.APP.opt-level=0' build --frozen -p APP` if the original is optimized. Inspect compiler arguments for the producing and consuming crates. | Skip an identical setting. Check runtime before retaining a lower level. |
| Local LTO | On an optimized profile with multiple codegen units compare default false with `cargo --config 'profile.PROFILE.lto="off"' build --frozen --profile PROFILE -p APP`. | A zero optimization level or one unit may already disable local LTO. A library-only measurement cannot predict binary link time. |
