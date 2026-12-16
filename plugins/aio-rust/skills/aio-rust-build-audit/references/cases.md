# Rust build cases and discriminating checks

Sources reviewed 2026-12-16. Recheck capabilities against the selected Cargo and tool versions. Substitute real package names and the reviewed project entry point. Run only checks within scope. For each case record which observation would rule it out.

## 1. One repository, several build graphs

**Fast inside a crate, slow at the root.** Compare the working directory, package selection and effective config. At a virtual root with no default members specified a bare build can select the whole workspace. A root invocation ignores config nested under individual members. Check aliases, IDE tasks and wrappers that change directory. Try identical explicit selections from both locations. If scope and settings match, move to fingerprint evidence. Preserve full workspace checks in CI. [Workspaces](https://doc.rust-lang.org/cargo/reference/workspaces.html#the-default-members-field) and [config discovery](https://doc.rust-lang.org/cargo/reference/config.html#hierarchical-structure).

**Same CPU, different artifacts.** Compare implicit host builds to an explicit target triple, even one matching the host. The latter can separate host tools and target dependencies and change flag propagation. Check a proc macro, build script and shared library in actual compiler logs. Use the real target for tree analysis. An all-platform union can introduce dependencies absent on the affected machine. [Cargo cache layout](https://doc.rust-lang.org/cargo/reference/build-cache.html).

**Works in a workspace, fails alone.** Another member can enable a feature the consumer silently relies on. Check the failing package alone, its supported minimal feature set, defaults, then the real combined selection. Trace the inverse feature path. Declare needs at the consumer. Avoid forcing unrelated host features onto target libraries. For library CI consider [cargo-hack](https://github.com/taiki-e/cargo-hack) with bounded combinations. An all-features pass can hide missing declarations, and mutually exclusive backends may require separate jobs. [Cargo features](https://doc.rust-lang.org/cargo/reference/features.html#feature-unification).

**After dependency updates or an MSRV failure.** Diff package IDs, sources, lock and rust-version declarations. Check the workspace resolver and incompatible-rust-versions policy. Separate a compiler change from a new dependency selection. Reproduce the supported minimum compiler with compatible locked inputs where applicable. Resolution alone cannot guarantee compatibility. [Resolver](https://doc.rust-lang.org/cargo/reference/resolver.html#rust-version).

## 2. One test is slow

Separate compiling tests, starting binaries, running tests and doctests. Compare `cargo test --locked -p APP --no-run --timings` to the relevant target alone using `--lib`, `--bin NAME` or `--test NAME`. Select an existing target. A name filter alone still allows other targets to compile. Check compiler-artifact target kinds, test profile and actual binary count. A library may be compiled for a harness and again as a normal dependency. [cargo test](https://doc.rust-lang.org/cargo/commands/cargo-test.html).

When many small top-level integration targets dominate linking, try one integration binary with submodules. Preserve public API checks, fixtures, process isolation where needed and parallel safety. Compare discovered cases and execution time as well as build time. The [Cargo test suite case](https://matklad.github.io/2021/02/27/delete-cargo-integration-tests.html) motivates this trial. If tests already share one binary, look elsewhere. Check doctest coverage separately with [nextest](https://nexte.st/docs/running/). [Cargo targets](https://doc.rust-lang.org/cargo/reference/cargo-targets.html#integration-tests).

To isolate the development edges with no build in a trusted checkout, save the two snapshots in a private directory. Apply the same wrapper and target to both commands.

```sh
out=$(mktemp -d)
python3 "$SKILL/scripts/scan.py" . --graph APP > "$out/build.json"
python3 "$SKILL/scripts/scan.py" . --graph APP --include-dev --contrast --baseline "$out/build.json" > "$out/dev.json"
```

Read `comparison.packages` and verify feature paths in the raw graphs. This changes tree edges only. It cannot simulate a test invocation or establish a time cost. [Cargo tree](https://doc.rust-lang.org/cargo/commands/cargo-tree.html).

## 3. Code generation and configuration

**Large generic functions.** Compare IR copies at both the defining and consuming crates. The consumer may instantiate code under its own optimization level. Try keeping the ergonomic generic entry point while moving substantial shared work into a concrete helper.

```rust
fn load(path: impl AsRef<std::path::Path>) -> std::io::Result<String> {
    load_inner(path.as_ref())
}

fn load_inner(path: &std::path::Path) -> std::io::Result<String> {
    std::fs::read_to_string(path)
}
```

The tiny body illustrates the boundary only. Apply to a measured large body, verify IR copies, elapsed time and runtime. Where many concrete types reach a cold boundary, evaluate dynamic dispatch separately. Check allocation, inlining and runtime costs. [TiKV case](https://tikv.org/blog/generics-compile-time-rust/) and [Rust Performance Book](https://nnethercote.github.io/perf-book/compile-times.html).

**Proc macros look expensive.** Distinguish compiling the macro crate, executing it in downstream compilation, and compiling its expanded code. Compare a fresh macro build with a warm downstream edit. Inspect expansion volume before optimizing the macro implementation. Check whether build overrides introduce separate builds of shared dependencies. A faster macro executable cannot remove excessive generated code.

**A profile trial has a surprising result.** Resolve package-specific overrides, wildcard, build override and inherited values. With multiple codegen units and nonzero optimization, `lto = false` can still permit local thin LTO. Compare with `"off"` only as a separate hypothesis. Changing optimization can affect both generic code sharing and local LTO. Check symbols, debugger, runtime and shipped profile independently. [Cargo profiles](https://doc.rust-lang.org/cargo/reference/profiles.html#overrides-and-generics).

## 4. Native code, contention and recurring rebuilds

**Generated bindings or native sources keep rebuilding.** Trace an unchanged run, a real input change, an unrelated edit and deletion of an input. Check rerun paths, missing files, environment, tool versions and directory mtimes. OUT_DIR can retain stale files. Verify removed definitions disappear on the next build. Changes to write behavior alone may leave Cargo invalidation intact. [Build scripts](https://doc.rust-lang.org/cargo/reference/build-scripts.html#change-detection).

**Many cores, slower builds.** Check independent Cargo processes, native build pools, peak memory, swapping and lock wait. A build script inherits a single job slot. Check [jobserver coordination](https://doc.rust-lang.org/cargo/reference/build-scripts.html#jobserver) for nested parallel work. Trial fewer jobs per process with identical total tasks. When most units wait on dependencies, inspect the blocking chain first. A timeline overlap does not prove dependency order. Inspect [unblocking edges](https://doc.rust-lang.org/cargo/reference/timings.html) across runs.

**CI restored a large archive but compiled again.** Separate downloads, restore, compilation, tests and upload. Check actual build and target directories, toolchain, absolute paths, mtimes, flags and native SDK. Compare total job duration with a source-cache-only control. Count saved CPU and transfer overhead separately. Avoid restoring timestamp state artificially to force hits.

**Why did Cargo invalidate this unit?** Prefer stable fingerprint logs on the original toolchain. When the project already uses compatible nightly Cargo, check [build analysis](https://doc.rust-lang.org/cargo/reference/unstable.html#build-analysis) and local help for session recording, `cargo report sessions`, `timings` and `rebuilds`. These need compatible recorded sessions. Switching toolchains changes the experiment. The HTML parser is best effort because [Cargo timings](https://doc.rust-lang.org/cargo/commands/cargo-build.html#compilation-options) are intended for people. Missing tables or timelines are unknowns.
