# Types: sizes, hashing, std types, wrappers

## Type sizes

A type that is created often benefits from being smaller: lower peak memory, less memory traffic, less cache pressure. **Types over 128 bytes are copied with `memcpy`** instead of inline code. If `memcpy` is hot, DHAT's copy-profiling mode shows which types are copied and where. Shrinking them to 128 bytes or less removes those calls.

### Measure the layout

`std::mem::size_of::<T>()` gives the total size only. For the full layout use nightly:

```sh
RUSTFLAGS=-Zprint-type-sizes cargo +nightly build --release
# or: rustc +nightly -Zprint-type-sizes input.rs
```

```
print-type-size type: `E`: 32 bytes, alignment: 8 bytes
print-type-size     discriminant: 1 bytes
print-type-size     variant `D`: 31 bytes
print-type-size         padding: 7 bytes
print-type-size         field `.0`: 24 bytes, alignment: 8 bytes
print-type-size     variant `C`: 23 bytes
...
```

The output lists the size and alignment, the discriminant size, each variant from largest to smallest, and each field with its padding. [`top-type-sizes`](https://crates.io/crates/top-type-sizes) shows the same data more compactly.

### Shrinking techniques

- **Field order:** nothing to do. rustc already reorders the fields of structs and enums to minimize size. Only `#[repr(C)]` keeps the declared order, so this differs from Go and C.
- **One oversized enum variant:** box its payload. The enum gets smaller and the rare variant pays for a heap allocation. This is a net win when that variant is rare. `match` patterns become slightly less convenient.
  ```rust
  type LargeType = [u8; 100];
  enum A { X, Y(i32), Z(Box<(i32, LargeType)>) } // was Z(i32, LargeType)
  ```
  Clippy's `large_enum_variant` lint flags the obvious cases.
- **Smaller integers:** store indices as `u32`/`u16`/`u8` and convert to `usize` where they are used. Under the aio-rust lint profile, narrow with `u32::try_from(i)?` and widen with `usize::try_from(x)?`.
- **Boxed slices:** for a `Vec` that will not grow again, `Box<[T]>` takes 2 words instead of 3.
  ```rust
  let bs: Box<[u32]> = v.into_boxed_slice(); // drops excess capacity, may reallocate
  let bs: Box<[u32]> = (1..3).collect();     // no reallocation if the iterator's length is known
  let v: Vec<u32> = bs.into_vec();           // free conversion back
  ```
- **`ThinVec`** (crate `thin_vec`) is 1 word, because the length and capacity live in the heap allocation. It suits fields that are often empty in types created in large numbers, and it can shrink the largest variant of an enum that holds a `Vec`.

### Lock the size in

```rust
// This type is used a lot. Make sure it doesn't unintentionally get bigger.
#[cfg(target_arch = "x86_64")]
static_assertions::assert_eq_size!(HotType, [u8; 64]);
```

The `cfg` matters, because sizes differ between platforms. Checking on x86_64 alone catches regressions in practice. On an arm64-only project (Apple Silicon), use `target_arch = "aarch64"`.

## Hashing

The default hasher is currently SipHash 1-3. It resists collision attacks but is slow, especially for short keys such as integers. If hashing shows up as hot **and HashDoS is not a concern** (keys cannot come from an attacker), try:

| Crate | Types | Character |
|---|---|---|
| `rustc-hash` | `FxHashMap`, `FxHashSet` | Low quality but very fast, especially for integers. The fastest of all hashers tried in rustc. (`fxhash` is an older, less maintained copy.) |
| `fnv` | `FnvHashMap`, `FnvHashSet` | Better quality than Fx, slightly slower |
| `ahash` | `AHashMap`, `AHashSet` | Uses AES instructions where the CPU has them |
| `nohash-hasher` | — | For keys that are already random-looking integers (for example, a newtype around a random ID) |

Results in rustc: fnv → fx was up to 6% faster, fx → ahash was 1-4% slower, and fx → default SipHash was 4-84% slower. Try more than one hasher on your own workload.

**Byte-wise hashing:** `#[derive(Hash)]` hashes each field separately. For a type with no padding, the `zerocopy` and `bytemuck` derives can hash its raw bytes in one pass (see `derive_hash_fast` for details). Whether this helps depends on the hasher and the type, so measure carefully.

### Make the choice stick

After switching the whole codebase, ban the std types in `clippy.toml`:

```toml
disallowed-types = ["std::collections::HashMap", "std::collections::HashSet"]
```

The same approach works for the std locks once you adopt `parking_lot` (below).

## Standard library types

Skim the docs of `Vec`, `Option`, `Result`, `Rc` and `Arc` for methods that help with speed:

- **Zero-filled Vec:** `vec![0; n]` is as fast as any alternative or faster (`resize`, `extend`, unsafe tricks), because it can use zeroed memory from the OS.
- **Removing elements:** `Vec::remove` is O(n) and shifts the rest. `swap_remove` is O(1) but does not keep the order. `retain` removes many elements in one pass, and `String`, `HashSet` and `HashMap` have it too.
- **Eager vs lazy:** `ok_or(expensive())` always evaluates its argument. Use `ok_or_else(|| expensive())`. The same applies to `map_or` → `map_or_else`, `unwrap_or` → `unwrap_or_else` and `Result::or` → `or_else`. Clippy's `or_fun_call` flags them, but it is off by default; enable it with `cargo clippy -- -W clippy::or_fun_call`.
- **`Rc::make_mut` / `Arc::make_mut`:** clone-on-write through a refcounted pointer.
- **`Mutex`, `RwLock`, `Condvar`, `Once`:** `parking_lot` provides versions with similar but not identical APIs. They used to be reliably smaller and faster. The std versions have since improved on some platforms, so measure before switching.

## Wrapper types

Every access through `RefCell`, `Mutex` and similar wrappers costs time. If values are usually accessed together, put them in one wrapper:

```rust
use std::sync::{Arc, Mutex};
struct S { xy: Arc<Mutex<(u32, u32)>> } // instead of x: Arc<Mutex<u32>>, y: Arc<Mutex<u32>>
```

Whether this helps depends on the access pattern, because fields that are accessed independently would now contend for the same lock.
