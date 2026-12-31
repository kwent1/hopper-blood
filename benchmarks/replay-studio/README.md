# Replay Studio: real-mod Blood/Rust benchmark

This is a host-independent developer benchmark of two **actual modules** from [Horizon Replay Studio v0.2.1](https://github.com/horizon-rust/horizon-mods/tree/f16d7ff966740aca0e9c285dc7c7efb6879be48d/native/replay-studio), pinned to commit `f16d7ff966740aca0e9c285dc7c7efb6879be48d`. It is **not a complete mod port**, a game benchmark, a native Horizon mod ABI implementation or a claim that Blood-generated .hmod archives can run in Horizon.

## What was ported

- `spline.rs`: camera-track insertion/replacement, reverse-linear segment lookup, nonuniform Hermite interpolation of all three position coordinates and yaw/pitch/roll/FOV, shortest-angle turns including half-turn continuity, endpoint holds, sampled camera path, f32 YXZ quaternion rotation and f64 frustum geometry. The JSON schema is preserved through a vector adapter for the fixed-size position array.
- `values.rs`: sorted insert/replacement, finite-value filtering, stable duplicate-time elimination and clamping, binary-search eased interpolation for playback speed and time of day, wheel stepping and label formatting.
- Ten corresponding tests from the actual upstream Rust modules execute in Blood. All 10 pass in both the Blood VM and native modes; blood check passes and blood lint reports zero findings. The Rust oracle compiles the **unmodified** source files directly using the module path attribute, not rewritten Rust logic. Rust uses its actual glam and serde dependencies; the lockfile pins glam 0.30.10, serde 1.0.230 and serde_json 1.0.158.

The upstream copies and license live in `upstream/`. MIT, Copyright (c) 2026 Horizon contributors. The upstream `spline.rs` specifically preserves the pre-LGPL Studio provenance: Copyright (c) 2026 Ludovic Marie and the Horizon contributors. The benchmark files preserve that notice. SHA-256 values of pinned primary-source files (also matched the downloaded copies):

| File | SHA-256 |
|---|---|
| spline.rs | `a0db5d0d1bbeb2633aef94ef0d32c6a3bcdd6662883ed6ebc04d972df133d524` |
| values.rs | `a4ab9d38b2577a77c0349b5db9612c09b995f62baebb1c1b51f7851e10faf445` |
| LICENSE | `5fdc233c38189b199d13c6cd654678422e8fb18ce92dd620e9640436c2187c21` |

## Numerical differential

The independent harness builds 97 unevenly spaced keyframes and timeline points in both languages, round-trips the camera track through each implementation’s JSON serializer, and emits identical record layouts. The Rust oracle also exposes the original quaternion/frustum functions. The comparison uses full widened f32 values rather than comparing distinct shortest decimal renderings of f32 versus f64.

| Record | Rows | Numeric fields | Maximum absolute difference |
|---|---:|---:|---:|
| Camera pose and eased timeline value | 2,048 | 16,384 | 0 |
| Sampled camera path | 292 | 876 | 0 |
| Rotation quaternions | 97 | 388 | 5.96046448e-8 |
| Frustum line segments (including notch flag) | 970 | 6,790 | 4.16536679e-7 |
| Wheel steps | 512 | 1,024 | 0 |
| Finite/clamped/deduplicated timeline points | 3 | 6 | 0 |
| **Total** | **3,922** | **25,468** | — |

All 1,024 speed and clock labels also matched exactly. The quaternion and frustum tolerances are absolute 2e-6, allowing f32 rounding and SIMD arithmetic-order differences versus glam; the step tolerance is 1e-11 absolute or relative, whichever is larger. Other numeric comparisons are exact. See `results.json`; `compare.py` regenerates `rust-fixture.tsv` and `blood-fixture.tsv`. These tests cover finite inputs, including clamped and wrapped angles, not every possible invalid JSON, non-finite camera input or floating-point environment. The generated native mod remains Rust.

## Native runtime

Linux x86-64 (AMD EPYC 9V45), Blood 0.0.29, Clang/LLD 19, Rust 1.101.0. Native release, x86-64-v3, optimization level 3, checked integer arithmetic in both languages, no LTO. Each process builds its own track of 513 keyframes and 513 tidied timeline points, warms up with 20,000 queries, then times the same 500,000 deterministic camera and timeline queries. Preparation/warm-up and process startup are excluded from **kernel** time but included in process wall time. We used 11 interleaved trials per language, pinned to the same logical CPU (8), reversing execution order every trial. The checksummed sum is identical: 96310349.82405224.

| Metric | Rust median (min–max) | Blood median (min–max) |
|---|---:|---:|
| Kernel | 132.66 ms (123.16–143.35) | 137.12 ms (105.02–177.31) |
| Full process | 139.76 ms (129.99–152.17) | 144.62 ms (111.92–185.46) |

Blood's median kernel time is about 3.36% higher; the ranges overlap. This is runtime parity at the resolution of this experiment, not a universal speed advantage. The developer-loop benchmark below separately measures build/test latency. This CPU is shared; the trials are not an isolated hardware microbenchmark.

## Reproducing

Install the pinned Blood toolchain plus LLVM/Clang 19, and a compatible Rust toolchain. Fetch Rust dependencies once. In this directory run:

```sh
export BLOOD_CPU=x86-64-v3 BLOOD_JOBS=2 CARGO_BUILD_JOBS=2
export RUSTFLAGS="-C target-cpu=x86-64-v3"
# Set BLOOD_CACHE_DIR outside the source checkout when using a custom cache.
cargo fetch --manifest-path rust/Cargo.toml --locked
cargo test --manifest-path rust/Cargo.toml --release --locked --offline
(cd blood && blood --all-errors check && blood test --engine vm && blood test --engine native)
cargo build --manifest-path rust/Cargo.toml --release --locked --offline
(cd blood && blood build --release --opt 3 --lto off -o ../blood-oracle)
python3 compare.py rust/target/release/replay-studio-oracle ./blood-oracle --repeats 11 --output .
# Optional: --cpu <allowed logical CPU> pins interleaved trials.
# Use scratch and cache roots outside each other's checkout boundaries.
python3 measure_tests.py --scratch /tmp --cache-root /path/to/build-cache --warm-repeats 5
```

The author-loop measurement copies the sources to a new temporary directory, uses empty compiler build caches and pre-fetched dependencies, and edits only the copied MIN_SPEED constant for a warm changed-source case. It restores the copied constant afterwards. No game, network or Horizon runtime is needed.

## Developer test-loop timing

The same ten tests from upstream were executed by `cargo test --release --locked --offline` and `blood test --release --engine native --offline`. Both used two build workers and release compilation with x86-64-v3. Compiler artifacts started empty, dependencies were downloaded before timing, and Blood's verdict cache was disabled so every reported test actually ran. Cold, warm changed-source and restored-source are single observations; unchanged warm timings are medians of five interleaved trials. Results were measured in an independent temporary source copy, not the source package shipped here.

| Scenario | Rust | Blood |
|---|---:|---:|
| Cold build and 10 tests (1 trial) | 8.452 s | 2.213 s |
| Unchanged warm test run (median of 5) | 12.46 ms (11.52–14.85) | 108.36 ms (104.31–119.14) |
| After real one-line MIN_SPEED edit (1 trial) | 556.63 ms | 522.77 ms |
| After restoring the original line (1 trial) | 535.08 ms | 116.60 ms |

The initial cold workflow was about 3.82x faster in Blood, the edited-source observation about 1.06x faster, and restoring the line about 4.59x faster. The unchanged warm workflow was about 8.70x faster in Rust. Rust cold time includes compiling downloaded glam/serde dependencies, whereas Blood uses its released compiler-standard-library bundle. These are real author-workflow elapsed measurements, not a language/compiler theorem or an isolated comparison of type-checkers. Every trial ran all 10 tests successfully. Raw timings are retained in `author-tests.json`; the measurement script generates per-run `test-*.log` files.

## Remaining boundaries

The source pair is 453 lines, not the complete Replay Studio mod. It does not include the editor, camera input, renderer, replay browser, persistence with Horizon host services, game simulation or server code. The original Horizon-mod-api / Rust WASM integration remains unchanged. This benchmark validates author-side pure logic, not full replay recording, playing, or .hmod game loading. Extremely malformed or non-finite input is not claimed equivalent (for instance, the Blood timeline evaluator returns None for NaN query time rather than relying on Rust's unchecked partition-boundary panic). The supported, tidied timeline finite domain was exercised.
