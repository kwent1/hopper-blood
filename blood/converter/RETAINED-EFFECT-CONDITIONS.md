# Closed retained write-return conditions

Complements the existing [same-class pure retained getter](RETAINED-GETTERS.md)
proof. Original Hopper's supplied zero-based capture 161 (saved unchanged in
`retained-effect-original.json`, normalized request SHA-256
`b2e1c89adeadc6d961d855550cf79c1fb09028f48b556b9d345ccd09a6bc4b67`) calls a package-static method inside
a direct client-tick condition:

```java
static boolean on = true;
static boolean off;
static boolean both() { off = false; return off; }
// callback:
if (both()) return;
on = !on;
```

The previous native Blood implementation rejected the effectful helper and
retained the whole control/ownership-sensitive group as Java. The original
Rust converter produces an atomic `ON` and a separate class-owned
`Kept<bool>` backing `off`. The new Blood native converter proves exact
supplied source ownership of both package-static fields and emits one
ordinary retained atomic per field; it does not add a parallel class
storage representation. The visible class starter is not promoted.

```rust
OFF.store(false, Relaxed);
if OFF.load(Relaxed) {
    return;
}
ON.store(!ON.load(Relaxed), Relaxed);
```

## Admission and evaluation

- Within the already-proved same-class owner and method declaration graph,
  admit only static, zero-argument, non-public Boolean methods with up
  to eight straight primitive writes before a single final return.
- Every write target is the exact owning class's static package-private
  primitive field. The typed state renderer independently verifies all
  writes and the final pure Boolean expression in the isolated method
  frame; caller locals, aliases, configuration, host roles and other
  getters are deliberately not available.
- Every actual call must be the entire condition of a source `if`
  (optionally directly negated). The ordered writes execute once,
  immediately before the selected condition, then the established
  statement converter handles the consequent and optional alternative.
  Effectful methods never enter the ordinary expression or RHS getter
  path. Full branch conversion and actual emitted writes are required
  by the unchanged ownership transaction.
- Source overloads, public mutable or private class-owned storage, unknown receivers,
  method references, reflection, recursion, escaping/captured calls,
  dynamic arguments, method calls in the write sequence, unsupported
  local declarations, compound short-circuit invocations, and repeated
  loop scopes remain refusals. Qualified method calls are admitted when
  declaration identity is exact; a separate qualified-field-write
  fixture that cannot pass the existing ownership transaction remains
  explicitly refused.

No effectful expression is duplicated or hoisted out of its containing
branch; Java statement accounting counts the source conditional once.
The previous pure getter capacity is unchanged; a separate bounded
effect candidate set cannot consume its budget.

## Reproducible evidence

`retained_effect_replay.py` uses the pinned original Rust frontend and
core oracle, separately linked native release Blood backend, actual JVM source
fixtures, compiled debug/optimized emitted Rust recording traces, and
actual Horizon/Sunrise SDK ClientHost typechecks. Raw capture 161 is
preserved; only the genuinely omitted explicit KeyMapping and GLFW
imports are supplied when compiling its Java fixture. Existing
`retained-getter-original.json` and previous receipt remain unchanged.

The original Rust capture's exact emitted class and hook are also run
in a separate debug and optimized recording model of the existing
`Kept<T>` interface. This verifies the alternate backing representation
against the same JVM field snapshots, not byte-identical Rust generation.
The native SDK-linked or live gameplay runtime is not claimed.

The final common native release frontend replays all 127 cases with the
Rust fallback deliberately unavailable and agrees exactly with the
separately linked release backend's frontend projection. Seven inputs
are newly complete; 103 prior core and frontend reports remain
byte-identical, and all 17 additional refusal controls preserve the
previous reports. Actual row 161, both raw and with only genuine
imports restored, changes from native 0/2 to 3/3; the original Rust
oracle was also 3/3, but with its distinct Kept class storage/hook
projection. Its original emitted Rust recording model passes the
same nine seeded field snapshots both debug and optimized.
The new emitted Rust matches 81 JVM chat/state observations per target
in seven recording tests each, both debug and optimized; actual
Horizon and Sunrise SDK ClientHost typechecks pass. The final
isolated Blood VM suite passes 24/24 and package check passes. The
isolated duplicate native build was intentionally stopped to free
shared memory; the actual integrated release frontend and linked
backend were used instead.

See `retained-effect-results.json` for the case-by-case comparison,
binary/source hashes, traces and tested refusal boundaries.
