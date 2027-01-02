# Certified key single-click per client tick

The separate complete-only certificate
`strict_fabric_guarded_key_single_click_literal_chat_v1` admits a real modern
Fabric keyboard key declaration, exactly one direct registration, one
`END_CLIENT_TICK` callback with its exact null-player early return, and an
`if (KEY.consumeClick()) { ... }` containing 1..16 plain ASCII literal
messages. The key is a private static final KeyMapping initialized with
the exact canonical InputConstants.Type.KEYBOARD, modern SDL letter A–Z,
Category.MISC and a mod-owned label `key.<modid>.<action>`. The legacy
guarded-key certificate is explicitly **while** (drain pending clicks);
the new source profile is **if** (consume at most one per tick). Other
source structures, fields, captures, aliases, actions, dependencies and
callbacks are not certified.

The independently authenticated official pinned Horizon client-input
vocabulary and Sunrise ModKeyMappingRef generated API both document taking
one pending click and returning a boolean. See the
[SDK contract receipt](proof/autoport-key-once-event-contract.json).
Horizon emits `if host.consume_click(ID, "action")`; Sunrise emits the
exact mapping-handle `if host.mod_key_mapping(ID, "action").and_then(|k|
k.consume_click(host)).unwrap_or(false)` counterpart. Target-native
Controls grouping and actual screen/network/game input timing are not
claimed identical.

Whole-source lexical and independent AST verification binds the source
owner, field, SDL default, category, label, one register call, one END
lambda, player guard and **if** with no else or nested effect outside the
exact literal chat grammar. Independent JVM layout and symbolic verifier
require the original static key initialization, exact registration + END
bootstrap, guard, exact `KeyMapping.consumeClick()Z`, conditional forward
branch to final return, exact chat literals, stack maps and no loop back
edge. The source certificate, bytecode and both actual converter paths must
agree. Twelve exact mapping rows are required. The native semantic graph
resolves exact key binding and condition, and its supported target projection
must match the old original Rust converter's hook, with the pinned Sunrise
mapping-handle adaptation. The stock source grammar separately checks
one-key registration/owner/default/category, if-only body, guard and count;
the stock uses table must contain actual registration/consumption APIs and
only the client_tick_post hook.

Actual fixture compilation uses independently receipt-verified official JDK25
Minecraft and Fabric API classpaths for both pinned game versions. Recording
doubles compile only afterwards and run the exact original class bytes.
The queue test introduces pending clicks on absent-player ticks, consumes
at most one when a player is present, and checks backlog over later ticks;
the actual emitted Rust body and registration are compiled with exact Rust
1.99.1 against separate recording doubles. This is controlled semantic proof,
not gameplay or arbitrary input-surface compatibility.

Reproduction uses Blood 0.0.29 release `generator.main`, `hopper.cli.main`,
actual analysis exporter `hopper.apps.network.main`, original Hopper Rust core
oracle driver `converter/own_oracle.rs`, official JDK25 and classpath matching
`qa/autoport-wave2/` receipts. Run
`proof/autoport_key_once_certified.py --generator PATH --cli PATH --exporter PATH
--oracle PATH --old-generator PATH --library PATH --jdk PATH --api-root PATH
--rustc ABSOLUTE_RUST_1_99_1 --work FRESH_DIR --report REPORT`.
Actual stock verification uses the same fixtures with
`--stock-tool ABSOLUTE_OFFICIAL_TOOL --target horizon|sunrise --case once-o`
(or once-a, once-z), and the SDK/toolchain setup from
[the stride proof](AUTOPORT-STRIDE.md). The raw candidate extension alone
is not official package fit.

## Actual source/JVM/queue proof

- 8/8 actual common release generator and integrated CLI source candidates
  byte-identical: new if-only A, O and Z key cases for both exact target
  pins, and two legacy while cases reproduced byte-for-byte against the
  previous producer. All six new cases refuse on the previous producer.
- 388 whole recording trace lines match the exact original JDK25 Java
  execution and emitted Rust1.99.1 registration/body. The single-click
  queue after the eight ticks is `[3,2,1,0,0,2,1,1]`, versus legacy drain
  `[3,0,0,0,0,2,0,0]`; the absent-player guard preserves pending clicks.
  Original Hopper Rust hook bodies match exactly after the pinned Sunrise
  mapping-handle adaptation. Three default keys (SDL A/O/Z, including
  16-message/256-byte limits) independently cross-verified.
- 20/20 coherent rehashed source/JVM negative fixtures refuse without output;
  source if→while mismatch, wrong SDL key or label, duplicate registration,
  wrong guard or extra effect, mutated JVM message/default/null guard/stack
  map. 16/16 changed stock candidates refuse before invoking the compiler
  marker, including old label/while substitution, wrong mapping identity,
  default/category/count or source owner.
- All 46 prior strict START/END, stride/ordered, multi-END and mixed-phase
  source candidates replayed byte-for-byte through the actual final common
  producer and front end. Two additional actual legacy key-drain cases
  match the previous producer exactly. Isolated full package compiler
  check and new native AST, semantic, lexical and stock grammar tests 4/4.

[Complete source/JVM/queue and historical proof](proof/autoport-key-once-results.json).

## Actual Sunrise stock proof

The authenticated stock tool and exact Rust 1.99.1 for Sunrise SDK
`814d486a73389a36d02a4e5b1e04e43edd13a439` passed actual unified source
check, stock source package build and separate exact pinned fit (exit 0)
for the representative O-key multi-message fixture. The resulting
source-only `.smod` is 7,936 bytes, SHA-256
`27009d060c9e13276c9d97f41077e015a11080d75aa746f6f6c2d0ebd2adacd6`.
All nine original source/notice entries are byte-identical; only official
schema-3 uses.json (45 API items, actual key registration/consume,
post-only hook) is added. No overwrite or private staging leak; no linked
binary. Both actual stock tools refuse the raw candidate lacking generated
uses metadata (exit 2).

[Actual Sunrise stock receipt](proof/autoport-key-once-stock-sunrise-results.json)
and [real source-only artifact](../artifacts/autoport-key-once/once-o.smod).
## Actual Horizon stock proof

The authentic unmodified stock tool (SDK
`b7fad5b4222906033b3a3621924169e9256b1eee`) and exact Rust 1.99.1 also passed
actual host/wasm source checks, stock build and separate exact pinned fit
(exit 0) for the representative O-key multi-message fixture. The
source-only `.hmod` is 10,738 bytes, SHA-256
`e67c240bc642a31cfb28eb898ad25d5ce835000e2287cfae0b970072851c7b03`.
All nine candidate files remain byte-identical; only actual stock Cargo.lock
and schema-1 uses.json (45 API items, exact key register/consume and
post-only hook) were added. No overwrite, private staging leak or embedded
binary. Other A/Z cases remain complete source/JVM/queue proven but were
not independently stock built in this run.

[Actual Horizon stock receipt](proof/autoport-key-once-stock-horizon-results.json)
and [real source-only Horizon artifact](../artifacts/autoport-key-once/once-o.hmod).
Player launcher still compiles ordinary Rust; no gameplay or registry-release claim.
