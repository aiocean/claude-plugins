---
name: aio-rust-perf
description: |
  Use when a Rust program runs too slowly, uses too much memory or produces too large a binary:
  "make this faster", a slow hot loop, high CPU, malloc/free or memcpy high in a profile, peak
  memory growth, a slow HashMap, slow file or stdout I/O, choosing release profile settings
  (LTO, codegen-units, target-cpu, PGO, allocator, opt-level, strip), setting up benchmarks or a
  profiler, or reviewing a change that claims a speedup. Not for compile times: use
  aio-rust-build or aio-rust-build-audit.
when_to_use: |
  rust performance, optimize rust, rust slow, faster rust, profiling rust, flamegraph, samply,
  perf, Instruments, cachegrind, callgrind, DHAT, dhat-rs, heaptrack, criterion, divan,
  hyperfine, gungraun, benchmark, allocations, memcpy, type size, print-type-sizes,
  SmallVec, ArrayVec, ThinVec, Cow, clone_from, with_capacity, FxHashMap, rustc-hash, ahash,
  SipHash, inline, cold, bounds checks, BufWriter, stdout lock, jemalloc, mimalloc,
  codegen-units, lto, target-cpu=native, PGO, cargo-pgo, BOLT, opt-level z, binary size,
  panic abort, parking_lot, rayon, cargo-show-asm, tối ưu hiệu năng, chạy chậm, tốn RAM,
  profile rust, đo hiệu năng
argument-hint: "crate directory and the slow workload (optional)"
effort: high
---

# aio-rust-perf

