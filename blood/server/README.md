# Local native Hopper HTTP server, Blood 0.0.29

A real HTTP/1.1 implementation using the pinned official Blood `pkg/http`. The listener binds only to 127.0.0.1. It serves the original public library, survey, roadmap and static web assets; it is **not** a replacement for the publicly deployed Rust server yet. There is no live Modrinth request path in this package. Do not expose this preview behind a public reverse proxy.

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
- `--web-dir ABSOLUTE_DIR`: explicitly serve the original upstream **Rust-generated** browser checker artifacts `hopper_web.js` and `hopper_web_bg.wasm`. Supply a trusted existing build, using the pinned source and matching library schema. Without both valid files, startup with this option fails. The wasm header is validated, not the functional ABI or supply-chain authenticity. Without this option, all three browser file routes return 404 (as upstream does when built without the browser checker).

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
| `/web/check-worker.js`, JS and wasm | Explicit trusted Rust browser artifact mode; versioned worker links and MIME/cache headers. |
| `/api/check` | Validates query, slug and game. Returns an explicit 501 for live requests unless offline fixtures have been deliberately supplied. Fixture mode implements rate/caching behavior and labels every report. |

Report cache keys use SHA-256 of the same serialized metadata tuple as the upstream Rust implementation. The generation stamp hashes sorted mapping TOMLs and the running executable with FNV-1a; fixtures contribute their own contents. Lookup results expire after 600 seconds; at most 500 reports are kept in memory, with >1 MiB reports disk-only when disk is enabled. Atomic report writes, validated key components, owned generation markers, stale report aging and disk-read timestamp updates are implemented. The local fixture mode charges first lookup and uncached report work separately, allows cached results after the 30-work limit, and does not trust forwarded client IP headers on localhost. A mutex serializes fixture work; no production remote concurrency or cancellation policy is claimed.

## Verification

Run actual localhost HTTP and an optional unchanged Rust server as a differential oracle:

```sh
python3 smoke_http.py ./hopper-server-blood /path/to/pinned/hopper
python3 smoke_phase3.py ./hopper-server-blood /path/to/pinned/hopper --rust-server /path/to/rust/hopper-server
python3 smoke_phase3.py ./hopper-server-blood /path/to/pinned/hopper --rust-server /path/to/rust/hopper-server --benchmark
```

Verified Linux x86_64 / LLVM 19.1.7: 10/10 native tests, two explicitly selected pure VM tests, check, zero lint findings and release native build. The real TCP differential passed 11 JSON responses, 5 static byte responses, 7 rendered HTML pages (ignoring only the deliberate preview notice and browser token dependent on actual JSON bytes), and exact roadmap section bytes. It also exercised missing/duplicate queries, unsupported methods, traversal refusal, HEAD, optional **synthetic byte serving only** of JS/WASM, fixture hits/misses, 30-work rate limit, spoofed header refusal, disk persistence and invalidation when fixtures change.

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

The pinned upstream `web/src/lib.rs` exposes `slug`, `project_url`, a stateful `Checker` with constructor, `entries`, `start`, `pick`, `check`, and `port`, plus `Starter` getters for file name and byte array. It uses wasm-bindgen's JavaScript string/array/exception/handle ABI; `scripts/build_web.sh` builds Rust for `wasm32-unknown-unknown` and runs wasm-bindgen-cli 0.2.100. `server/build.rs` embeds those two output files; if absent, upstream serves 404. The Blood server's explicit artifact adapter does not generate them and does not change what the original JavaScript calls. The original artifacts were not present in the local pinned checkout; only a synthetic header and JavaScript byte fixture was verified via HTTP. Blood can target wasm, but this does **not** directly implement the wasm-bindgen contract. A native browser port needs a verified JS↔Blood wasm memory/ownership/exception ABI, library loading, exact reports, jar validation and starter packaging, plus execution in a browser. Keep the existing Rust browser build until that is available.

The live server also requires actual Modrinth transport, report wire-schema parity, verified license/hash and report errors, bounded concurrent work with per-key deduplication, trusted proxy policy, TLS configuration and graceful shutdown. Those are not claimed here. The explicit original Rust backend remains available through the CLI. The preview intentionally omits redirects based on arbitrary untrusted Host input. No outbound network requests, extra FFI capability, or arbitrary dynamic code execution is enabled.
