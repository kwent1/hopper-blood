# Certified nonanimated local HUD action-bar source

This is a separate complete-only certification for an actual modern
Java Minecraft GUI action, not another spelling of a chat message. A
final client initializer contains one exact END_CLIENT_TICK callback,
one null-player early return, and 1..16 ordered direct effects, at
least one of which must be:

```java
client.gui.hud.setOverlayMessage(Component.literal("HUD status"), false);
```

Optional direct player literal chat effects may be interleaved. Separate
certificate labels distinguish overlay-only and mixed overlay/chat. The
entire source and payload are certified; no extra classes, fields,
callbacks, resources, state, aliases, computed flags, animated overlays,
indirect receivers or nonliteral messages are admitted. This does not
support arbitrary HUD drawing or game UI behavior.

## Exact target API and independent original Java evidence

See the [authenticated SDK contract receipt](proof/autoport-overlay-event-contract.json)
with exact signed surface and archive hashes and real API method IDs.
Horizon documents `show_action_bar(Text)` as the normal local action-bar
replacement with its normal timer; Sunrise explicitly documents
`set_overlay_message(Text, false)` as nonanimated local single-slot
replacement, not chat/history, network or narration. Text encoding is
the existing bounded plain literal certificate. Actual rendering/timing,
third-party mod interference, accessibility behavior and gameplay are not
claimed.

The original source compiles with authenticated official JDK25
Minecraft/Fabric API classpaths for the two pinned games. The independent
lexical and AST certifications bind exact callback owner/registration,
all ordered effect source spans, direct receiver chain and literal false
flag. The original authored JVM class independently verifies exact
Minecraft.gui and Gui.hud field references, Component.literal method,
iconst_0 animation flag and Hud.setOverlayMessage(Component,Z)V
invocation, original guarded lambda/stack map, bootstrap, and exact
other class/member inventory. Both classpaths produce the verified
three-stack lambda layout.

The narrow semantic AST rule recognizes only a direct known callback
client -> gui -> hud receiver and canonical literal Component invocation
with literal false. It preserves the old direct gui recognition path
unchanged and rejects foreign, wrong-field, shadowed type, computed
flag and dynamic message. The entire native graph and original local
converter raw body must match independently reconstructed source order.
The existing local converter's Sunrise TODO override is accounted for
**exactly** by each independently parsed overlay statement's source
span; all other lines must match. No TODO appears in the generated
candidate: only the proven operation is adapted to the real Sunrise
API. Stock admission separately checks target method spelling, literal
false (Sunrise), separate overlay/chat profile labels and exact guard,
effect count, project inventory, authentic post-only hook/API metadata.
The raw candidate still requires real SDK compiler/fit and cannot be
passed off as a stock package.

## Reproduction

Use pinned Blood0.0.29 release `generator.main` and `hopper.cli.main`,
verified analysis exporter, unchanged Rust reference driver
`converter/own_oracle.rs`, receipt-verified official JDK25 classpaths
and exact signed SDK stock Rust1.99.1. Run:

```sh
python generator/proof/autoport_overlay_certified.py   --generator PATH --cli PATH --exporter PATH --oracle PATH   --old-generator PATH --library PATH --jdk PATH --api-root PATH   --rustc ABSOLUTE_RUST_1_99_1 --work FRESH_DIR --report REPORT
```

Actual stock proof reuses the same source/JAR/capture work directory
with `--stock-tool ABSOLUTE_OFFICIAL_TOOL --target horizon|sunrise
--case overlay-one` (or another fixture); verified SDK/toolchain setup
is described in [the stride proof](AUTOPORT-STRIDE.md).

## Actual release proof

The final integrated Blood release generator and CLI produced six exact
raw source candidates (three profiles, each on both official JDK25 game
pins), and the actual common native converter's raw effect blocks agree
with the unchanged original Rust oracle (3/3, 7/7 and 18/18 converted
statements). All 210 independently expected Java/actual emitted Rust
recording trace lines match: direct same-slot replacement, chat
separation and ordering, null guard, repeated overlays, empty literal
and 256-byte bound. These recordings are not actual gameplay or timer
checks. All 70 prior certified raw candidates replayed byte-exactly;
the prior producer refused all six new candidates. Twenty-four
source/JVM rehash negatives refused, including actual matching original
source+JDK classes with animated true and computed flag on both game
pins. All 21 stock precompiler guards refused without executing the
compiler. Whole isolated Blood compiler check and four focused native
tests passed. The [release receipt](proof/autoport-overlay-results.json)
records the exact JAR/source/capture, classpath, original Rust oracle
and final combined native binaries' digests.

The actual authenticated Sunrise SDK stock tool and exact Rust1.99.1
checked, built, packed and fitted all three representative source-only
packages. All nine original source members were byte-identical and
there is no embedded binary. The stock-generated API metadata has
27 items for overlay-only and 29 for mixed, including the actual
Sunrise client overlay method, post-only hook, and chat API exactly
when the mixed profile requires it. The unbuilt candidate fails
official fit on both targets (exit 2, missing uses metadata). See the
[actual stock Sunrise receipt](proof/autoport-overlay-stock-sunrise-results.json)
and [verified stock package artifacts](../artifacts/autoport-overlay/README.md).
The actual authenticated Horizon SDK/tool also checked native and WASM
source, built, packed, and officially fitted the mixed-order source-only
Horizon package (exit 0). All nine source members and authentic Cargo.lock
are retained; the stock-generated 28 API items include the actual Horizon
client action-bar and chat methods with only the post hook. See the
[actual stock Horizon receipt](proof/autoport-overlay-stock-horizon-results.json).
