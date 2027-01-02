# Closed effectively immutable package-static primitive snapshots

Original Hopper's retained-state checker intentionally requires a written
mutable field. Capture 324 is a valid, smaller read-only case once its
missing imports are supplied:

```java
static boolean on = true;
// direct client tick:
if (on) {
    client.player.sendSystemMessage(Component.literal("a"));
}
```

The original Rust converter and previous native Blood converter both
leave this callback TODO. The package-static declaration is not actually
Java `final`; blindly treating arbitrary nonfinal fields as constants
would be unsound. This native extension therefore uses a separate
source-closed snapshot proof, not a new general field model.

- One exact package-static, nonannotated, nonvolatile primitive slot
  (`boolean`, `int`, or `long`) with an initializer already admitted
  by the existing typed literal/constant-expression rules, or the Java
  default initializer.
- All occurrences of that exact name must resolve to the actual supplied
  owner declaration or a read in a directly registered client-tick block.
  Every read has an allowed primitive operand boundary; writes, nested
  escaped references, assignments including shift compounds, shadowing,
  ambiguous receiver ownership, reflective/static-import access, and
  other source methods/owners are conservatively rejected. Nested lambda
  and method-reference syntax inside the reader listener is also a
  refusal for this direct-reader profile. The existing
  nonconstant field ownership scan independently has to prove no
  recognized writes and all exact use ranges.
- The new profile requires explicit unambiguous imports for the known
  simple-name Fabric/Minecraft APIs actually referenced by the source.
  In particular, a raw captured input missing these classes is not promoted.
- Only after these two proofs is the internal callback field binding
  represented by its typed immutable literal snapshot. The Java source
  stays untouched; no additional duplicate retained Rust class or atomic
  storage is emitted for it. An existing actually mutable retained field
  may still coexist through its unchanged atomic ownership rules.
- Each nonfinal snapshot is flagged separately from a genuine explicitly
  final constant. Every reading listener must pass complete actual
  Horizon and Sunrise preflight; if any fails, the new snapshot is
  revoked, unlike the existing explicit-final partial conversion
  policy. This prevents a speculative value in unsupported control.
- The bounded candidate scan cannot expand arbitrary state ownership.
  Source closure is proved only for the supplied complete source set,
  not dynamically loaded foreign code or an unprovided mod/runtime
  class loader.

## Evidence

`readonly-state-original.json` preserves actual raw zero-based request
324 (normalized SHA-256
`1328a8c21fe3a83be16832c1d354cbe79862da87adcabf6c7d4b653cd837ba70`).
Its valid fixture adds only genuinely omitted KeyMapping, GLFW, Component
and ClientModInitializer imports. The original Rust and old Blood core
both report 0/1 converted on raw and repaired forms. The raw fixture
remains conservative; the imported valid checkbox-style state is a
Java-equivalent extension, not a byte-identical reproduction of old TODO.

`readonly_state_replay.py` uses the original Rust CLI/core oracle, prior
native CLI/linked backend and the new common native frontend + separately
linked backend, disabling fallback. The JDK-compiled original fixture
and typed boolean/int/long variations use minimal recording Fabric and
Minecraft stubs. The generated Rust recording model executes the exact
emitted hook fragments in debug and optimized modes, including the same
retained mutable state snapshots when applicable. Actual pinned Horizon
and Sunrise SDK ClientHost typechecks are independent evidence. No
game or full SDK-linked runtime is asserted.

The final native default frontend replays all 130 cases (125 unique
request hashes) exactly against the separately linked native backend,
with the Rust fallback unavailable. Seven inputs are newly complete,
104 previous complete core/frontend reports remain byte-identical, and
19 additional raw or negative-control reports remain unchanged. The raw
original stays 0/1 TODO. The import-only valid original now converts
2/2 statements without any generated backing state, observing `a`
once per tick. Its old original Rust output deliberately remained TODO;
this is a source-proven Java-equivalent extension.

Both actual SDK Host source typechecks pass seven cases each. The
generated Rust recording models match 22 actual JVM chat/state
observations per target with both debug and optimized builds (88 total),
including signed int wrapping, exact 64-bit width, default primitive
values, qualified reads, direct mixed mutable counter and readonly bound,
and the actual original's three chat observations. The focused Blood
VM tests pass 5/5 after the explicit nested-capture refusal; the actual
package check passes. No duplicate release build was needed for this
lane; the integrated native release frontend and linked backend supplied
the final executable proof.

See `readonly-state-results.json` for exact hashes, per-case projections,
prior guards and behavior recordings.
