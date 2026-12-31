# Experimental native Blood browser checker (WebAssembly)

Blood 0.0.29 builds actual freestanding `wasm32-unknown-unknown` with `--emit cdylib`; this package has no WebAssembly imports, native process access, filesystem access, or network effects. It reuses the Blood Modrinth policy, metadata/license system, class/JAR checker, SHA-512 and original-shaped report projection. The JavaScript side owns transport; the standalone API only consumes explicit bytes and JSON.

The stage-three verification built an actual freestanding WASM module (the baseline checker-only build was 1,231,864 bytes) with two allowlisted C ABI exports. The generated header shows two disjoint caller-owned slices for policy requests and three for JAR inspection. No mutable global app state is required. The JS adapter allocates bounded buffers using `blood_alloc`/ `blood_free`, refreshes views after allocation and discards an instance following a trap. Limits: 16 MiB request/response JSON and 200 MiB JAR. These bounds are not a guarantee of browser memory use under adversarial compressed archives.

## Build and check

The workspace includes `browser` and `network`. Use the pinned Blood SDK and a compatible wasm-ld linker (tested LLVM 19.1.7; configure `BLOOD_WASM_LD` if needed).

```sh
blood check .
blood lint .
blood test --engine native
blood test --engine vm
./build_browser.sh /absolute/experimental-browser-output
python3 make_fixture.py /tmp/browser-fixture.jar
node verify_wasm.mjs /absolute/experimental-browser-output/hopper_web_bg.wasm /tmp/browser-fixture.jar /path/to/library-full.json /path/to/hopper-network-oracle
```

The library JSON should come from the actual Blood or original Rust `GET /api/library/full` endpoint. The optional Rust oracle is the existing separate upstream core oracle in the sibling network package's proof folder; it is not a second implementation of the Blood code.

To exercise the unchanged original worker's checker call shape using the actual Blood HTTP server:

```sh
hopper-server-blood /path/to/pinned/hopper 8080 --blood-web-starter-dir /absolute/experimental-browser-output
node verify_worker_bridge.mjs http://127.0.0.1:8080 /tmp/browser-fixture.jar
```

The helper HTTP server remains localhost-only. The option is **distinct** from `--web-dir`, which serves explicitly supplied upstream Rust browser artifacts, and from the prior checker-only `--blood-web-dir` mode. The starter opt-in advertises its narrow resource-only scope. The browser pair's only filenames are `hopper_web.js` and `hopper_web_bg.wasm`. Production JavaScript loads the WASM through the existing worker's same-origin URL; no external fetch is needed to load the module. If a visitor deliberately uses the original check worker for live Modrinth checking, the existing worker performs the metadata and file requests. The local verification uses only synthetic mod metadata/JAR bytes and avoids all external requests.

## Verified and remaining

