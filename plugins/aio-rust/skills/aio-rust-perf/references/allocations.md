# Heap allocations

Each allocation and deallocation usually takes a global lock, updates the allocator's data structures and may make a system call. Small allocations are not necessarily cheaper than large ones. In rustc, cutting about 10 allocations per million instructions gave roughly a 1% speedup. The [Rust Container Cheat Sheet](https://docs.google.com/presentation/d/1q-c7UAyrUlM-eZyTo1pd8SZ0qwA_wYxmPZVOQkoDmH4/) shows how common types are laid out in memory.

If a CPU profile shows `malloc`, `free` or `realloc` as hot, reduce the allocation rate, try an alternative allocator (build.md), or both.

## Find the sites: DHAT and dhat-rs

On Linux use Valgrind DHAT. On other platforms use dhat-rs:

```toml
[profile.release]
debug = 1

[dependencies]
dhat = "0.3"

[features]
dhat-heap = []
```

```rust
#[cfg(feature = "dhat-heap")]
#[global_allocator]
static ALLOC: dhat::Alloc = dhat::Alloc;

fn main() {
    #[cfg(feature = "dhat-heap")]
    let _profiler = dhat::Profiler::new_heap();
    // ... the rest of main
}
```

```sh
cargo run --release --features dhat-heap   # writes dhat-heap.json
```

