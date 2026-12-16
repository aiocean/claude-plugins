# Build configuration

You can make a Rust program much faster without changing its code, by changing how it is built. Almost every setting trades one property for another: compile time, runtime speed, memory, binary size, debuggability, profilability or portability. Benchmark each change on its own.

Cargo reads `[profile.*]` only from the workspace-root `Cargo.toml` and ignores profiles defined in dependencies. These settings therefore matter for binaries; a library cannot set them for its users. [`cargo-wizard`](https://github.com/Kobzol/cargo-wizard) walks you through choosing a profile.

## Release build first

`cargo build --release` / `cargo run --release` produce optimized code in `target/release/`. Release builds omit debug assertions, integer overflow checks and debug info. Speedups of 10-100x over dev builds are common.

## Maximum runtime speed

| Setting | Effect | Cost |
|---|---|---|
| `codegen-units = 1` | The compiler stops splitting the crate into parallel units, so it can find more optimizations. Can be faster and smaller. | Slower compiles |
| `lto = false` (default) | Thin *local* LTO. Already on at any opt level above 0. | — |
| `lto = "thin"` | Somewhat more aggressive. Likely faster and smaller. | Slower compiles |
| `lto = "fat"` | Whole-program LTO. Often 10-20% faster or more, and smaller, but **not always**. | Much slower compiles |
| `lto = "off"` | Turns off all LTO, including thin local LTO. Slower runtime, bigger binary. | Use only to speed up compiles |
| Alternative allocator | Large speed and memory wins have been seen in practice. The effect depends on the program and platform. | Larger binary and longer compiles |
| `-C target-cpu=native` | Uses the newest instructions on this CPU (AVX and others). Helps most when there are loops to vectorize. | The binary may not run on older or different CPUs |
| PGO (via [`cargo-pgo`](https://github.com/Kobzol/cargo-pgo), which also does BOLT) | Builds, runs the program on sample data, then rebuilds guided by the profile. Often 10% or more. | Setup effort. Does not work for binaries installed with `cargo install` from crates.io. |
| `panic = "abort"` | Slightly faster and smaller, and may compile slightly faster. A panic still prints a backtrace. | `catch_unwind` stops working |

```toml
[profile.release]
codegen-units = 1
lto = "fat"
panic = "abort"
```

### Allocators

```toml
[dependencies]
tikv-jemallocator = "0.5"   # Linux, macOS
# or: mimalloc = "0.1"      # many platforms
```

```rust
#[global_allocator]
static GLOBAL: tikv_jemallocator::Jemalloc = tikv_jemallocator::Jemalloc;
// or: static GLOBAL: mimalloc::MiMalloc = mimalloc::MiMalloc;
```

On Linux, jemalloc can also use transparent huge pages. That can make the program faster at the cost of more memory. The variable is set at **build** time, and the machine that runs the program must have THP enabled:

```sh
MALLOC_CONF="thp:always,metadata_thp:always" cargo build --release
# some setups need _RJEM_MALLOC_CONF instead
```

### target-cpu

```sh
RUSTFLAGS="-C target-cpu=native" cargo build --release
```

```toml
# .cargo/config.toml
[build]
rustflags = ["-C", "target-cpu=native"]
```

To check that the flag detected your CPU's features, compare `rustc --print cfg` with `rustc --print cfg -C target-cpu=native`. If features are missing, enable them one by one with `-C target-feature=+avx2,...`.

## Minimum binary size

```toml
[profile.release]
opt-level = "z"        # smallest; "s" allows slightly more inlining and loop vectorization
codegen-units = 1
lto = "fat"
panic = "abort"
strip = "symbols"
```

`opt-level = "z"` or `"s"` can make the program slower, so measure. `strip = "symbols"` makes panic backtraces and profiles less useful. You do not need to strip debug info separately: local release builds have none, and since Rust 1.77 the standard library's debug info is stripped in release builds. For more, see [min-sized-rust](https://github.com/johnthagen/min-sized-rust).

## Custom profiles

A profile can sit between dev and release (for example, when dev builds run too slowly for daily use and release builds take too long to compile). Another use is the `profiling` profile in SKILL.md.

```toml
[profile.fastdev]
inherits = "dev"
opt-level = 1
```

## Summary from the book

- For maximum speed, consider `codegen-units = 1`, `lto = "fat"`, an alternative allocator and `panic = "abort"`.
- For minimum size, consider `opt-level = "z"`, `codegen-units = 1`, `lto = "fat"`, `panic = "abort"` and `strip = "symbols"`.
- In both cases, add `-C target-cpu=native` if you do not need broad CPU support, and `cargo-pgo` if your distribution method allows it.
- Benchmark every change, one at a time.

## Compile times (route elsewhere)

Use the **aio-rust-build** skill (Cargo config, debuginfo, sccache, disk) or **aio-rust-build-audit** (`--timings`, rebuild diagnosis, A/B trials). For reference, here is what the book covers on compile times:

- Faster linker: lld is the Linux default since Rust 1.90. mold and wild exist on Linux. The macOS linker is already fast.
- `[profile.dev] debug = false` or `"line-tables-only"`: dev builds 20-40% faster.
- Nightly: `-Zthreads=8` (parallel front end) and `-Zcodegen-backend=cranelift` for dev builds.
- Code changes:
  - `cargo build --timings` shows crates that serialize the build.
  - `-Zmacro-stats` and `cargo-expand` show macros that generate a lot of code.
  - `cargo llvm-lines` shows generic functions that bloat the IR. Fix them by making the function smaller or by moving the non-generic part into an inner `fn`, the way `std::fs::read` does.
  - Replacing very frequent `Option::map`/`map_err` calls with `match` can help.
