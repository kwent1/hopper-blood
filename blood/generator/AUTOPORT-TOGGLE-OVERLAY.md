# Certified registered single-key Boolean toggle with local action bar

This is a genuinely stateful client-side profile, separate from the
earlier stateless key and overlay profiles. The whole final Java client
initializer declares one private static-final modern KeyMapping with
canonical owner/action/default letter and one private static Boolean
with an explicit literal initial value. It registers that exact key once,
then one END_CLIENT_TICK callback:

```java
if (client.player == null) return;
if (KEY.consumeClick()) {
    enabled = !enabled;
    if (enabled) {
        client.gui.hud.setOverlayMessage(Component.literal("ON"), false);
    } else {
        client.gui.hud.setOverlayMessage(Component.literal("OFF"), false);
    }
}
```

Only the exact single click, same-field negation and write, subsequent
same-field condition, two mutually exclusive literal nonanimated
action-bar effects, and source-declared initial false/true are
certified. Distinct certificate labels bind the exact initial Boolean.
No drain loop, extra state, alias, getter/setter, other callback,
additional class/resource, computed flag, arbitrary receiver, dynamic
text, concurrent mutation or unsupported effect is accepted. Key default
uses the exact official SDL A–Z ABI. The ordinary generated Rust
source retains one registered mapping and one module-static AtomicBool
with relaxed reads/writes; both certified callback and original source
run the restricted sequential tick path. No hot reload, global mod
ordering, concurrency, gameplay or visual timing equivalence is claimed.

## Independent proof and actual target correction

The authenticated [official registered-key contract](proof/autoport-dual-key-event-contract.json)
and [official nonanimated overlay contract](proof/autoport-overlay-event-contract.json)
bind the target SDK registration/consume methods and local replacement
APIs. Horizon has normal `show_action_bar(Text)`; Sunrise's real
nonanimated operation is `set_overlay_message(Text, false)`.
The independently receipt-verified official JDK25 game/Fabric API
classpaths compile the actual original source. Its exact JVM class
verifier checks both private static fields and class-load initialization,
one exact registration and END lambda bootstrap, original key read/
single-click branch, symbolic same-Boolean field get/negation/put/get,
conditional effects, exact JVM gui/hud/Component/false flag, all branch
offsets and five exact verifier frames (one integer stack join).
Additional original class/method or executable behavior refuses.

The independent complete AST recognizer claims every source node and
binds key declaration/registration, callback registration, private
Boolean declaration, exact write, both reads and branch effect source
nodes. A separate scoped native semantic graph resolves those same
actual key/field/registration/installer/receiver identities, checks
one write and two reads with no other field-use site, and independently
runs original state-site Check on the same field. This does not broaden
the general typed int-state converter. The complete local lexical
converter's original ownership preflight now succeeds because its exact
explicitly imported modern `client.gui.hud.setOverlayMessage(Component.literal(...), false)`
Sunrise effect has been corrected to the real SDK method. The older
direct Gui/inGameHud spelling, dynamic text, computed flags, missing or
shadowed imports, foreign receiver and color animation are not promoted
by the correction. Unchanged original Rust raw state and hook projection
and exact new target-specific SDK adaptation are checked independently.
The strict generator requires the entire local converter and native graph
to agree on the exact original state, key and target body.

Stock admission checks the independent initial label, exact generated
Boolean declaration/same-field assignment/condition, single key mapping
selector and single click, ordered mutually exclusive target operations,
nonanimated false on Sunrise, guard and entire ordinary generated
source/project inventory. Actual stock-generated uses metadata must
contain the real registration/consumption and overlay API, exact post-only
hook and no chat API. Raw suffix alone never means a stock package.

## Reproduction

Use pinned Blood0.0.29 release `generator.main` and `hopper.cli.main`,
verified local analysis exporter, unchanged original Rust converter
driver `converter/own_oracle.rs`, receipt-verified official JDK25/Fabric/
Minecraft game classpaths, and authentic stock SDK Rust1.99.1:

```sh
python generator/proof/autoport_toggle_overlay_certified.py --generator PATH --cli PATH --exporter PATH --oracle PATH --old-generator PATH --library PATH --jdk PATH --api-root PATH --rustc ABSOLUTE_RUST_1_99_1 --work FRESH_DIR --report REPORT
```

Actual stock verification reuses that work directory and adds
`--stock-tool ABSOLUTE_OFFICIAL_TOOL --target horizon|sunrise --case toggle-off-o`
(or another listed fixture). See [the signed stride toolchain setup](AUTOPORT-STRIDE.md).

## Actual release proof

All six actual final combined Blood generator+CLI source candidates
(three field/key variants, both official Java pins) agree with the
unchanged original Rust raw state declaration/hook and independently
checked target-specific SDK projection. All 186 Java and actual emitted
Rust recording lines matched the independently expected registered
key, queue, initial state, single-click Boolean mutation, local-player
guard and mutually exclusive action-bar effects. The prior producer
refused all six new source profiles. All 76 previously certified raw
packages replayed byte-exactly, including the six Wave18 overlays.
Thirty-eight coherent source/JVM controls refused, including actual
official JDK-matching drain, animated and inverted-branch source+class
on both game pins. Twenty-nine stock precompiler controls refused
without executing the tool. Isolated full compiler check and seven
native focused tests passed.

The final common native converter independently emitted all seven raw
statements and exact AtomicBool declaration for each of the six fixtures;
the Sunrise raw correction uses actual nonanimated set_overlay_message
without TODO. The usual key handle projection is applied by the
certified source generator. Actual release authority replay proves the
one correct direct known import/receiver case and thirteen no-promotion
controls (missing/foreign/shadowed imports or callback receiver, old
direct Gui, true/computed flag, dynamic text and wrong phase).
See [actual converter authority receipt](proof/autoport-toggle-overlay-native-authority.json)
and [complete source/JVM/trace/replay proof](proof/autoport-toggle-overlay-results.json).

All three representative Sunrise source-only packages were checked,
built, packed and officially fitted (exit 0) using the authenticated
signed SDK tool and exact Rust1.99.1. Each retained nine original
source members byte-identically and stock-generated 48 actual API
items include real registration, key consume, overlay and post-only
hook, not chat; no embedded binary. See [stock Sunrise receipt](proof/autoport-toggle-overlay-stock-sunrise-results.json)
and [verified stock artifacts](../artifacts/autoport-toggle-overlay/README.md).
Raw suffix-only candidates fail actual target official fit (both exit 2,
missing uses metadata). The authentic Horizon pinned tool also passed native and WASM source
check, build, pack and official fit (exit 0) for toggle-on-a.hmod; exact
nine source members, independently generated Cargo.lock and 48 actual
API items for the real key/post/overlay with no chat. See the
[actual Horizon stock receipt](proof/autoport-toggle-overlay-stock-horizon-results.json). This is bounded sequential behavior,
not gameplay, hot reload or arbitrary Java parity.
