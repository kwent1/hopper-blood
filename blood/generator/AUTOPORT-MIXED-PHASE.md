# Certified mixed START and END client tick callbacks

The separate complete-only certificate
`strict_fabric_mixed_start_end_guarded_literal_chat_v1` admits exactly one
direct stateless Fabric `START_CLIENT_TICK` and one direct `END_CLIENT_TICK`
registration, in either source order, in one final client initializer. Each
has its own early null-player return and 1..16 plain ASCII literal chat
messages (empty literals included). Both callbacks require two distinct
certified JVM synthetic methods and bootstraps. Identical bodies folded by
JDK25 into a shared method/bootstrap are deliberately refused, rather than
assuming aliases. Extra callbacks, fields/state, captures, keys, resources,
dependencies, custom phases, exceptions and arbitrary side effects are not
admitted here. The old START-only, END-only, multi-END, key, and stateful
certificates remain separate.

## Exact phase contract and complete code coverage

The [combined event contract](proof/autoport-mixed-phase-event-contract.json)
links the publisher-verified Fabric lifecycle source archives and
authenticated pinned SDK surfaces from the independent
[START](proof/autoport-start-event-contract.json) and
[END](proof/autoport-multi-event-contract.json) proofs. Both prior receipts
identify the same verified archives, surface and runtime-source digests
for each target. The original ordinary START/END event phases occur at
Minecraft tick HEAD/RETURN. Both exact pinned target runtime sources
identify pre-hook, tick body (if active), and post-hook, respectively. This is
source/ABI evidence, not actual live game behavior or arbitrary intermod
ordering.

The independent lexical recognizer and complete pinned Java AST grammar
prove both source registration phases, exact callback owner/node identities
in original source order, all guard/chat text and whole source fingerprints.
The original JAR's independent class layout and symbolic JVM verifier checks
the initializer's exact ordered START/END `getstatic`, exact per-phase
invokedynamic SAM name and factory descriptor, distinct bootstrap index
and exact static synthetic lambda method handle, executable constructor and
lambda instruction sequences, null guard, literal operations, descriptors,
stack maps, and class/attribute inventory. Eight exact required static
mapping rows on each target must match both event and callback identities;
other unknown/bundled/mixin/resource/dependency behavior is refused.

Both the native semantic graph and the established local converter must
independently agree on the two distinct exact hook bodies with no missing,
kept or unaccounted code. The semantic graph's callback bindings must match
the precise certified AST registration nodes and their source order. Both
target dispatch projections must match the original guard/chat body per phase.
The actual emitted ordinary Rust has distinct `ClientTickPreEvent` and
`ClientTickPostEvent` methods on the same Hooks impl, with an independent
local-player check at each phase. Even if source registers END first, the
pre method executes first at the certified START phase; pre early return
cannot bypass post dispatch and vice versa. No shared state is introduced.
The independent stock-source checker matches the exact two-method grammar,
canonical headers/body/return/count/owner, and requires both post and pre
actual stock-generated hook uses with no other hook.

## Proof

Actual OpenJDK 25.0.2 official-classpath fixture compilation (class major 69)
uses the independently receipt-verified Minecraft/Fabric API classpath for
each exact pinned game. Java runtime recording doubles are compiled only
after production fixture compilation and execute the exact original bytes.
Their simulated tick independently changes player presence between pre/body
and post; actual emitted Rust methods compile and execute under Rust 1.99.1
with equivalent recording doubles. The recording traces are not gameplay.

Reproduce from Blood 0.0.29 release `generator.main` and `hopper.cli.main`,
the actual analysis exporter `hopper.apps.network.main`, original Hopper Rust
oracle driver `converter/own_oracle.rs`, and official JDK25 classpath from
`qa/autoport-wave2/` receipts:
`proof/autoport_mixed_certified.py --generator PATH --cli PATH --exporter PATH
--oracle PATH --old-generator PATH --library PATH --jdk PATH --api-root PATH
--rustc ABSOLUTE_RUST_1_99_1 --work FRESH_DIR --report REPORT`.
Stock proof uses the same work directory and separately
`--stock-tool ABSOLUTE_OFFICIAL_TOOL --target horizon|sunrise --case post-then-pre`
(or `pre-then-post`, `mixed-max`). Use the authenticated SDK and exact Rust
1.99.1 setup from [the stride proof](AUTOPORT-STRIDE.md). Raw source candidate
extensions alone are not official package admission.

