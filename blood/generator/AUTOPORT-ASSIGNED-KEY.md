# Certified initializer-assigned keyboard mapping

Fabric's official modern key mapping API documents initializing a key by
assigning the return of `KeyMappingHelper.registerKeyMapping(new KeyMapping(...))`.
The two separate complete-only profiles
`strict_fabric_initializer_assigned_key_drain_literal_chat_v1` and
`strict_fabric_initializer_assigned_key_single_click_literal_chat_v1`
admit exactly this source pattern:

- One final Fabric client initializer class and one private static mutable
  `KeyMapping` field without a declaration initializer.
- Exactly one unconditional field assignment in `onInitializeClient`:
  the returned result of registering a freshly constructed exact canonical
  keyboard mapping, mod-owned label, modern SDL letter A–Z, Category.MISC.
- Exactly one direct `END_CLIENT_TICK` registration following the assignment;
  the callback has its independent null-player return and a single exact
  `while (KEY.consumeClick())` (drain) or `if (KEY.consumeClick())` (single)
  literal-chat group of 1..16 messages.

Other assignments, aliases, captures, fields, methods, callbacks, arbitrary
registrations, dependencies, resources or mixed state are not admitted.
The separate existing static-final and single-click key profiles remain
unchanged; new packages use their own explicit source header and certificate.

## Registered mapping identity, whole-source and JVM proof

Both official Fabric key mapping source JARs matching the pinned official
classpaths were fetched from the publisher, verified against published
SHA-1 and measured SHA-256. The API's direct registration delegates to the
registry which adds and returns the same mapping object on success.
Both authenticated SDK sources define native owner-bound Controls
registration, and the prior one-click contract proves the consume operation
per pending click. See the
[official assigned-key contract receipt](proof/autoport-assigned-key-event-contract.json).
This is API/registration identity evidence, not an assertion of identical
screen/UI layout or actual game/runtime behavior.

The whole-source independent lexical and pinned Java AST recognizers check
exact declared type, modifiers, no initializer, single assignment, exact
constructor/default/category/language key, exact callback, body and complete
AST claims. The original JAR's whole-class layout and symbolic verifier
require exactly one private static KeyMapping field, no ConstantValue or
class initializer executable method, constructor, exact public initializer
(stack 6), the allocation/constructor, static official register returning
the mapping, exact field `putstatic` before installing the END event, exact
lambda bootstrap/guard/consume/forward branch and backedge only for drain
mode. Other original code and mutability behavior are not inferred.

Independently, the native semantic graph proves a single final class, one
field/method, the exact assignment expression's matching resolved field,
direct initializer order, and precisely one write and one receiver use of
that field inside the registered callback. No escape or alternate writes.
The graph's exact key declaration/registration AST node IDs must match
the separate whole-source AST certificate, including the mod-owned
mapping identity and SDL default. Both actual hook conversions match the
independent exact source body; Sunrise uses the pinned mapping-handle
projection. The strict stock checker requires explicit assigned-key header,
matching click-flow grammar, owner, registration, count, actual SDK key
registration/use metadata, and only the END/post hook. Raw extension alone
is not fit evidence.

Reproduce with Blood 0.0.29 actual release `generator.main`,
`hopper.cli.main`, analysis exporter `hopper.apps.network.main`, original
Hopper Rust converter oracle driver `converter/own_oracle.rs`, and official
JDK25 target API classpaths matching `qa/autoport-wave2/` receipt hashes.
Run `proof/autoport_assigned_key_certified.py --generator PATH --cli PATH
--exporter PATH --oracle PATH --old-generator PATH --library PATH --jdk PATH
--api-root PATH --rustc ABSOLUTE_RUST_1_99_1 --work FRESH_DIR --report REPORT`.
Actual stock verification uses the same fixtures with
`--stock-tool ABSOLUTE_OFFICIAL_TOOL --target horizon|sunrise --case
assigned-o-once` (or another listed assigned case), using the authenticated
SDK/toolchain setup from [the stride proof](AUTOPORT-STRIDE.md).

