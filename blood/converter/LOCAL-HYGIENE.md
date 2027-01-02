# Source-proven scalar local name hygiene

Hopper's original local frame deliberately marks two different Java
declarations as lost if their normalized Rust names collide. The original
zero-based request **266** demonstrates this:

```java
int maxFPS = 10;
int max_f_p_s = 20;
client.player.sendMessage(Text.literal("sum=" + (maxFPS + max_f_p_s)), false);
int safe = 3;
client.player.sendMessage(Text.literal("" + safe), false);
```

Both original Rust Hopper and the previous native Blood converter emit only
the last two statements, with the distinct colliding names and their
observation left TODO. Silently sharing one Rust name would produce the
wrong result. The new native profile uses a per-listener map of distinct
source declaration identities to hygienic Rust names, leaving the original
standalone normalization function unchanged:

```rust
let max_f_p_s_1 = 10;
let max_f_p_s_2 = 20;
let _ = host.chat_line(Text::literal(format!("{}{}", "sum=", max_f_p_s_1 + max_f_p_s_2)));
let safe = 3;
let _ = host.chat_line(Text::literal(format!("{}{}", "", safe)));
```

(The actual typed renderer controls Java-width arithmetic and formatting.)

## Admission and rollback

The new map is deliberately confined to a complete client-tick body of
straight, top-level immutable scalar literal declarations and direct chat
observations. Each declaration has a unique Java spelling and source
position; only a previously declared exact identifier can be read. Every
declaration must be observed, and direct chat requires the explicit,
unambiguous imported Mojang Component or Yarn Text type. The source
expression grammar permits literals, parentheses, exact local references,
primitive arithmetic and concatenation; the existing typed converter is
a separate gate on types and actual permitted Java semantics.

All normalized source-local spellings and reserved runtime names are
reserved before allocating deterministic numeric suffixes in Java
declaration order. Existing names such as `max_f_p_s_1` cannot be
accidentally reused. Distinct types do not acquire the same binding.
The normal local declaration and expression readers use the same map.
Both Horizon and Sunrise rendered bodies, including their local tidy
pass, must be wholly complete and contain exactly one emitted declaration
per new binding; otherwise the entire collision plan is dropped and the
original withholding/recovery path is replayed.

This does **not** infer collisions in nested/sibling scopes, capture,
reassignment, arbitrary helper calls, unknown values, receiver-qualified
field names, reflection, or invalid/missing text import cases. The
existing collision refusal and independent noncolliding source behavior
remain in place outside this bounded profile.

## Evidence

`local-hygiene-original.json` preserves exact raw request 266 (normalized
SHA-256 `0f51368bc1e080ebeb0899c5fd6ef8ffa158480832bd56aeecb697a14d936fea`).
The valid typed fixture adds only its three genuinely omitted imports
(KeyMapping, GLFW and Yarn Text); the raw request preserves the existing
conservative 2/5 report. The previous original converter also emitted
2/5; its omission of the distinct-name sum is not the desired Java
behavior.

`local_hygiene_replay.py` compares the original Rust oracle, previous
native core and CLI, new linked release core and default native frontend
with fallback unavailable. It runs actual Java source fixtures against
minimal recording Fabric/Minecraft lifecycle and Text stubs, and exact
emitted Rust in debug and optimized recording execution; both actual pinned
SDK ClientHost typechecks are separate evidence. No live game or SDK-linked
runtime is claimed. The exact original incomplete output is also executed
separately to demonstrate the missing observation.

The final common native release frontend replays 91/91 cases exactly
against the separately linked release backend, with the Rust fallback
unavailable. Seven complete positives are newly supported, 69
historical core/frontend reports and 15 new negative/raw reports remain
byte-identical. Actual request 266 with only genuine imports added
changes from native/original 2/5 to 5/5, and the three JVM ticks observe
`sum=30` followed by `3` each time. The exact original Rust snippet
separately executes only the `3` observation, confirming its missing
sum instead of falsely labeling it Java-equivalent.

The new positives exercise existing suffix collisions, mixed-width,
Boolean, String, reserved Rust words, a three-member collision group,
and signed i32 overflow. Both real SDK typechecks pass seven emitted
hook cases; the exact generated Rust matches 24 Java chat observations
per target in debug and optimized recording execution (96 total).
The original incomplete recording model executes separately and passes
in both modes/targets. The actual isolated Blood package check and
broader local VM suite pass (37/37 tests); the final integrated native
release executables perform the full replay above.

See `local-hygiene-results.json` for the request hashes, case projections,
previous guards, executable hashes and recording traces.
