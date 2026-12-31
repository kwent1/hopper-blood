# Local native Hopper HTTP server, Blood 0.0.29

A real HTTP/1.1 implementation using the pinned official Blood `pkg/http`. The listener binds only to 127.0.0.1. It serves the original public library, survey, roadmap and static web assets; it is **not** a replacement for the publicly deployed Rust server yet. The default mode has no outbound requests. Explicit `--live-modrinth` enables bounded native Modrinth checking over the standalone `hopper.network` transport; the local server is still experimental and must not be exposed behind a public reverse proxy.

## Build and run

Build in this package directory. The dependency graph is pinned in the Blood workspace lock; fetch it once and then build offline.

```sh
blood pkg fetch
blood --frozen check
blood test --engine vm -k "builds catalog"
blood test --engine vm -k "browser cache token and versioned paths"
blood test --engine native
blood lint
blood build hopper.server.main --release -o ./hopper-server-blood
./hopper-server-blood /path/to/pinned/hopper 8080
```

The path must point to a trusted upstream checkout containing its public `library`, `survey/all/survey.json`, `ROADMAP.md`, `server/static` and `assets` files. The server loads public mapping/survey/roadmap data on startup. The build catalog is generated from the CLI catalog; refresh by running `python3 generate_snapshot.py` from this package. Only fixed public asset names are read, not arbitrary URLs interpreted as paths. File reads are bounded and terminal symlinks rejected. Parent directories and the explicitly selected checkout must be trusted.

The executable accepts optional switches:

- `--cache ABSOLUTE_DIR`: enable an operator-owned report cache instead of memory only. Use a dedicated writable directory with existing parent directory and no symlinks. It does not consume the Rust server's cache generations. It prunes only its own marked, hexadecimal generations and stale files. There is no guarantee against hostile concurrent local filesystem replacement.
- `--fixtures FILE`: explicitly enable the offline checker fixture mode. A JSON array has rows `{"lookup":"example","game":null,"project":{"slug":"example","title":"Example","icon_url":null,"license":"MIT","source_url":null},"version":{"id":"v1","number":"1","file_name":"example.jar","file_url":"https://cdn.modrinth.com/data/x/v1/example.jar","size":1,"sha512":null,"games":["26.3"]},"stopped":false,"report":{"fixture":true}}`. `version` may be absent/null for a stopped report. The cache stamp includes fixture contents. The supplied report is not a result computed by the checker; every returned fixture report bears `X-Hopper-Fixture: true`.
- `--live-modrinth`: opt in to native server-side Modrinth checking (mutually exclusive with `--fixtures`). Requires trusted system `/usr/bin/curl` 8.4+ and `/usr/bin/sha512sum`, and outbound HTTPS to the allowlisted Modrinth API and CDN. No shell, credentials, arbitrary proxy, automatic redirects, user-selected host or trust-store override. The existing original Rust backend is still available.
- `--blood-web-starter-dir ABSOLUTE_DIR`: choose the newer experimental native Blood WASM build with the strict public MIT Fabric source-starter subset, including resource-only and narrow known pinned-hook TODO scaffolds, safe Flow::Continue defaults, key-label default TODOs, and documented API gaps. It generates original-format Rust source ZIPs, not compiled or verified mods. Other starter cases are explicitly refused. See the sibling browser README. Mutually exclusive with the other two browser options.
- `--blood-web-dir ABSOLUTE_DIR`: explicitly serve the experimental native Blood WASM browser checker, built using the sibling `browser/build_browser.sh`. The original worker can call the native check shim; browser starter generation remains explicitly unavailable. Mutually exclusive with `--web-dir`.
- `--web-dir ABSOLUTE_DIR`: explicitly serve the original upstream **Rust-generated** browser checker artifacts `hopper_web.js` and `hopper_web_bg.wasm`. Supply a trusted existing build, using the pinned source and matching library schema. Without both valid files, startup with either browser option fails. The wasm header is validated, not the functional ABI or supply-chain authenticity. Without this option, all three browser file routes return 404 (as upstream does when built without the browser checker).

## Native behavior

| Route or policy | Implemented |
|---|---|
| `/health` | Explicit Blood preview health. |
| `/api/builds` | JSON build catalog from pinned TOMLs. |
| `/api/library`, `/api/library/entries`, `/api/library/full` | Original aggregate counts, both target sides, and full mapper schema from the native Blood checker library. |
| `/api/survey`, `/api/survey/find?q=...` | Native survey-page data, Unicode-aware result search and limit via `hopper.server_data`. |
| `/`, docs, auto porter, library, survey, roadmap | Original public pages with shared navigation/footer, SEO/social tags, versioned CSS and image, native roadmap rendering, and an intentional preview notice. |
| `/sitemap.xml`, static logo/CSS/social image/security.txt | Original assets and media/cache headers. |
| `/ports`, nested `/ports/...` | Permanent 308 redirect to auto porter. |
| Unknown API/page paths | JSON error/HTML 404 respectively, 405 for unsupported methods, no framing. |
| `/web/check-worker.js`, JS and wasm | Explicit trusted Rust or distinct experimental native Blood WASM artifact mode; versioned worker links and MIME/cache headers. |
| `/api/check` | Validates query, slug and game. Default 501. Explicit fixtures return labelled synthetic reports; explicit live mode returns the original-shaped native checked JSON with cache/provenance headers. |
| `/api/check-native` | With live mode, the same cached report projected as `{checked,evidence}` so callers can retain SHA-512 verification and limitations. Default 501. |

