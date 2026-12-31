# Experimental native Blood browser checker (WebAssembly)

Blood 0.0.29 builds actual freestanding `wasm32-unknown-unknown` with `--emit cdylib`; this package has no WebAssembly imports, native process access, filesystem access, or network effects. It reuses the Blood Modrinth policy, metadata/license system, class/JAR checker, SHA-512 and original-shaped report projection. The JavaScript side owns transport; the standalone API only consumes explicit bytes and JSON.

The stage-three verification built a 1,231,864-byte WASM module with two allowlisted C ABI exports. The generated header shows two disjoint caller-owned slices for policy requests and three for JAR inspection. No mutable global app state is required. The JS adapter allocates bounded buffers using `blood_alloc`/ `blood_free`, refreshes views after allocation and discards an instance following a trap. Limits: 16 MiB request/response JSON and 200 MiB JAR. These bounds are not a guarantee of browser memory use under adversarial compressed archives.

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
hopper-server-blood /path/to/pinned/hopper 8080 --blood-web-dir /absolute/experimental-browser-output
node verify_worker_bridge.mjs http://127.0.0.1:8080 /tmp/browser-fixture.jar
```

The helper HTTP server remains localhost-only. The option is **distinct** from `--web-dir`, which serves explicitly supplied upstream Rust browser artifacts. The browser pair's only filenames are `hopper_web.js` and `hopper_web_bg.wasm`. Production JavaScript loads the WASM through the existing worker's same-origin URL; no external fetch is needed to load the module. If a visitor deliberately uses the original check worker for live Modrinth checking, the existing worker performs the metadata and file requests. The local verification uses only synthetic mod metadata/JAR bytes and avoids all external requests.

## Verified and remaining

- The actual release WASM was loaded and executed by Node v24's WebAssembly engine, with no imports. Not merely a native build emulating Wasm.
- Policy functions normalize slugs and project URLs, resolve the version query and choose a file. The checker loaded all 5,680 entries from the actual HTTP JSON response, then inspected the synthetic MIT Fabric resource JAR. It recomputed SHA-512 inside WASM, refused tampered bytes, returned an original-shaped `Checked` and separate evidence, and stopped an all-rights-reserved project before version selection. Both ready and stopped report JSON objects matched the actual unchanged Rust core oracle exactly for these two fixtures.
- The generated JS/WASM pair was served by the next-stage actual native HTTP server. The Node test downloaded and instantiated it, fetched all 5,680 entries, and called the same constructor, `entries`, `start`, `pick` and `check` signatures as the upstream worker; the original-format report was correct.
- The standalone adapter's `check` method returns the complete provenance envelope, and the upstream compatibility shim projects only the existing `checked` JSON because the unchanged original worker requires it. No report claims to have generated or verified a port in Minecraft.
- Browser `port`/starter ZIP is explicitly unavailable in this experimental adapter. Do not silently replace the original browser checker in deployments that need browser starter generation. Use upstream Rust artifacts through `--web-dir` or the original CLI. A wider scanner parity corpus, network/browser-engine tests in real browsers, bounded memory/timeout testing, and native browser starter generation remain needed.

The WebAssembly result is not a Rust wasm-bindgen binary; it is compiled from the Blood source and a small, explicit JavaScript ABI shim. No generated WASM or vendor code is committed; reproduce builds from source.
