# Local native Hopper HTTP preview, Blood 0.0.29

Not a replacement for Hopper's production server. Real HTTP/1.1 through the pinned official `pkg/http`. The listener binds only to 127.0.0.1; there is no external interface, TLS, Modrinth networking or other outbound network requests. Do not expose this preview behind a public reverse proxy.

## Run

Build in this package directory. The first fetch requires access to the official GitHub repository, then offline operation is possible.

```sh
blood pkg fetch
blood --frozen check
blood test --engine vm -k "statistics and builds snapshot"
blood test --engine native
blood lint
blood build hopper.server.main --release -o ./hopper-server-blood
./hopper-server-blood /path/to/pinned/hopper 8080
```

The path must be a trusted upstream checkout, never a private directory. Only fixed public paths under `server/static` and `assets` are served. No URL path becomes a file path. Reads are bounded; `read_regular_bounded_nofollow` refuses a symlink at the terminal file. The operator must not substitute parent directories with symlinks or arbitrary data.

Verified on Linux x86_64 (Clang/LLD 19.1.7) over real TCP:

```sh
python3 smoke_http.py ./hopper-server-blood /path/to/pinned/hopper
# Also test the real Blood CLI launcher through its explicit native-server route:
python3 smoke_http.py ./hopper-server-blood /path/to/pinned/hopper /path/to/hopper-blood
```

The HTTP contract requires host effects and therefore runs in the native test engine. The VM test covers the pure statistics/build snapshot. The smoke script uses an available loopback port and terminates the process group in a finally block. It verifies health, builds, library (5,680 entries and 17,404 surveyed mods in the snapshot), docs, CSS and logo, 501 for unported API, 405 for POST, traversal refusal, HEAD without a body, and X-Frame-Options. The server makes no external network requests.

## Implemented and deliberately omitted

- GET /health: `{"status":"ok","mode":"blood-preview"}`.
- GET /api/builds: native JSON response body computed from pinned build TOML files.
- GET /api/library: a **public snapshot** of aggregate statistics, not a live scan of the operator's chosen library. The `X-Hopper-Snapshot` header names the original commit 188929e16228e38e2281a41d85bcfc52fd59d6f8. Refresh the CLI catalog first, then run `python3 generate_snapshot.py /path/to/pinned/hopper`. It counts statuses in the original mapping TOMLs and sums verdicts in survey/all/survey.json as upstream does.
- Existing upstream pages (`/`, docs, auto-porter, library, survey, roadmap) and CSS, logo, og image, security.txt and check-worker.js are served from fixed paths. Navigation and footer placeholders are populated, and a banner explains incomplete functionality. Full roadmap rendering, SEO, cache versioning and browser WASM are not claimed.
- `/ports` redirects with 308. Nested redirect routes are not ported. Explicit 501 JSON for /api/check, other library and survey APIs, and WASM instead of fabricated reports. No production cache, rate limit, Modrinth resolution, TLS or full graceful shutdown; the real original server remains available through the CLI's explicit Rust backend.

The workspace lock pins the required official HTTP dependency graph (http, html, schedule, tls, tls.io). No additional FFI permission or execution of dynamically supplied code is enabled.