Report cache keys use SHA-256 of the same serialized metadata tuple as the upstream Rust implementation. The generation stamp hashes sorted mapping TOMLs and the running executable with FNV-1a; fixtures contribute their own contents. Lookup results expire after 600 seconds; at most 500 reports are kept in memory, with >1 MiB reports disk-only when disk is enabled. Atomic report writes, validated key components, owned generation markers, stale report aging and disk-read timestamp updates are implemented. The local fixture mode charges first lookup and uncached report work separately, allows cached results after the 30-work limit, and does not trust forwarded client IP headers on localhost. A mutex serializes fixture or live remote work (including lookup + check), deduplicating same-key requests and capping remote work at one concurrent request; public static/library routes do not use the mutex. This is deliberately stricter than the original server’s per-key locks and multi-worker semaphore. No production multi-worker throughput or cancellation parity is claimed. Live results are cached as a verified compatibility envelope; only reports with true SHA-512 verification and false port-verification evidence are admitted. Stopped reports are returned without a JAR request and are not persisted as ready reports.

## Verification

Run actual localhost HTTP and an optional unchanged Rust server as a differential oracle:

```sh
python3 smoke_http.py ./hopper-server-blood /path/to/pinned/hopper
python3 smoke_phase3.py ./hopper-server-blood /path/to/pinned/hopper --rust-server /path/to/rust/hopper-server
python3 smoke_phase3.py ./hopper-server-blood /path/to/pinned/hopper --rust-server /path/to/rust/hopper-server --benchmark
```

Verified Linux x86_64 / LLVM 19.1.7: 11/11 native tests (including injected live transport), two explicitly selected pure VM tests, check, zero lint findings and release native build. The real TCP differential passed 11 JSON responses, 5 static byte responses, 7 rendered HTML pages (ignoring only the deliberate preview notice and browser token dependent on actual JSON bytes), and exact roadmap section bytes. It also exercised missing/duplicate queries, unsupported methods, traversal refusal, HEAD, optional **synthetic byte serving only** of JS/WASM, fixture hits/misses, 30-work rate limit, spoofed header refusal, disk persistence and invalidation when fixtures change.

An optional warm loopback benchmark alternates 21 requests per implementation and path, consumes the full response body, and reports median and 95th percentile. One observed comparison (Blood release / Rust **debug**, not matched optimization and not a language-level speed claim):

| Endpoint | Blood p50 | Rust p50 |
|---|---:|---:|
| /api/builds | 0.386 ms | 0.708 ms |
| /api/library | 0.348 ms | 7.534 ms |
| /api/library/full | 2.586 ms | 3.471 ms |
| /api/library/entries | 2.580 ms | 3.002 ms |
| /api/survey | 0.340 ms | 0.610 ms |
| /api/survey/find?q=Sodium | 0.949 ms | 2.861 ms |
| /docs | 0.406 ms | 0.836 ms |

Different build profiles, data precomputation and scheduler load confound these numbers; no same-workload optimized Rust speedup is established.

## Browser boundary and remaining work

The pinned upstream `web/src/lib.rs` exposes `slug`, `project_url`, a stateful `Checker` with constructor, `entries`, `start`, `pick`, `check`, and `port`, plus `Starter` getters for file name and byte array. It uses wasm-bindgen's JavaScript string/array/exception/handle ABI; `scripts/build_web.sh` builds Rust for `wasm32-unknown-unknown` and runs wasm-bindgen-cli 0.2.100. `server/build.rs` embeds those two output files; if absent, upstream serves 404. The Rust artifact adapter does not generate them. The original artifacts were not present in the local pinned checkout; synthetic header and JavaScript byte fixtures verified their route admission. Separately, `../browser` now builds actual native Blood WASM with zero imports and a bounded JS↔Blood memory ABI, actual library loading, SHA-512 verification, JAR analysis and original-shaped checks. Its explicit compatibility shim was served by this server and exercised in Node’s WebAssembly engine against the full library. It has no browser starter packaging; keep the existing Rust browser build for the starter workflow. See the browser README for direct Rust differential and worker call-shape verification.

## Live verification

```sh
python3 build_live_proof.py /absolute/disposable-hopper-live-proof
python3 smoke_live.py /absolute/hopper-server-blood /absolute/disposable-hopper-live-proof /path/to/pinned/hopper /absolute/experimental-browser-output /path/to/hopper-network-oracle
```

The production binary was exercised over real loopback TCP in both default and explicit live modes; invalid queries fail closed without making outside requests. The proof builder modifies a disposable private copy to inject deterministic remote transport into the exact HTTP executable entry; this deliberately synthetic proof binary must never be deployed. Its real HTTP tests verified actual ready and stopped handling, digest mismatch rejection, missing mod errors, 30-work limiter and spoofed forwarding refusal, cached original-shaped response and evidence envelope, persistent hits after restart. Both ready and stopped `Checked` JSON matched the unchanged Rust core oracle exactly. The standalone network package separately verifies the system HTTPS client with an explicit loopback test TLS server. This HTTP-level suite does not claim to have contacted Modrinth live.

Remaining production work: wider report and scanner corpus parity, bounded multi-worker scheduling rather than serialized remote work, cancellation/graceful shutdown, memory pressure, trusted proxy policy and production TLS listener configuration. The explicit original Rust backend remains available through the CLI. The preview intentionally omits redirects based on arbitrary untrusted Host input. The optional live mode invokes only the bounded allowlisted network transport. No additional FFI capability or arbitrary dynamic code execution is enabled.
