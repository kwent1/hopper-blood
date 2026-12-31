# Blood Pulse: Blood-first development, Rust-native Horizon distribution

This is a small working **source-generation proof of concept**, not a new compiler backend for Horizon. It demonstrates the requested division of work: the developer writes and tests game logic in Blood; an actual Blood program translates a supported subset of that logic to Rust; the player receives an ordinary native Horizon source mod that the stock launcher can compile in its existing Rust workflow.

The mod increments a wrapping 32-bit tick counter on `client_tick_post`. On `render_gui_post` it draws a small 18×8 GUI-pixel marker at (8,8) using the tint returned by the generated function: green for ticks modulo 120 in 0–39, amber in 40–79 and blue in 80–119. Its rendering is observable in a game with the relevant HUD hook active. The actual game was not launched during this test.

## Layout

- `logic/pulse.blood` is the single canonical implementation of the three-phase tint function.
- `logic/pulse_tests.blood` verifies the seven boundary points, periodicity over 100,000 ticks, and the maximum u32 input. `logic/corpus.blood` emits deterministic pairs of ticks and actual Blood-computed colours.
- `codegen/codegen.blood` is a compact source-to-source compiler **implemented in Blood**. It tokenizes and validates the full canonical function before emitting Rust. The emitted Rust depends on the source literals, not a hand-maintained copy of the algorithm.
- `mod/src/pulse.rs` is the actual generated Rust. `mod/src/lib.rs` is only the Horizon SDK hook adapter. `mod/Cargo.toml` has the required SDK path and no build script.
- `rust-proof/` builds a standalone executable against the exact generated `mod/src/pulse.rs`; it executes equivalent logic tests and emits the same corpus.
- `dev.py` checks/tests Blood, regenerates Rust atomically, executes the Rust tests and builds both executables, and verifies byte-for-byte parity. `bench.py` measures the isolated pure-logic development cycle. `timings.json` contains the actual sample timings.

## Reproduce

Use the verified Blood **0.0.29** toolchain and its `std-store`, Rust **1.101.0**, Clang 16+ (the test used Clang 19), Python 3, and place the compilers on PATH. Use a writable scratch directory outside the project checkout for build products.

```sh
blood --version
rustc --version
python3 dev.py --scratch /path/outside/checkouts/pulse-work
```

After modifying the canonical Blood function, update tests if the intended behaviour changed. `dev.py --generate-only --scratch ...` runs Blood checks and VM tests and regenerates Rust without the native parity corpus. The previously generated file is not replaced when the translator refuses input.

The accepted grammar is intentionally narrow:

```blood
namespace pulse_logic
pub fn tint(tick: u32) -> u32 {
    if tick % 120 < 40 { 0xFF40D060 }
    else if tick % 120 < 80 { 0xFFFFC040 }
    else { 0xFF5080F0 }
}
```

The namespace, function signature, branch shape and operands are fixed. The numeric values come from the source. The period must be nonzero, identical at both modulo expressions, representable as a u32, and greater than both strictly ordered, nonzero cuts. ARGB values must be eight-digit hexadecimal literals. Whitespace is ignored; unknown tokens, comments, additional declarations, different types/operators or invalid values cause refusal rather than speculative translation. A separate test changes the period/cuts and checks that the emitted Rust actually changes. There is no general Blood→Rust typechecker, borrow checker, effect lowering, generic translation, async translation or native FFI support here.

## Compile and use the native mod

The `mod/` directory is a conventional Horizon native source project pinned to game **26.4.1**, Horizon commit **b7fad5b4222906033b3a3621924169e9256b1eee** and mixins **4b21053b491513f3991272cca1898e39889de06c**. The end-user does not need Blood. With the official matching SDK and `cargo-horizon-mod` installed:

```sh
cp -r mod /path/outside/checkouts/blood_pulse_mod
cd /path/outside/checkouts/blood_pulse_mod
cargo horizon-mod check
cargo horizon-mod build
cargo horizon-mod check target/horizon-mod/blood_pulse.hmod
```