- The actual release WASM was loaded and executed by Node v24's WebAssembly engine, with no imports. Not merely a native build emulating Wasm.
- Policy functions normalize slugs and project URLs, resolve the version query and choose a file. The checker loaded all 5,680 entries from the actual HTTP JSON response, then inspected the synthetic MIT Fabric resource JAR. It recomputed SHA-512 inside WASM, refused tampered bytes, returned an original-shaped `Checked` and separate evidence, and stopped an all-rights-reserved project before version selection. Both ready and stopped report JSON objects matched the actual unchanged Rust core oracle exactly for these two fixtures.
- The generated JS/WASM pair was served by the next-stage actual native HTTP server. The Node test downloaded and instantiated it, fetched all 5,680 entries, and called the same constructor, `entries`, `start`, `pick` and `check` signatures as the upstream worker; the original-format report was correct.
- The standalone adapter's `check` method returns the complete provenance envelope, and the upstream compatibility shim projects only the existing `checked` JSON because the unchanged original worker requires it. No report claims to have generated or verified a port in Minecraft.
- Browser `port` supports a **strict public MIT Fabric source-starter subset**: resource-only projects and a narrow code-bearing starter with explicit TODO methods for trusted direct `client_tick_pre`, `client_tick_post`, `server_tick` and `render_gui_post` mappings. It does not translate Java gameplay logic, generate key mappings, build a binary or verify gameplay. Unsupported starters fail explicitly and require original Hopper.
- The actual freestanding WASM starter returns a Rust-source project ZIP with the selected exact Horizon or Sunrise pin, SHA-512 reference to original assets/data, original-format manifest, Cargo.toml, no-op Hooks implementation and docs, optional plain English lang JSON and original MIT license. It references the original JAR instead of copying its data or source; target SDK/launcher compilation remains the normal Rust workflow. One allowed license file must contain the original, complete canonical standard MIT grant, credit condition and disclaimer; missing license file gets the same explicit TODO as upstream. Private or restricted licenses, mixins, bundled JARs, unknown dependencies, unsupported resource folders, key mappings, malformed/unsupported metadata and mismatched digest are refused. A class-bearing project is accepted only if every outer classfile was parsed, the class mappings are among the verified direct hook families, no unknown/other/optional code remains, and client/server sides fit; all original classfiles are excluded. It allows no original resource payload other than the plain English lang file and canonical MIT notice and generates no original-JAR reference for code scaffolds. The starter selector uses pinned TOMLs and exact known target builds, not invented pins.
- Original Rust browser starter equivalence was measured at extracted ZIP entry names and uncompressed bytes, not compression container bytes: 3/3 exact archive contents and filename for synthetic Horizon no-license, Horizon explicit build + description/authors/lang/license, Sunrise license/server-side cases. Tests cover rejection of keys, classfiles, closed license, wrong digest and incomplete license notice. They use the original `generate::generate` with the source/target selection from `web/src/lib.rs`, compiled as a separate offline Rust oracle. No external request is made and no game or launcher validation is implied. A wider scanner/starter corpus, memory/timeout testing, real-browser-engine integration, generic/returning/partial/mixin hook skeletons, Java-source translation and private-starter generation remain pending.

## Resource-only starter differential

```sh
# From this browser package directory; use your prepopulated Cargo registry.
cargo build --release --locked --offline --manifest-path proof-rust/Cargo.toml --bin browser-starter-oracle
python3 verify_starter.py /absolute/experimental-browser-output/hopper_web_bg.wasm /path/to/library-full.json /path/to/pinned/hopper/library /path/to/browser-starter-oracle --out starter-parity.json
```

`generate_starter_catalog.py /path/to/pinned/hopper` regenerates the compact pinned target build catalog and refuses an unexpected change to the register hook. The tests compare each file byte-for-byte, including the source manifest and documentation, while allowing normal ZIP implementation differences. The JavaScript starter compatibility shape has `name`, caller-owned `Uint8Array bytes` and a no-op `free()`; developers also receive `scope` and `port_verified:false`. It reuses the official bounded ZIP package rather than depending on the command-line generator executable. Original upstream browser artifacts remain available for any unsupported project.

The WebAssembly result is not a Rust wasm-bindgen binary; it is compiled from the Blood source and a small, explicit JavaScript ABI shim. No generated WASM or vendor code is committed; reproduce builds from source.

## Code-bearing TODO scaffold differential

The additional `verify_code_starter.py` builds deliberately synthetic valid JVM classfile containers that reference known Fabric fields, never executes them, and verifies the native WASM source archive against the unchanged upstream Rust generator. It exercises single client tick, multiple client tick/GUI hooks, server tick and every pinned Horizon/Sunrise build:

```sh
python3 verify_code_starter.py /absolute/experimental-browser-output/hopper_web_bg.wasm /path/to/library-full.json /path/to/pinned/hopper/library /path/to/browser-starter-oracle --all-builds --out code-starter-parity.json
```

23/23 generated code-bearing archives matched the original output filenames and all eight extracted file contents, including the no-op register method, exact pinned hook signatures, sorted imports, explicit TODOs and original documentation. Three refused fixtures exercise an unknown mapping, a client hook on a server-only mod, and unsafe code-dependent data. All three prior resource-only archives and their five refusals remain exact. The build-catalog regenerator now verifies the four exact hook ABIs on every supported pin; a future SDK signature change causes an explicit regeneration failure instead of guessing. This is original-format **source scaffolding**, not translated source logic or completed installable mods, and no game was run.
