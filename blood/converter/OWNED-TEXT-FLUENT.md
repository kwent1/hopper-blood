# Closed fluent mutable Text chat observation

Extends the preceding [unique-local mutation](OWNED-TEXT-MUTATION.md)
and [branch ownership](OWNED-TEXT-BRANCHES.md) profiles without introducing
a general mutable-reference alias model. The original Rust capture
`owned-text-fluent-original.json` is request SHA-256
`c47d02cad633f6d7bff6726002486df7d2c841ad8ba555e42c4cb708f8e5b3d9`
(zero-based capture 203), with a second fresh local observed as:

```java
MutableComponent b = Component.literal("b");
client.player.sendSystemMessage(b.withStyle(ChatFormatting.RED));
client.player.sendSystemMessage(b);
```

The Java method returns its mutated receiver, not a separate styled value.
The old implementation deliberately refused the whole three-statement
group instead of emitting stale text. The new bounded proof supplies
the exact source argument range of the first direct chat observation and
the final direct observation to the owned local. It verifies the unique
fresh factory, imported mutable type, all source uses, complete allowed
fluent chain, and that the following direct observations are consecutive,
with no later mutating use, alias, capture or escape. Only the already
admitted literal, fresh child and known formatting methods are allowed.
Mojang and Yarn chat signatures are checked separately.

The consuming target SDK operation reassigns the mutably bound local once,
then the first direct chat observation uses a value clone only if a later
observation needs it. Any intermediate direct observation clones; the
final one moves the owned value. The two generated lines count as one
Java source statement.

```rust
let mut b = Text::literal("b");
b = { let mut t = b; t.style.color = Some("red".into()); t };
let _ = host.chat_line(b.clone());
let _ = host.chat_line(b);
```

The previous standalone mutation + repeated observation refusal is
deliberately retained; this extension handles only the explicitly proved
first fluent observation profile. It does not reinterpret later mutation,
an action-bar send, an unknown observer, branch observation, unresolved
import, shared child or repeated fluent mutation as safe.

## Reproduction and boundaries

`owned_text_fluent_replay.py` replays the exact captured request and the
same Java source with only legitimate omitted explicit imports supplied.
It also exercises inherited branch and nested lifetime proofs, Mojang
and Yarn variations, prior wave 8/9 regressions, and independent negative
controls. The original Rust core and frontend are observed separately
from the default native Blood frontend with fallback unavailable.

The SDK typechecks use each pinned real ClientHost / Text type. The JVM
fixture runs the Java receiver mutation and Java argument evaluations
against a minimal recording model; the separately compiled Rust recording
model executes the exact emitted lines. The proof does not claim live
Minecraft game behavior or full SDK-linked runtime execution.

The standalone release replay covers 57 inputs: 11 newly complete source
cases (including the original capture with genuine imports and the three
prior mixed-prefix checkpoints), 32 unchanged prior reports and 14
unchanged new negative controls, including the raw capture. The original
raw source is still missing required imports and remains 0/1, rather
than guessing its API identity. With those imports supplied, the old
native Blood frontend converted 3/6 statements, the original Rust core
4/6 while leaving two mutating statements TODO, and the new converter 6/6.
The exact original Rust snippet was independently executed in the
recording model; it emits two stale unstyled values per tick rather than
the JVM's appended text and two red observations. This is a deliberate
Java-equivalent extension, not byte-identical reproduction of that stale
old output.

All 57 cases also replay through the combined native Blood default CLI
with the Rust fallback deliberately unavailable and exactly match the
independent release backend's frontend projection.

Both Horizon and Sunrise pinned SDK checks and 11 generated Rust recording
tests each passed, matching 56 Java chat-tree observations per target.
The focused actual Blood VM and native-release suites each pass 12/12
tests; actual Blood package check passes. The lint result includes
nonblocking existing diagnostics and one new two-field value-plan copy
advice. No game or full SDK-linked runtime was executed.

See `owned-text-fluent-results.json` for replay data, executable hashes,
exact original/Blood projections and matched recording traces. The
`--reuse-sdk` option accepts the previous completed SDK receipt only
when binary hashes, per-case replay fields, SDK manifest and the exact
reconstructed host source hashes all agree, so an integrated frontend
replay need not repeat the same warmed cargo build.