## Actual source/JVM/queue proof

- 8/8 actual common release generator and integrated CLI candidates
  byte-identical, four assigned single-click and four assigned drain cases
  on both target pins with SDL A/O/Z defaults and bounded multi-message,
  empty and 256-byte literal cases. All eight new Java profiles are refused
  by the previous actual generator. Every emitted hook matches the original
  Hopper Rust converter after exact target Sunrise mapping adaptation.
- 546 complete Java/Rust registration and queue-recording trace lines match:
  exact JDK25 original class bytes compiled against the publisher-receipt
  official game classpaths and exact Rust1.99.1 actual emitted body.
  Assigned single consumes at most one, leaving `[3,2,1,0,0,2,1,1]`
  after eight ticks; assigned drain leaves `[3,0,0,0,0,2,0,0]`.
  Original JAR, class, source archive and independently supplied capture
  digests, exact target mapping rows and native candidate hashes are recorded.
- 28/28 coherent rehashed source/JVM negatives refuse with no output:
  wrong click flow, SDL default, public field, extra write, ignored register
  result, wrong LHS, inverted guard/extra operation, JVM message/default,
  field modifiers, mutated original store opcode, guard and stack maps.
- 20/20 modified stock source candidates refuse before invoking the negative
  compiler marker: old static-key label/header, assigned drain label on
  single body, while substitution, wrong key/default/owner/category/count.
  No mock positive package.
- 54/54 previous strict raw source packages (START/END, counters/stride,
  multi-END, mixed phase, pre-existing static key single/drain) replayed
  byte-for-byte on the final common producer and CLI. Previous committed
  stock packages were not changed.
- Full isolated Blood0.0.29 package compiler check and four new focused
  native AST, semantic field-use, lexical/converter and stock grammar tests
  passed. Actual common release producer/CLI were used for native proof.
  Earlier proof directories can optionally be rechecked using
  `--legacy-root PATH` without modifying prior fixtures.

[Exact whole-source/JVM/queue and previous-profile proof](proof/autoport-assigned-key-results.json).

## Actual Sunrise stock verification

The authenticated official Sunrise SDK `814d486a73389a36d02a4e5b1e04e43edd13a439`
and exact Rust1.99.1 passed actual unified `autoport-local-verified sunrise`
source check, stock build and independent pinned fit (exit0) for both
representative assigned modes: O single-click (8,215 bytes) and A drain
(8,156 bytes). Each source-only `.smod` keeps all nine original candidate
members byte-for-byte, adds actual schema-3 uses.json (45 entries including
the actual key APIs and only the END/post hook), no overwrite or private
staging leak, no embedded binary. Both actual stock tools refuse the raw
candidate without stock-generated metadata (exit2).

[Actual Sunrise source-only stock receipt](proof/autoport-assigned-key-stock-sunrise-results.json)
and [real packages](../artifacts/autoport-assigned-key/README.md).
## Actual Horizon stock verification

The authentic unmodified pinned Horizon tool (SDK
`b7fad5b4222906033b3a3621924169e9256b1eee`) and exact Rust1.99.1 passed
actual host/wasm source checks, real stock source build and separate exact
official fit (exit0) for the assigned O-key single-click fixture. Its
source-only `.hmod` is 11,023 bytes, SHA-256
`c54b635c884dd6b2bb7caa6d9cec78cf157aaaa41e99472aa6d91b99210a7d40`.
All nine original source/notice members remain byte-identical; only actual
stock Cargo.lock and schema-1 uses.json (45 API items, actual native
key registration/consume and only the END/post hook) were added. No overwrite,
private staging leak or compiled binary. Other positive Horizon assigned
cases are complete source/JVM/queue proven but not independently stock
built in this run.

[Actual Horizon stock receipt](proof/autoport-assigned-key-stock-horizon-results.json)
and [source-only .hmod](../artifacts/autoport-assigned-key/assigned-o-once.hmod).
Player launcher still compiles ordinary Rust. No gameplay or registry
release claim.