A change counts as an optimization only when the same benchmark, run before and after, shows the gain. Everything here comes from [The Rust Performance Book](https://nnethercote.github.io/perf-book/) (Nicholas Nethercote), rearranged as a workflow, plus how each technique fits the aio-rust panic-free lint profile. Sections marked *outside the book* add tools the book does not cover.

Rust code is usually fast once the obvious pitfalls are gone. Optimized code is more complex, so only hot code is worth optimizing. The biggest wins usually come from algorithms and data structures, not from low-level tricks.

## The loop

1. **Name the goal.** Choose one metric that matches what the user feels: wall time (batch job), latency (interactive), peak memory, allocation count or binary size. Choose a workload that uses real inputs. Microbenchmarks and stress tests are useful in moderation.
2. **Check the build before anything else.** Benchmark and profile only release builds. Cargo prints `Finished \`dev\` profile [unoptimized + debuginfo]` for a dev build and `Finished \`release\` profile [optimized]` for a release one. Dev builds are commonly 10-100x slower, and that alone explains many "Rust is slow" reports.
3. **Record a baseline.** Use a benchmark you can re-run with saved results: criterion or divan for functions, hyperfine for a whole binary, gungraun for instruction counts. See [measure.md](references/measure.md). Mediocre benchmarking is far better than none.
4. **Profile the release build with line tables** (the `profiling` profile below). Find what is hot. Use more than one profiler, because each one shows different things.
5. **Pick the technique** from the symptom table, using the profile as the evidence.
6. **Change one thing, then re-run the same benchmark.** Keep the change only if the gain is larger than the run-to-run noise. Revert anything that did not help, because optimized code costs readability.
7. **Lock the gain in.** Add a dhat heap-usage test, a static size assertion or a CI benchmark, so a later edit cannot silently undo it. Add a comment that cites the measurement, e.g. "99% of the time this vector has 0 or 1 elements, so handle those cases first".

### Profiling build

Profile settings take effect only in the workspace-root `Cargo.toml`.

```toml
# Release code generation, plus file:line in profiler output.
[profile.profiling]
inherits = "release"
debug = "line-tables-only"
```

```sh
RUSTFLAGS="-C force-frame-pointers=yes" cargo build --profile profiling
# binary lands in target/profiling/
```

Frame pointers improve stack traces. Standard library frames still have no line info, because the shipped std is built without debug info.

## Symptom → technique

| The profile or the goal shows | Try first | Details |
|---|---|---|
| A dev build was measured | `--release`, or the `profiling` profile | this file |
| A free speedup is wanted without code changes | `codegen-units = 1`, `lto = "fat"`, an alternative allocator, `panic = "abort"`, then `target-cpu=native` and PGO. Apply and measure them one at a time. | [build.md](references/build.md) |
| The binary is too large | `opt-level = "z"`/`"s"`, `codegen-units = 1`, `lto = "fat"`, `panic = "abort"`, `strip = "symbols"` | [build.md](references/build.md) |
| `malloc`/`free`/`realloc` are hot | Find the hot allocation sites with DHAT/dhat-rs. Then use `with_capacity`, reused workhorse collections, `clone_from`, `Cow`, `SmallVec`/`ArrayVec`, `read_line` instead of `lines()`, fewer `format!`/`to_string`, or an alternative allocator. | [allocations.md](references/allocations.md) |
| `memcpy` is hot | Types over 128 bytes are copied with `memcpy`. DHAT copy profiling shows where. Shrink the type to 128 bytes or less. | [types.md](references/types.md) |
| Peak memory is high | DHAT `At t-gmax` identifies the types. Shrink them: box a large enum variant, use smaller integers, boxed slices, `ThinVec`. | [types.md](references/types.md) |
| Hashing is hot (`SipHash`/`sip::Hasher` frames) | `FxHashMap`/`FxHashSet` (rustc-hash), `fnv` or `ahash`, but only when keys cannot come from an attacker (HashDoS) | [types.md](references/types.md) |
| Many tiny hot functions that are not inlined | `#[inline]`, `#[inline(always)]`, a split hot/cold variant, `#[cold]` | [code.md](references/code.md) |
| A hot loop indexes slices | Iterate instead, slice before the loop, or re-slice to a known length. Then check the assembly. | [code.md](references/code.md) |
| Iterator overhead: `collect` then iterate again, `chain`, `chunks` | Return `impl Iterator`, use `extend`, `filter_map`, `chunks_exact`, `copied()` | [code.md](references/code.md) |
| Syscalls, `write`, or `println!` are hot | Lock stdout once, use `BufWriter`/`BufReader`, `read_until` for raw bytes | [code.md](references/code.md) |
| Logging, formatting or `assert!` is hot | Skip the work when logging is off. Use `debug_assert!` for non-safety asserts. | [code.md](references/code.md) |
| Lock, `RefCell` or `Mutex` overhead | Put values accessed together in one wrapper. Measure `parking_lot` against std. | [types.md](references/types.md) |
| One core is busy and the rest are idle | rayon or crossbeam, SIMD via `core::arch` | [code.md](references/code.md) |
| Nothing stands out (a flat profile) | Change the algorithm or data structure. Compute lazily. Add a fast path for the 0/1/2-element common case. Put a small cache in front of high-locality lookups. | [code.md](references/code.md) |
| Compile time is the problem | This is the wrong skill: use aio-rust-build or aio-rust-build-audit | — |

## Fit with the aio-rust lint profile

Crates set up with the aio-rust skill deny `indexing_slicing`, `arithmetic_side_effects`, `cast_possible_truncation` and the panic family, and forbid `unsafe_code`. The performance techniques keep that profile intact:

| Book technique | Write it as |
|---|---|
| `get_unchecked` to drop bounds checks (the book calls it a last resort) | Not available, because `unsafe_code` is forbidden. Iterate (`iter`, `zip`, `windows`, `chunks_exact`), or re-slice once with `let s = v.get(..n).ok_or(Error::Short)?;` and iterate over `s`. Confirm the check is gone with cargo-show-asm. |
| `assert!` on index ranges so LLVM drops checks | The fallible re-slice above does the same job without a panic site. |
| Store indices as `u32`/`u16` (smaller integers) | Narrow when storing with `u32::try_from(i)?`. Widen on use with `usize::try_from(x)?` or a `From` impl. |
| `panic = "abort"` | Allowed. It does not change what clippy denies. |
| An alternative allocator (`#[global_allocator]`) | No `unsafe` is needed in your crate. |
| Byte-wise hashing via a derive | `zerocopy`/`bytemuck` derives generate the code, so your crate stays free of `unsafe`. |

## Rationalizations

| Thought | Reality |
|---|---|
| "I can see the hot spot from reading the code." | Bottlenecks are found by profiling, not by reading. Profile first. Most code is not hot, and optimizing it only adds complexity. |
| "It ran faster once, so it's faster." | Wall time is noisy, and tiny changes in memory layout cause large but temporary swings. Repeat runs (criterion/hyperfine), or count instructions or cycles (gungraun, Cachegrind). |
| "Turn on every release setting at once." | Each setting trades compile time, binary size or portability for speed, and some make things slower (fat LTO does not always help). Apply and benchmark one at a time. |
| "Put `#[inline(always)]` on the hot functions." | Inlining effects are unpredictable: a neighbouring function may stop being inlined, or the code gets slower, and compile time grows. Measure after each attribute. |
| "Swap every HashMap for FxHashMap." | FxHash gives no protection against crafted collisions. Use it only where keys cannot come from untrusted input, and try more than one hasher. |
| "parking_lot is faster than std." | That was true in the past. The std locks have improved a lot on some platforms. Measure before switching. |
| "Store references instead of owned strings everywhere." | Lifetimes complicate the code. Do it only where the profile shows the `to_owned`/`clone` is hot. |
| "Profile the dev build, it's quicker to build." | Dev-build hot spots are not release hot spots. Profile the `profiling` profile. |

## Red flags — stop

- You are editing code for speed and no baseline number exists yet.
- The before and after numbers come from different workloads, profiles or machines.
- The report says "faster" without numbers, the tool and the number of runs.
- `unsafe`, `get_unchecked` or `#[allow(clippy::...)]` appears in a performance change.
- A hot path got harder to read and you cannot cite the measurement that justified it.

## Report

Write the report in this order: workload and metric · build profile and flags · baseline (tool, runs, value ± noise) · the profile evidence that chose the target · each change with its after value · changes tried and reverted · regression guards added · what remains unmeasured.
