# Exact ordered terminal sibling dispatch

The new typed route extends complete, source-authorized Brigadier roots in
two narrow cases. Distinct terminal numeric nodes can coexist when their
closed inclusive Java int/long value domains are disjoint; in that case
node order cannot select a different successful argument parser. A
terminal word and integer/long can overlap only when the original
registration discovery order agrees with the native SDK report-map
normalized-name lexical order. The common prefix must be exactly the same
known literal/typed argument path, with no differing deeper branches or
terminal greedy/quoted overlap. Real literal precedence remains the
existing typed dispatch rule.

This does not rename any visible Brigadier argument, sort the original
source differently, silently drop a branch, or replace existing known
Horizon raw matching. Actual SDK host construction on both pinned source
trees uses a serde_json::Map and iterates its children into the
Dispatcher: Horizon
`horizon-client/src/game/modding/native_server/command_tree.rs`,
`command_tree_for` and `register_dispatcher`; Sunrise
`sunrise-gameplay-common/src/game/modding/native_server.rs`, same functions.
The exact source-order comparator covers only ASCII normalized names
already authorized by the typed path. Distinct numeric bounds use exact
i64 min/max values with Java i32 or i64 domains, never floating
comparisons. All complete typed arms still validate the actual argument
variant and name/path signature.

Original capture 356 has a word named `name` registered before the
bounded integer `n`; its raw source omits imports. After adding the
actual static ClientCommands and argument type imports it preserves the
known legacy Horizon projection. The exact same target report-map keys
would place `n` before `name`, so its typed overlap remains refused
and Sunrise remains TODO; no arbitrary relabeling is used. Aligned
source-name/order counterparts, and int/long disjoint ranges, gain the
complete typed path. Unproved actions, mismatched node ordering,
overlapping numeric ranges, deeper divergent alternatives, ambiguous
greedy/quoted siblings and uppercase Sunrise roots retain their existing
guarded behavior.

A small related getter identity bug is corrected: if a literal and an
argument have the same spelling at different trie levels (for example
`/wide <wide:long>`), a Brigadier getter can bind only the argument node.
It must not stop at the non-value literal's empty Java type.

## Reproducible validation

`command_terminal_order_proof.py` runs real Java Brigadier registration,
parsing and callbacks with recording Fabric/Text doubles; original
valid-projection Rust recording and native emitted Rust; both pinned SDK
source typechecks. It records the exact parser inputs as part of the
receipt. For an additional independent execution of the actual pinned
command parser libraries, build `command_terminal_parser.rs` separately
against each SDK. The small report builder mirrors the official hosts'
serde_json report-map iteration; it does **not** implement a string
reader or command dispatcher. Both parser executables receive the exact
generated typed usage strings from the native converter and query lines
from the JDK oracle, and compare actual parsed literal paths and argument
names/types/values. The parser checks the expected serde_json feature
combination by observing map key order directly.

Separate builds are required to honor each upstream workspace's own
`libmimalloc-sys` path patch rather than substituting crates.io's
unpatched allocator or the other project's patch. Use the exact pinned
SDK roots (Horizon b7fad5b4222906033b3a3621924169e9256b1eee; Sunrise
814d486a73389a36d02a4e5b1e04e43edd13a439). For each target `T` =
`horizon` or `sunrise`, create an independent external crate:

```
[package]
name = "hopper-terminal-parser-T"
version = "0.0.0"
edition = "2024"
[workspace]
[features]
default = ["T"]
T = []
[dependencies]
T-command = { path = "SDK_ROOT/crates/T-command" }
serde_json = "1.0.151"
[patch.crates-io]
libmimalloc-sys = { path = "SDK_ROOT/third_party/libmimalloc-sys" }
```

Replace `T` and `SDK_ROOT`, copy the Rust proof file to `src/main.rs`,
and build with Cargo. Supply the two actual executables as
`--parser-horizon` and `--parser-sunrise` to the proof. If compiler
dependency setup is unavailable, the receipt explicitly marks actual SDK
parser execution unverified; source checks and recording mocks are not a
substitute. No live game, complete plugin packaging or arbitrary
Brigadier equivalence is claimed.

