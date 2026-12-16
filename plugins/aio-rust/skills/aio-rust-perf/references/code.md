# Code-level techniques

Clippy's default `perf` lints catch many slow patterns. Run `cargo clippy` first. The book does not repeat what those lints catch, and neither does this file. Some style lints help too: `ptr_arg` turns `&mut Vec<T>` arguments into `&mut [T]`, which removes one level of indirection.

## Inlining

| Attribute | Meaning |
|---|---|
| none | The compiler decides based on opt level, size, whether the function is generic and whether the call crosses a crate boundary |
| `#[inline]` | Suggests inlining |
| `#[inline(always)]` | Strongly suggests inlining. In practice it almost always inlines. |
| `#[inline(never)]` | Strongly suggests not inlining |

- Inlining is **not transitive**. If `f` calls `g` and both should be inlined at `f`'s call site, both need the attribute.
- The best candidates are very small functions and functions with a single call site. The compiler often inlines these anyway, but not always.
- **Checking with Cachegrind:** a function was inlined if and only if its first and last lines show no event counts.
  ```
        .  #[inline(always)]
        .  fn inlined(x: u32, y: u32) -> u32 {
  700,000      eprintln!("inlined: {} + {}", x, y);
  200,000      x + y
        .  }
  400,000  fn not_inlined(x: u32, y: u32) -> u32 {   <- counts on entry = a real call
  ```
- **Large function, one hot call site:** split it so only the hot site is inlined.
  ```rust
  #[inline(always)]
  fn inlined_my_function() { one(); two(); three(); }  // call from the hot site

  #[inline(never)]
  fn uninlined_my_function() { inlined_my_function(); } // call from the cold sites
  ```
- **Outlining:** move rarely run code (error paths, slow fallbacks) into its own function marked `#[cold]`. The hot path then compiles to better code.
- Re-measure after every attribute. The result can be no change (because a neighbouring function stopped being inlined) or slower code, and cross-crate inlining increases compile time.

## Iterators

- Do not `collect` into a `Vec` that is only iterated again. Return `impl Iterator<Item = T>` instead. Sometimes this needs an extra lifetime on the return type.
- Use `extend(iter)` to add to an existing collection, instead of `collect` and then `append`.
- When you write your own iterator, implement `size_hint` or `ExactSizeIterator::len` where possible, so `collect` and `extend` can allocate once.
- `chain` can be slower than a single iterator, so avoid it in hot loops. `filter_map` can be faster than `filter` followed by `map`.
- Use `chunks_exact` instead of `chunks` when the chunk size divides the length exactly. When it does not, `chunks_exact` plus `.remainder()` is often still faster. The same applies to `rchunks_exact`, `chunks_exact_mut` (`into_remainder`) and `rchunks_exact_mut`.
- `iter().copied()` over small `Copy` items such as integers gives the consumer values instead of references, and LLVM may generate better code. This is an advanced change, so check the assembly.

## Bounds checks

Indexing a slice or `Vec` checks bounds. In hot loops this costs time, though less often than people expect. Safe ways to let LLVM remove the checks:

1. Iterate instead of indexing (`iter`, `zip`, `windows`, `chunks_exact`).
2. Take a slice of the `Vec` before the loop and index the slice inside it.
3. Tell the compiler the range up front. The book uses `assert!`. Under the aio-rust lint profile, re-slice once with a fallible call: `let s = v.get(..n).ok_or(Error::Short)?;`, then loop over `s`.

The [Bounds Check Cookbook](https://github.com/Shnatsel/bounds-check-cookbook/) covers the hard cases. `get_unchecked` / `get_unchecked_mut` are `unsafe`, and the aio-rust lint profile forbids `unsafe_code`, so do not use them. Whichever method you use, confirm with cargo-show-asm (below) that the check really disappeared.

## I/O

- **Locking:** `print!` and `println!` lock stdout on every call. For repeated writes, lock once:
  ```rust
  use std::io::Write;
  let stdout = std::io::stdout();
  let mut lock = stdout.lock();
  for line in lines { writeln!(lock, "{}", line)?; }
  ```
  stdin and stderr can be locked the same way.
- **Buffering:** Rust file and socket I/O is unbuffered. Many small reads or writes need `BufReader` or `BufWriter`:
  ```rust
  use std::io::{BufWriter, Write};
  let mut out = BufWriter::new(std::fs::File::create("test.txt")?);
  for line in lines { writeln!(out, "{}", line)?; }
  out.flush()?; // explicit, so a flush error is reported instead of dropped
  ```
  A missing buffer is most often on the write side, because buffered and unbuffered writers share the `Write` trait and the code looks the same. stdout can be both locked and buffered.
- **Lines:** `read_line` into one reused `String` (allocations.md).
- **Raw bytes:** UTF-8 validation costs a little on every `String` read. If you do not need text, use `BufRead::read_until`. Crates exist for byte-oriented line reading ([linereader](https://github.com/Freaky/rust-linereader)) and byte strings ([bstr](https://github.com/BurntSushi/bstr)).

## Logging and debugging

- Do no work for a log or debug message that is switched off, including collecting the data it would print. Check the level first, or make the expensive argument lazy.
- `assert!` always runs, while `debug_assert!` runs only in dev builds. Turn hot asserts that are not needed for safety into `debug_assert!`.

## Machine code

For a small, very hot piece of code, read the generated assembly. Look for leftover bounds checks, missed vectorization and calls that should have been inlined.

- [Compiler Explorer](https://godbolt.org/) for snippets.
- [`cargo-show-asm`](https://github.com/pacak/cargo-show-asm) for whole projects: run `cargo asm` to list the functions, then pass the path of the one to inspect.
- `core::arch` provides architecture-specific intrinsics, many of them SIMD.

## Parallelism

The book does not cover this in depth. Starting points:

- Thread-based parallelism: [`rayon`](https://crates.io/crates/rayon) (`par_iter` for data parallelism), [`crossbeam`](https://crates.io/crates/crossbeam), and the book [Rust Atomics and Locks](https://marabos.nl/atomics/).
- SIMD: [the state of SIMD in Rust, November 2025](https://shnatsel.medium.com/the-state-of-simd-in-rust-in-2025-32c263e5f53d).

## General principles

- Optimize hot code only. Optimized code is more complex and takes longer to write.
- The biggest wins usually come from changing algorithms or data structures.
- Write code that suits the hardware: fewer cache misses and fewer mispredicted branches.
- Small speedups add up when there are enough of them.
- A hot function gets faster in two ways: make it faster, or call it less often.
- Removing needless slowness is easier than adding clever speedups.
- Do not compute what is not needed. Lazy, on-demand computation often wins.
- Check for the simple common case first and fall back to the general code. Special-casing collections of 0, 1 or 2 elements often wins when small sizes dominate.
- For repetitive data, store common values compactly and put rare values in a fallback side table.
- Measure how often each case occurs and handle the most common one first.
- Put a small cache in front of lookups that tend to repeat the same keys.
- Comment non-obvious optimized code and cite the measurement that justified it.