### Actual source/JVM/native proof

- 6/6 actual release producer and integrated CLI raw candidates byte-identical:
  START then END, END then START, and maximum 16+16 messages (including one
  empty and one 256-byte literal), on both official target pins. The previous
  actual producer refused all six new candidates. Both exact hook bodies
  matched the unchanged original Hopper Rust converter.
- 550/550 complete phase-sensitive recording trace lines match actual
  JDK25 Java and emitted Rust 1.99.1 body, including independent pre/post
  player absence, source registration order reversal, and multi-message
  boundaries. The full source, class, JAR, source ZIP and caller capture
  hashes, eight exact target mapping rows, and phase traces are recorded
  independently of stock admission.
- 26/26 coherent rehashed source/JVM negatives refuse with no package:
  changed source phase/order, end-only source against mixed JAR, changed
  guard/effect/message, original JVM SAM/guards/message, duplicate bootstrap
  and swapped method handle. Actual JDK25 produces a shared method/bootstrap
  for identical cross-phase callbacks; this precise class inventory also
  refuses without guessing aliases on both targets.
- 20/20 tampered source-only candidate controls refused before invoking the
  negative test compiler marker (same event or hook, wrong certificate,
  inverted guard, missing/extra effect, invalid return, count/owner and
  noncanonical Cargo build script). No mock positive package.
- All 40 previous START/END, ordered and positive-stride, and distinct
  multi-END raw candidates reproduced byte-for-byte using the actual new
  producer and integrated Wave14 CLI.
- Isolated Blood 0.0.29 full-package compiler check and all three new focused
  native AST, lexical and stock grammar tests passed; actual native producer
  release build and integrated release CLI used for positive and negative
  proof. Previous committed stock packages were not changed.

[Exact whole-source/JVM/phase-trace and previous-profile receipt](proof/autoport-mixed-phase-results.json).
Optional `--legacy-root PATH` replays the prior generated wave10/11/12/13
fixture directories without modifying the previously verified artifacts.

### Actual Sunrise stock verification

The authenticated official Sunrise tool (SDK
`814d486a73389a36d02a4e5b1e04e43edd13a439`) and exact Rust 1.99.1 ran actual
unified `autoport-local-verified sunrise`, source checks, stock builds and
separate official exact-build checks of all three positive fixtures. Final
source-only `.smod` archives are 7,073, 7,076 and 7,164 bytes. Each preserves
all nine candidate source/notice members byte-identically, adds only actual
stock-generated schema-3 uses.json (30 API items, both pre and post hooks and
no other hook), passes independent fit exit 0, and has no embedded native
binary, overwrite or private staging leak. Both official SDK tools refuse
raw candidates without generated uses metadata (exit 2). The actual stock
provenance here is local trusted capture, not a live registry lookup.

[Actual Sunrise stock proof](proof/autoport-mixed-phase-stock-sunrise-results.json)
and [source-only artifacts](../artifacts/autoport-mixed-phase/README.md).

### Actual Horizon stock verification

The authentic unmodified Horizon stock tool for pinned SDK
`b7fad5b4222906033b3a3621924169e9256b1eee` and exact Rust 1.99.1 passed
actual host/wasm source checks, real stock build, and repeated independent
exact-build fit for **post-then-pre**, which registers END before START
but preserves correct pre/post timing. The source-only `.hmod` is
9,880 bytes, SHA-256
`91adf81c2f7ba78541666e6db3e26187ae92335f20ff1b5de0ede834949227ed`.
All nine candidate files are byte-identical; only actual stock Cargo.lock
and schema-1 uses.json (29 API items, exactly both pre and post hooks)
were added. Official fit exit 0, no embedded binary, no overwrite or private
staging leak. Other Horizon mixed-phase cases are source/JVM/trace proven
but not separately stock-built in this run.

[Actual Horizon stock proof](proof/autoport-mixed-phase-stock-horizon-results.json)
and [source-only Horizon .hmod](../artifacts/autoport-mixed-phase/post-then-pre.hmod).
The player launcher still compiles ordinary Rust. No in-game or
registry-release claim.