## Verified integrated checkpoint (before full parser execution)

Final converter SHA
`539101ed13683c71bfb91aeafc87f2791996639c7993ba8e96a30131f48d54e2`.
The five newly typed roots cover 42/42 expanded conversion statements;
14 were previously absent, and the others move from the earlier Horizon
ordered legacy path to fully registered typed H/S usage. Actual official
Brigadier executed 77 query cases, plus four order-mismatch counterfactual
controls. The native emitted Rust matched 87 recording cases per target
(including deliberately injected invalid invocation types/extra args).
Fourteen original valid-projection cases ran and matched JVM feedback.
There were ten actual pinned SDK source fixture checks (five per target).
The isolated complete command VM suite passed 40/40 at default timeout.
The five unknown/order/range/greedy/deeper guards preserved their
previous converted counts, and raw original capture 356 stayed inert;
the actual-import corrected capture remained exactly the prior 7/7
Horizon legacy output and a Sunrise TODO.

The final JSON receipt keeps actual SDK parser execution separate from
these checks. Its full parser section is still pending until both
independent official command crate builds run the actual parsed-path
comparison. A recording output or SDK source check alone is not that
independent parser proof.

The first standalone full command-crate build required the official
workspace allocator patch (unpatched crates.io libmimalloc-sys did not
export the required `mi_thread_id`). After adding the exact target
patch, the external default debug-info build of Horizon's large
`horizon-world` dependency was terminated with SIGKILL during codegen.
This is a build resource blocker, not an observed parser mismatch.
The independent retry keeps the exact pinned source and allocator
patches, uses one Cargo job and a low-debug, nonincremental profile
(`[profile.dev] debug=0, incremental=false, codegen-units=256`).
Until the resulting actual parsers execute, the receipt must stay
explicitly unverified for independent parser behavior.

The static source-order boundary is independently auditable: Horizon
native `command_tree.rs:223,353,435`; Sunrise native
`native_server.rs:278,329,435` instantiate, merge and iterate report map
children. Horizon command library `lib.rs:1008,1120,1289`, Sunrise
`lib.rs:989,1096,1263` append insertion-order child IDs, reserve exact
literal matches ahead of argument candidates, and stably rank complete,
error-free executable parses. Both upstream Cargo.lock serde_json entries
have no indexmap dependency (Horizon 1.0.157; Sunrise 1.0.151), and neither
workspace declares the preserve_order feature. Thus the stock report-map
key order is lexical. This source evidence supports the narrow rule,
independently of the unfinished actual parser executable build. The
external parser proof resolves semver-compatible registry dependencies;
its own executable checks Map ordering again and records its binary hash
when available. It is not a rebuild of the entire pinned game workspace.

The bounded one-job, no-debug, nonincremental Horizon retry also reached
the actual `horizon-world` dependency and was killed by SIGKILL during
Rust codegen. Thus independent Horizon parser execution remains unverified
even after the build-resource mitigation. The source-order proof, exact JDK
oracle, emitted Rust recording, actual SDK source checks and guard tests
are unaffected. Independent Sunrise command-crate compilation may be
attempted separately; neither target's actual parser is claimed to have
run unless its executable proof completes.

The exact low-memory retry command was
`CARGO_BUILD_JOBS=1 cargo build --offline --quiet` from the independent
Horizon parser crate with its official `libmimalloc-sys` path patch and
`[profile.dev] debug=0, incremental=false, codegen-units=256`. The Cargo
error named `horizon-world (lib)`, whose rustc invocation had
`-C codegen-units=256 -C strip=debuginfo`, and exited
`(signal: 9, SIGKILL: kill)` (Cargo status 101). Sunrise's independent
official allocator-patched build is still pending; no parser behavior
result exists for either target at this checkpoint.

The separate Sunrise low-memory retry used the same
`CARGO_BUILD_JOBS=1 cargo build --offline --quiet` and the Sunrise
official allocator patch. It was interrupted (status 130) during its
dependency build to release host resources under severe memory pressure.
There was no Sunrise parser executable, and no semantic failure or
success to report. This closes the bounded build attempt, not the
unverified parser proof.
