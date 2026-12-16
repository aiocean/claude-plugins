# T-010: Publish Rust runtime performance
> Package The Rust Performance Book as the aio-rust-perf skill in aio-rust 1.3.0.
- **priority**: medium
- **effort**: M
- **completed**: 2026-12-16

## Criteria
- [x] The marketplace and plugin manifests agree on 1.3.0 and Claude recognizes all five skills.
- [x] An agent following only the skill speeds up a slow Rust program with byte-identical output.

## Evidence
2026-12-16 — Claude plugin validation passed and the marketplace validator passed 633 checks. A test agent given only the skill took a word-frequency program from 0.84 s to 0.20 s (release, median of interleaved runs) through reused buffers, FxHashMap and a locked BufWriter, and rejected codegen-units=1, fat LTO and panic=abort as within noise. Its run on macOS without samply or hyperfine added the `sample` and interleaved-timer fallbacks to measure.md; both were re-run on the same program.
