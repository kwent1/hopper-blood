# Real Horizon mod benchmark: Anti-Bot's host-free checks

This experiment ports the actual input-only checks module of **Anti-Bot 0.1.1**, an upstream Horizon mod, to Blood 0.0.29. The same unmodified upstream Rust module is compiled directly into the Rust oracle. This is **not** a port of the complete mod, a generated Rust launcher mod, or an in-game benchmark. No server, network traffic, Java resource, or game process is used.

## Provenance and scope

- [Official source at commit f16d7ff966740aca0e9c285dc7c7efb6879be48d](https://github.com/horizon-rust/horizon-mods/tree/f16d7ff966740aca0e9c285dc7c7efb6879be48d/native/anti-bot)
- [Original checks.rs](https://github.com/horizon-rust/horizon-mods/blob/f16d7ff966740aca0e9c285dc7c7efb6879be48d/native/anti-bot/src/checks.rs)
- [MIT license](https://github.com/horizon-rust/horizon-mods/blob/f16d7ff966740aca0e9c285dc7c7efb6879be48d/native/anti-bot/LICENSE), copyright 2026 the Horizon contributors. The original notices are preserved in `upstream/LICENSE` and `LICENSE`. The upstream source snapshot is unmodified.
- Original native manifest pins Horizon game 26.3, build `f3464f7cd116a414e6f7905c5c05b7dd86594de9`, and mixins `e59da9094f0c2fdda6c627fe9eff22dec6a906f0`. No compatibility with later game builds is asserted. At the inspected commit this is a real official source project; it was not established as currently listed in the modern registry.
- The complete source module contains 334 physical Rust lines, including comments and tests, out of the mod's 2,448 physical Rust lines across 5 files. The Blood checks implementation is 297 physical lines. Line counts are not a measure of completed full-mod migration.
- SHA-256 of the untouched upstream checks.rs: `a9af49ab6db904b04791abe081878d6ed234e8dbf18aaccff73fd9c3eb743656`. The original manifest, Cargo.toml, Cargo.lock, and license are retained in `upstream/`. The separate oracle Cargo manifest pins the corresponding regex 1.13.1 and ipnet 2.12.2 dependencies.

### What was ported

The host-free module includes its token bucket, bounded join-spike window, IP throttling keys, CIDR membership and local-address classification, Unicode-scalar name length checks and ASCII-only folding, skeleton generation and Levenshtein distance, similar-name counting, time-based rate window, message-command recognition, bounded duplicate-message history, and case-insensitive text hash. The original IP and CIDR value types are represented by Blood's corresponding typed data with explicit masks. The hash reproduces the pinned little-endian Rust DefaultHasher's SipHash-1-3 behavior.

The rest of the real native game mod is deliberately out of scope: hooks, login integration, live server state, external configuration, persistent verification, network handling, permissions, and game/launcher build. No moderation rules are proposed for deployment.

## Files

- `blood/checks.blood`: ported input-only algorithms.
- `blood/checks_tests.blood`: nine adapted upstream tests, additional boundary cases, and the Rust-derived differential digest assertion.
- `blood/bench.blood`: deterministic multi-operation workload and native CLI driver.
- `rust/src/main.rs`: same workload over the untouched module included from `upstream/checks.rs`; its test executable runs the original nine tests.
- `benchmark.py`: cross-language digest comparison and native runtime benchmark.
- `workflow_benchmark.py`: cold/warm test workflow measurement using isolated caches.
- `runtime-results.json`, `workflow-results.json`: captured timings and correctness evidence (machine-local paths redacted). `workflow-offline-missing-receipt.json` records the first Blood offline attempt before its fresh-cache package receipt was prepared; those failures are not presented as performance measurements.

## Results

Verification on Linux x86-64, Rust 1.101.0, Blood 0.0.29, Clang and LLD 19:

| Check | Result |
|---|---:|
| Untouched upstream Rust tests | 9/9 pass |
| Blood VM tests | 14/14 pass |
| Blood native tests | 14/14 pass |
| Blood check / lint | pass / 0 findings |
| Deterministic differential corpus | 16/16 prefix lengths, all five category digests exact |
| Timed repetitions | All five digests exact every run |

The workload exercises all check categories over fixed synthetic inputs (16 names, 8 messages, 8 commands, 14 IPv4/IPv6 addresses, 7 CIDR networks), and persistent per-workload bucket/window/history state. Its prefix lengths range from 0 to 100,000. These are not 100,000 independent unique input vectors; repeated inputs exercise changing state. Each iteration records five separate 64-bit FNV-style result digests to detect mismatches without adding output costs inside the measured loop. The Rust module itself supplies the reference results. The corpus exposed a non-ASCII outer-whitespace trimming difference during development; the Blood port was corrected to use Rust's Unicode White_Space set and a dedicated regression test was added. Digests then matched at every tested prefix length.

### Native runtime, same common workload

Both binaries were optimized (Rust `cargo build --release`, Blood `blood build`). Each round performs 100,000 iterations and reconstructs the same state and compiled regex before processing. Seven fresh-process measurements alternate the implementation order. Warm measurements use seven independent rounds after the first round in a single process. Fresh-process timings include process wall time; warm timings use each native executable's monotonic timer around the common workload. Dependency builds and filesystem cache flushing are not part of the runtime benchmark: "fresh process" is not a cold machine boot.

| Measurement (milliseconds) | Rust | Blood |
|---|---:|---:|
| Fresh process, median | 132.51 | 145.37 |
| Fresh process, min–max | 119.30–164.73 | 134.88–148.27 |
| Warm workload, median | 120.47 | 141.08 |
| Warm workload, min–max | 114.89–125.38 | 137.54–155.98 |

On this host and workload, Blood's warm median was approximately **17.1% slower** than Rust's. This is a small host-free comparison, not evidence of game FPS, native launcher speed, or a language-wide performance ranking. Different data structures, regex engines and compiler choices can affect the result; do not generalize to the complete mod.

### Author-side test workflow, separate isolated caches

The following test commands were measured once per phase. Both used two build workers; Cargo ran offline with a fresh target directory and existing pinned dependency registry downloads. The Blood compiler used a separate fresh `BLOOD_CACHE_DIR`, with the official pinned regex package receipt prepared beforehand. The fresh receipt took 10.569 seconds and is excluded from compilation/test timing. The tests are not identical workloads: Rust executes the original nine, while Blood executes fourteen including the deterministic differential digest.

| Phase | Wall seconds | Tests |
|---|---:|---:|
| Rust cold target, offline dependencies available | 4.064 | 9/9 |
| Rust warm target | 0.040 | 9/9 |
| Blood cold analysis/verdict cache, VM | 4.195 | 14/14 |
| Blood warm VM, default verdict setting | 2.542 | 14/14 |
| Blood warm VM, forced execution | 2.429 | 14/14 |
| Blood native first, warm analysis cache | 1.384 | 14/14 |
| Blood warm native, forced execution | 0.141 | 14/14 |

No Blood tests were skipped or refused in the successful run. These workflow observations include process and compiler costs; they are not a controlled equal-test-count speedup claim. The initial fresh offline Blood cache correctly refused to proceed before its package receipt existed. A separate package-fetch preparation corrected that rather than treating a refusal as a fast test result.

## Reproduce

From this benchmark directory using the pinned compiler, with Clang/LLD available for native Blood, and Rust 1.101.0:

```sh
# Verify source integrity
sha256sum upstream/checks.rs upstream/LICENSE

# Rust tests and release oracle (initial fetch may need network)
cargo fetch --manifest-path rust/Cargo.toml --locked
cargo test --manifest-path rust/Cargo.toml --locked --offline
cargo build --manifest-path rust/Cargo.toml --locked --release --offline

# Blood tests and native binary
cd blood
blood pkg fetch
blood check
blood lint
BLOOD_NO_VERDICT_CACHE=1 blood test --engine vm
BLOOD_NO_VERDICT_CACHE=1 blood test --engine native
blood build antibot.main -o ../antibot-blood
cd ..

# Comparison plus timing
python3 benchmark.py \
  --rust rust/target/release/anti-bot-oracle \
  --blood ./antibot-blood --iterations 100000 --repetitions 7 \
  --out runtime-results.json

# Choose nonexistent, isolated cache directories outside this checkout.
python3 workflow_benchmark.py \
  --rust-target /tmp/antibot-new-rust-target \
  --blood-cache /tmp/antibot-new-blood-cache \
  --out workflow-results.json
```

Use the actual Cargo target directory if `CARGO_TARGET_DIR` is set. The workflow runner performs the Blood package receipt preparation as a separate phase. It records the output and refuses to reuse supplied existing cache directories. It does not flush global dependency caches, OS page cache, or change the host.

## Boundaries and known differences

1. **Host-free slice only.** No `.hmod` was generated or admitted, no original SDK or launcher compilation was performed, and no gameplay or live server behavior was tested. A future author-side workflow could emit or maintain a Rust host adapter after test parity, but this experiment provides no automatic Blood-to-Rust translation.
2. Rust uses `Duration`; Blood uses elapsed `u64` nanoseconds. This covers the tested domain and practical elapsed times but not Rust Duration's entire representable range. Rates tested are finite, non-negative inputs.
3. Rust's deque and Blood's bounded vector/deque representations differ. The state ordering and observed outputs match the corpus, but allocation and front-removal complexity need not be identical.
4. The two regex engines are different packages. The port uses the real pinned official Blood regex matcher; the common tests exercise the upstream example pattern, alternatives and numeric matching. This is not exhaustive parity of arbitrary patterns, all Unicode tables, all IP parser diagnostics, or malformed configuration inputs.
5. The text hash matches the observed Rust DefaultHasher on the pinned little-endian target. Rust does not promise this implementation for other compiler versions, architectures, or future releases. Preserve that boundary rather than using these hashes as stable public identifiers.
6. The source and testing preserve MIT attribution. This is a benchmark of deterministic input processing on synthetic data; it does not exercise login attempts against a live server or use real user data.
