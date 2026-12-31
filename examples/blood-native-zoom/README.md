# Native Zoom mod: author-side Blood, launcher-side Rust

This example ports the three host-free scalar functions of real Horizon Zoom v3.1.0, MIT, and reuses the original SDK adapter for settings, state, input and lifecycle. Upstream is [horizon-mods f16d7ff966740aca0e9c285dc7c7efb6879be48d](https://github.com/horizon-rust/horizon-mods/tree/f16d7ff966740aca0e9c285dc7c7efb6879be48d/native/zoom). The original MIT notice is in LICENSE-Zoom. The exact upstream template is retained under blood/generator/zoom-template and integrity-checked. The authored logic is Blood; the emitted source archive contains Rust only, not a Blood runtime. It preserves upstream ID zoom; do not install alongside original Zoom. Its native package manifest is pinned to Horizon b7fad5b4222906033b3a3621924169e9256b1eee, game 26.4.1 and mixins 4b21053b491513f3991272cca1898e39889de06c.

## Run

1. Build the workspace generator (`blood --frozen build generator.main --release --offline -o hopper-generator` from blood/).
2. Run `python3 examples/blood-native-zoom/differential.py blood/hopper-generator` from repository root. This checks exact pinned original formulas; generates Rust from canonical Blood; builds a native Blood probe and Rust probe; requires generated Rust and original Rust formulas to be bit-identical; tests 100,003 deterministic rows with predeclared maximum 2 ULP difference between native Blood and generated Rust for positive finite f32.
3. From examples/blood-native-zoom/logic, `blood --frozen check --offline` and `blood --frozen test zoom_tests.blood --engine vm --offline` / `--engine native`.
4. From root, `blood/hopper-generator native-zoom examples/blood-native-zoom/logic/zoom_logic.blood blood/generator/zoom-template zoom_blood_native.hmod`. Requires new output path. The resulting archive is a Rust source bundle, not a final precompiled binary.
5. For SDK verification, extract to a temporary project, obtain the exact official pinned Horizon SDK, set the path of horizon-mod-api in Cargo.toml to its crates/horizon-mod-api checkout, and run `cargo test --offline` and `cargo build --offline` (Rust and dependencies installed). For admission follow blood/qa/phase3-native-admission/README.md. The archive keeps the package's normal .horizon/sdk portable path; local absolute path is not shipped.

## Measured results

- Three functions: starting zoom clamp; mouse wheel multiplication by 1.25 to a fractional step power followed by clamp; inverse zoom turn multiplier when enabled. State machine, input hooks and settings remain the pinned upstream Rust implementation.
- 100,003 rows × 3 outputs, 300,009 bit-identical values across native Blood and generated Rust, zero maximum ULP/absolute error. Original Rust formula and generated Rust exactly equal for all rows. The test spans startup levels from -20 to just below 44, fractional positive/negative wheel steps from -64 to 63.875, alternating sensitivity. 2 ULP allowed for portability, 0 observed. These are deterministic game-domain cases, not exhaustive f32 equivalence.
- Canonical Blood tests: 2/2 VM and 2/2 native; generator 18/18 VM and 18/18 native; Rust upstream Zoom tests 8/8 against the exact Horizon SDK, offline build succeeds. Generated Rust emits 4 harmless style warnings for redundant parentheses/braces.
- Official pinned Horizon Rust Package::read and index::native::Bundle::read accept the eight-file source archive. No gameplay, native runtime loading, registry publication, or final launcher binary was tested.

| Template entry | SHA-256 |
| --- | --- |
| src/lib.rs | 85ce71e25954cc8c31160f52c567cbe3ed4e871ee2c06d03254bcb61222b43ab |
| LICENSE | b4b374ae9d0f2d8f7be35c6783e41327431da3b5662605da9ba31493630621df |
| assets/zoom/lang/en_us.json | 0ed192c5abb049b2e87bb060d6ba076555b76fbe2d6656e82de873895d2e810c |
| icon.png | 466b2a902e43a5029bb000d2ae294c64ccf64ef4da917ce57248d3f9be0bfb9f |
| generated zoom_blood_native.hmod | 537afbd3482d5536cf9145b46980afc510d084e6251e01959476ce5b11ffdd64 |