That is the official SDK's normal build flow, requiring signed prebuilt SDK slices for the platform. The provided `artifacts/blood_pulse.hmod` (1,276 bytes; SHA-256 `d5f76b3302371dbb1e7e150bd55fada235a7ee78d89e4e23344b8d4897be24e2`) was packaged by the pinned official `horizon_mod_package::Package::pack_directory` and re-read successfully by `Package::read` and `index::native::Bundle::read`. Its four entries are `horizon-mod.toml`, `Cargo.toml`, `src/lib.rs`, and `src/pulse.rs`; no `.blood`, `.a`, `build.rs`, executable or dynamic library is in the archive. The SDK adapter was also checked by Cargo against the actual pinned Horizon source API with Rust 1.101.0; the signed distributed SDK/launcher uses its own toolchain and was not compiled or started in this test. The package is native source, not a precompiled game library. It contains no generated uses.json, so compatibility is not advertised for any build other than its exact pin. For a reproducible offline packaging check using the unchanged pinned Horizon source package reader/writer, see [admission/README.md](admission/README.md). Install it in the game's `horizon-native-mods/` and review/approve native code in the launcher as usual. Do **not** bypass its trust requirements. See [native mod tutorial](https://github.com/horizon-rust/horizon/blob/b7fad5b4222906033b3a3621924169e9256b1eee/docs/modding/src/tutorials/03-native-mod.md), [native build process](https://github.com/horizon-rust/horizon/blob/b7fad5b4222906033b3a3621924169e9256b1eee/docs/modding/src/how-to/native-mods/04-what-the-launcher-does.md), and [package manifest](https://github.com/horizon-rust/horizon/blob/b7fad5b4222906033b3a3621924169e9256b1eee/docs/modding/src/reference/manifest.md).

**Why not put the Blood static library and a build.rs inside the archive?** At this pinned Horizon revision the launcher rejects mod-local build scripts via `E_NATIVE_BUILD_SCRIPT` in the prebuilt route and the SDK tool independently refuses them. The package's source-file rules accept only specific source paths/extensions; `.blood` files and binary archives are not part of the ordinary native Rust source package. The generated package therefore contains only standard manifest and Rust source; the Blood compiler is a developer-side tool. See [launcher refusal](https://github.com/horizon-rust/horizon/blob/b7fad5b4222906033b3a3621924169e9256b1eee/launcher/src/native_mods/prebuilt.rs#L301-L319), [SDK tool refusal](https://github.com/horizon-rust/horizon/blob/b7fad5b4222906033b3a3621924169e9256b1eee/crates/cargo-horizon-mod/src/dev.rs#L164-L182), [source-file whitelist](https://github.com/horizon-rust/horizon/blob/b7fad5b4222906033b3a3621924169e9256b1eee/crates/horizon-mod-package/src/manifest.rs#L802-L811). No hidden embedded machine code, executable payloads, disguised binaries or approval bypass.

## Test evidence

Linux x86-64, Blood 0.0.29 and Rust 1.101.0.

| Check | Result |
|---|---|
| Blood canonical logic, check and lint | Pass, zero lint findings |
| Blood canonical logic, VM / native release | 3/3, 3/3 |
| Blood source translator, check and lint | Pass, zero lint findings |
| Blood source translator, VM / native release | 3/3, 3/3 |
| Standalone generated Rust logic, cargo test --release | 3/3 |
| Pinned Horizon source API, Cargo check of actual SDK hook adapter | Pass |
| Official Horizon Package::pack_directory, Package::read and native Bundle::read | Pass |
| Separate Blood native and generated Rust native executables | 100,003 output rows exactly equal (0..99,999, plus u32::MAX−2..u32::MAX) |
| SHA-256 of each corpus | `ad351a2c6600492df0c73fb5bfdb47188764edc1125ea51b09ab65e9af877242` |

The corpus confirms the tested inputs; it is not exhaustive over all u32 values. The grammar is restricted so the emitted operators have the same arithmetic interpretation: unsigned modulo by a nonzero constant and comparisons, no overflow, narrowing or failure conversion. This proof does not claim parity for all Blood constructs or general Hopper Java conversions.

### Measured developer cycle

These are actual process wall-clock medians in milliseconds, from five paired fresh-cache and warm repetitions of each command, on the same Linux VM. Build/store directories were fresh per cold measurement but the OS page cache was not reset. Compiler startup is included. All tests execute the same three cases; Blood test verdict caching is disabled. The separate VM result is not a native-code compiler comparison.

| Command | Cold median | Warm median |
|---|---:|---:|
| Blood check | 85.854 ms | 5.062 ms |
| Rust cargo check --release | 77.568 ms | 7.626 ms |
| Blood test --engine vm | 620.041 ms | 338.142 ms |
| Blood test --engine native --release | 612.235 ms | 93.643 ms |
| Rust cargo test --release | 140.277 ms | 11.596 ms |

**Blood was not faster overall in this tiny fixture**: only repeated check was slightly quicker. The checked source is just the pure logic and its corpus driver, not the real SDK adapter, generator overhead, downloader or launcher. Do not infer whole-game or large-mod compile times from this microbenchmark; larger real projects need their own measured development loops. The compiler's VM mode and Rust-native release are deliberately distinguished.

To repeat the measurements (separate scratch path):

```sh
python3 bench.py --scratch /path/outside/checkouts/pulse-timings --samples 5 --output timings.json
```

The approach can reduce developer dependence on slow SDK rebuilds while iterating on isolated logic, regardless of which language wins this particular microbenchmark. The testable boundary is the logic, not the game-facing adapter.

## Final source SDK build and timings

The generated Rust adapter passed both `cargo check` and `cargo build --offline --locked` in a separate checkout against the real pinned Horizon source API using Rust/Cargo 1.101.0. The latter code-generation build took approximately 103 seconds with dependencies and previous check artifacts already cached; the initial SDK dependency check took approximately 93 seconds. This was not a clean full-game build. The warm measured wall-clock times for the SDK adapter were:

| Operation | Time |
|---|---:|
| Unchanged Cargo check | 0.1631 s |
| Cargo check after editing a tint literal | 0.2013 s |
| Cargo build after editing a tint literal | 0.2171 s |
| Cargo build after restoring the original tint | 0.2036 s |

Edits were performed only in the isolated verification copy. The packaged generated source remained unchanged. These measurements are not the same workload as the standalone Blood logic tests, so they must not be used as a direct compiler speed ratio. The official signed SDK/launcher and actual gameplay were not run.
