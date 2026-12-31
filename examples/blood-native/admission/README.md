# Native .hmod admission and source SDK compilation

This helper uses the actual Horizon source at commit `b7fad5b4222906033b3a3621924169e9256b1eee` to validate the generated Rust-only output. It does not modify the input checkout, portable mod manifest, or Rust-generated files.

```sh
# Point CARGO_TARGET_DIR outside the checkout to retain build caches across runs.
python3 admission/verify.py /path/to/horizon-source --source-check
# If the exact registry dependencies have been cached:
python3 admission/verify.py /path/to/horizon-source --source-check --offline
```

The first phase calls Horizon's `Package::read` (project), `Package::pack_directory`, `Package::read` (archive) and `index::native::Bundle::read`. The archive contains `horizon-mod.toml`, `Cargo.toml`, `src/lib.rs`, and `src/pulse.rs`. It contains no Blood source, Blood runtime/static library, precompiled executable or build script. The optional second phase builds a temporary developer copy with its SDK dependency redirected to the exact Horizon source crate, instead of the portable SDK path in the distributable. Both Cargo invocations have pinned lockfiles for this developer verification and are not part of the packaged mod.

Original manifest/API source evidence:

- `crates/horizon-mod-package/src/manifest.rs:690`: requires `capabilities = ["registries"]` (including native mods).
- `crates/horizon-mod-package/src/manifest.rs:802`: flat native source paths limited to Cargo manifests/lock, optional build.rs, .rs/.toml under src and supported top-level license/readme files; the archive reader rejects unsupported paths. Actual negative fixtures for `src/pulse.blood` and `libpulse.a` were refused; an ELF resource was refused as executable content.
- `launcher/src/native_mods/prebuilt.rs:301–319`: detects and refuses the mod's own build script (`E_NATIVE_BUILD_SCRIPT`); `registry_generate.rs` similarly rejects local path crate build scripts.
- `crates/cargo-horizon-mod/template/native/api.toml`: the portable SDK dependency is `.horizon/sdk/api/crates/horizon-mod-api`.
- Pinned client hook signatures: `client_tick_post(&self, host: &mut dyn ClientHost, event: &mut ClientTickPostEvent)` and `render_gui_post(&self, host: &dyn ClientHost, event: &mut RenderGuiPostEvent<'_>)`. `crates/horizon-mod-vocab/src/host/draw.rs:103`: `fill(&mut self, rect: [f32; 4], argb: u32)`.
- `docs/modding/src/how-to/native-mods/01-the-mods-crate.md` explains the launcher's compiled native mod pipeline; `launcher/src/rust_toolchain.rs` and `tools/ci/rust-version` pin its Rust compiler to 1.99.1 at this revision.

Verified locally with Rust/Cargo 1.101.0: official package admission passed, and the temporary source API adapter passed both `cargo check --offline --locked` and `cargo build --offline --locked`. Repeating the official packer/reader with the portable helper offline yielded an identical archive (1,276 bytes; SHA-256 `d5f76b3302371dbb1e7e150bd55fada235a7ee78d89e4e23344b8d4897be24e2`). The launcher's signed prebuilt SDK, its own pinned Rust 1.99.1, and a running game were not exercised here. A source API compile does not establish real gameplay or launcher binary ABI compatibility. The end-user package follows the stock Rust source layout; no Blood compiler is needed by the player.

The developer-side Blood logic/differential Rust corpus belongs to the adjacent native-bridge proof. Timing a warm pure Blood logic check and a cold Cargo build of the actual SDK adapter measures different work and must not be represented as a compiler speed ratio.


## Measured SDK-side iteration costs

Observed on this Linux development environment with Rust 1.101.0 and two Cargo workers. The initial source SDK dependency check took 1m33s. The full adapter check reported 2m11s while waiting on a concurrently used Cargo build lock. The subsequent SDK adapter build, with its check artifacts and dependencies cached, took 1m43s. These are setup/codegen observations, not isolated timing samples.

A warm measurement varied one generated ARGB tint constant only in a temporary source-check copy (the actual artifact/source remained unchanged; the copy was restored afterward):

| Operation | Measured wall time |
| --- | ---: |
| Unchanged SDK adapter Cargo check | 0.1631 s |
| Changed tint SDK adapter Cargo check | 0.2013 s |
| Changed tint SDK adapter Cargo build | 0.2171 s |
| Restored tint SDK adapter Cargo build | 0.2036 s |

All exited 0. A warm source adapter compile with an already-built SDK and a Blood-only kernel check are different workloads; no universal runtime or build speed advantage is implied.
