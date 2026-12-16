# Measure: benchmarks and profilers

## Benchmarks

| Tool | Use for | Notes |
|---|---|---|
| Built-in `#[bench]` | A quick start | Nightly only, because it uses unstable features |
| [Criterion](https://github.com/bheisler/criterion.rs) | Benchmarking functions with statistics | `cargo bench -- --save-baseline before`, change the code, then `cargo bench -- --baseline before` |
| [Divan](https://github.com/nvzqz/divan) | Benchmarking functions with a simpler API | Can also count allocations |
| [Hyperfine](https://github.com/sharkdp/hyperfine) | Timing a whole binary or command line | `hyperfine --warmup 3 'old/app input' 'new/app input'` |
| [Gungraun](https://github.com/gungraun/gungraun) | High-precision `cargo bench` integration that counts instructions | Low variance, good for CI. Needs Valgrind (Linux). |
| [Bencher](https://github.com/bencherdev/bencher) | Continuous benchmarking in CI, including GitHub | Catches regressions over time |
| Custom harness | Large programs | rustc-perf is how the Rust compiler benchmarks itself |

The criterion baseline flags and the hyperfine command line are *outside the book*.

**Choosing a metric.** Wall time matches what users perceive, but it has high variance. Tiny changes in memory layout can cause large swings that then disappear. Cycles or instruction counts vary less, so they are a reasonable alternative for small changes. Summarizing several workloads into one number has no obviously best method, so report each workload separately.

**Benchmark hygiene** (*outside the book*): use the same machine, a quiet system and the same input for both runs. Wrap inputs and outputs in `std::hint::black_box` so the optimizer cannot delete the work being measured.

**No hyperfine installed** (*outside the book*): `/usr/bin/time` and `time -p` report in 10 ms steps, which hides gains on a sub-second run. Copy each build to its own file (`cp target/release/app /tmp/app_before`), then time the copies with a monotonic clock, alternating between them so drift from thermal state or background work hits both equally. Report the median and standard deviation, and treat a difference smaller than one standard deviation as no change:

```python
# bench.py N BIN... : interleaved runs, median and stdev in ms
import statistics, subprocess, sys, time
n, bins = int(sys.argv[1]), sys.argv[2:]
data = open("input.txt", "rb").read()
runs = {b: [] for b in bins}
for b in bins:
    subprocess.run([b], input=data, stdout=subprocess.DEVNULL)  # warm-up
for _ in range(n):
    for b in bins:
        t = time.perf_counter()
        subprocess.run([b], input=data, stdout=subprocess.DEVNULL)
        runs[b].append(time.perf_counter() - t)
for b, r in runs.items():
    print(f"{b} median={statistics.median(r)*1e3:.1f}ms stdev={statistics.stdev(r)*1e3:.1f}ms n={n}")
```

Check that the output is unchanged on every build you compare (`./app < input.txt | cmp - expected.txt`), so a speedup cannot come from doing less work.

## Profilers

| Profiler | Platform | Shows |
|---|---|---|
| [samply](https://github.com/mstange/samply/) | macOS, Linux, Windows | Sampling CPU profile, opened in Firefox Profiler. `samply record target/profiling/app args` |
| [perf](https://perf.wiki.kernel.org/) | Linux | Uses hardware counters. View its output in [Hotspot](https://github.com/KDAB/hotspot) or Firefox Profiler. |
| [Instruments](https://developer.apple.com/forums/tags/instruments) | macOS (Xcode) | General purpose: Time Profiler, Allocations |
| [flamegraph](https://github.com/flamegraph-rs/flamegraph) (`cargo flamegraph`) | Linux; macOS/FreeBSD via DTrace | A flame graph SVG |
| Intel VTune | Windows, Linux, macOS | General purpose |
| AMD μProf | Windows, Linux | General purpose |
| [Cachegrind](https://www.valgrind.org/docs/manual/cg-manual.html) / [Callgrind](https://www.valgrind.org/docs/manual/cl-manual.html) | Linux, some Unixes | Exact instruction counts per program, function and source line, plus simulated cache and branch-prediction data. Also shows inlining (see code.md). |
| [DHAT](https://www.valgrind.org/docs/manual/dh-manual.html) | Linux, some Unixes | Hot allocation sites, peak memory, hot `memcpy` calls (copy profiling mode) |
| [dhat-rs](https://github.com/nnethercote/dhat-rs/) | All platforms | A little less powerful than DHAT and needs small code changes. Setup is in allocations.md. |
| [heaptrack](https://github.com/KDE/heaptrack), [bytehound](https://github.com/koute/bytehound) | Linux | Heap profiling |
| [`counts`](https://github.com/nnethercote/counts/) | All platforms | Ad hoc profiling: add `eprintln!` lines, then count how often each value occurs. Good for domain questions such as "what length are these vectors?" |
| [Coz](https://github.com/plasma-umass/coz) + coz-rs | Linux | Causal profiling: estimates how much speeding up a given line would help overall |

### No profiler installed on macOS (*outside the book*)

macOS ships `/usr/bin/sample`, a sampling profiler that needs no install. It attaches to a running process, so make the workload last at least a few seconds (for example, concatenate the input several times):

```sh
RUSTFLAGS="-C force-frame-pointers=yes" cargo build --profile profiling
cat input.txt input.txt input.txt input.txt > big.txt
./target/profiling/app < big.txt > /dev/null & PID=$!
sample $PID 2 -mayDie -file sample.txt >/dev/null 2>&1; wait $PID
grep -A20 'Sort by top of stack' sample.txt   # hottest leaf functions with sample counts
```

The call tree above that section gives inclusive counts. Divide a function's count by the total to get its share. `xctrace record --template 'Time Profiler' --launch -- ./target/profiling/app` (Xcode command-line tools) records an Instruments trace when you need a GUI.

### Getting useful output

- **Line info:** set `debug = "line-tables-only"` in the profile you profile (the SKILL.md `profiling` profile does this).
- **Standard library frames:** the shipped std has no debug info. To get it, build rustc and std yourself with `[rust] debuginfo-level = 1` in `bootstrap.toml`. The unstable `build-std` option compiles std with your settings, but the file names in its debug info do not point at source files, so Cachegrind and samply still cannot show std source.
- **Broken stacks:** `RUSTFLAGS="-C force-frame-pointers=yes"`, or in `.cargo/config.toml`:
  ```toml
  [build]
  rustflags = ["-C", "force-frame-pointers=yes"]
  ```
- **Mangled names** (`_ZN3foo3barE`, `_RMCs…`): demangle them with [`rustfilt`](https://crates.io/crates/rustfilt). If the profiler handles them badly, switch to the v0 mangling scheme with `-C symbol-mangling-version=v0`.

### Ad hoc length distribution with `counts`

Use this to decide between `SmallVec`, `ArrayVec` and `with_capacity` for a hot `Vec`:

```rust
eprintln!("len {}", v.len()); // temporary, at the hot site
```

```sh
./target/profiling/app input 2> lens.txt && counts lens.txt
```

The output shows whether a few lengths dominate (use the small-size types) or the lengths are long and spread out (reserve capacity).

## Async services and production (*outside the book*)

The book does not cover these. They are well-established tools for the cases it leaves out:

- [tokio-console](https://github.com/tokio-rs/console): live view of tokio tasks, showing poll times, tasks that never complete and waker counts. Use it for latency in async code that CPU profiles miss.
- [pprof-rs](https://github.com/tikv/pprof-rs): an in-process sampling profiler that writes pprof or flamegraph output. Use it where you cannot run an external profiler (containers, an HTTP `/debug/pprof` endpoint).
- `tracing` spans: time request phases, then export with `tracing-opentelemetry` to your observability backend.