Open `dhat-heap.json` in the [online DHAT viewer](https://nnethercote.github.io/dh_view/dh_view.html). Profile release builds only, because debug builds are too slow to be useful. `dhat::Alloc` is slower than the normal allocator, so keep it behind the feature flag.

**Reading a DHAT record.** Each allocation point (AP) record has the same fields:

```
Total:     54,533,440 bytes (4.02%, 2,714.28/Minstr) in 458,839 blocks (7.72%, 22.84/Minstr), avg size 118.85 bytes, avg lifetime ...
At t-gmax: 0 bytes ...      <- live at peak memory
At t-end:  0 bytes ...      <- still live at exit (a leak or long-lived data)
Reads/Writes: ...           <- how much the allocated memory is actually used
Allocated at { #1 alloc ... #6 Vec::push ... #7 parse_token_trees_until_close_delim (tokentrees.rs:27) }
```

- To cut the allocation **rate**, sort by "Total (blocks)" and fix the APs with the most blocks per million instructions.
- To cut **peak memory**, sort by "At t-gmax (bytes)", then shrink those types (types.md).
- Low reads or writes per byte mean memory is allocated and barely used. Allocate it lazily or make it smaller.

## Techniques by type

### `Box`
Mainly useful for boxing a field to make a hot type smaller (types.md).

### `Rc` / `Arc`
They share one value instead of copying it, which can save memory. `clone` only increments a count and does not allocate. Wrapping values that are rarely shared adds allocations that would not otherwise happen. `Rc::make_mut`/`Arc::make_mut` give clone-on-write: they clone only when the count is greater than 1.

### `Vec`
A `Vec` is three words: length, capacity and pointer. An empty `Vec` (`vec![]`, `Vec::new`, `Vec::default`) does not allocate. When elements are pushed one at a time, the capacity grows 0 → 4 → 8 → 16 → 32 …, and each step reallocates and copies the elements.

1. Measure the length distribution at the hot site with `counts` (measure.md).
2. If **many vectors are short**, use `SmallVec<[T; N]>` (crate `smallvec`). It stores up to N elements inline and moves to the heap beyond that. Replace `vec![]` with `smallvec![]`. Every operation is slightly slower (it checks inline vs heap), and a large N or T makes the value itself big and slow to copy, so benchmark.
3. If vectors are short **and the maximum length is known**, use `ArrayVec` (crate `arrayvec`). It never falls back to the heap, which makes it a bit faster than SmallVec.
4. If vectors are **long and the size is known**, use `Vec::with_capacity(n)`, `reserve` or `reserve_exact`. A vector that reaches 20 elements takes 1 allocation this way instead of 4. If the maximum length is known, these also avoid allocating extra space. `shrink_to_fit` releases slack but may reallocate.

### `String`
`String` behaves like `Vec<u8>`, and `String::with_capacity` exists too. `SmallString` (crate `smallstr`) works like `SmallVec`. `smartstring` is a drop-in `String` that stores strings under 24 bytes (on 64-bit) inline.

`format!` always allocates. Use a literal when the text is fixed, and `format_args!` or the `lazy_format` crate when the text only gets written somewhere.

### Hash tables
`HashMap`/`HashSet` use one contiguous allocation, like `Vec`, and also have `with_capacity`.

### `clone`, `clone_from`, `to_owned`
- Cloning anything that owns heap memory allocates, except `Rc`/`Arc`.
- `a.clone_from(&b)` reuses `a`'s allocation when possible:
  ```rust
  let mut v1: Vec<u32> = Vec::with_capacity(99);
  let v2: Vec<u32> = vec![1, 2, 3];
  v1.clone_from(&v2);
  assert_eq!(v1.capacity(), 99); // v1's buffer reused
  ```
- Look for hot `clone` calls that are no longer needed (left over from older code, or a mistake) and delete them.
- `to_owned`, `to_string` and `clone` from borrowed data can sometimes be replaced by storing a reference in the struct. That adds lifetime parameters, so do it only where the profile shows the call is hot.

### `Cow`
Use `Cow` to mix borrowed and owned data without promoting every value to owned:

```rust
use std::borrow::Cow;
let mut errors: Vec<Cow<'static, str>> = vec![];
errors.push(Cow::Borrowed("something went wrong"));
errors.push(Cow::Owned(format!("something went wrong on line {}", 100)));
errors.push(Cow::from("something else went wrong"));
errors.push(format!("something else went wrong on line {}", 101).into());
```

Other pairs work too: `&[T]`/`Vec<T>` and `&Path`/`PathBuf`. `Cow::to_mut` clones only on the first write, which suits data that is mostly read-only. `Cow` implements `Deref`, so methods can be called on it directly.

### Reusing collections
- Pass a `&mut Vec<T>` into the function to fill, instead of returning a new `Vec` on every call:
  ```rust
  fn do_stuff(x: u32, y: u32, vec: &mut Vec<u32>) { vec.push(x); vec.push(y); }
  ```
- Keep a "workhorse" collection outside a loop and call `clear()` at the end of each iteration. `clear` keeps the capacity. Add a comment, because readers can no longer see that the iterations are independent. A workhorse can also live in a struct for methods that are called often.

### Reading lines
`BufRead::lines()` allocates a `String` for every line. Reuse a single buffer:

```rust
use std::io::{self, BufRead};
let mut lock = io::stdin().lock();
let mut line = String::new();
while lock.read_line(&mut line)? != 0 {
    process(&line);
    line.clear();
}
```

This works only when `process` can take a `&str`.

## Lock it in: heap usage tests

dhat can assert allocation counts. Put the test in its own file under `tests/`, with one `#[test]` in that file. Each integration-test file runs as its own process, and a single test runs without parallelism, so the global profiler sees only that test:

```rust
// tests/alloc_parse.rs
#[global_allocator]
static ALLOC: dhat::Alloc = dhat::Alloc;

#[test]
fn parse_allocates_at_most_twice() {
    let _profiler = dhat::Profiler::builder().testing().build();
    let _ = mycrate::parse(INPUT);
    let stats = dhat::HeapStats::get();
    dhat::assert!(stats.total_blocks <= 2);
}
```

Integration tests can only call library code, so keep the logic in `lib.rs` and the binary thin. Another option is `cargo test -- --test-threads=1`, which allows unit tests and several heap tests per file at the cost of slower runs. A failing `dhat::assert!` writes a heap profile you can inspect. The optimizer may remove allocations whose results are never used, so assert on real work.
