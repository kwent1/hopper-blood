# Closed same-class primitive return helpers

The original `Translator::own_value` starts from a source-resolved method
and admits a method whose body is precisely one `return` value. The portable
retained-state callback now has an independent narrow implementation of
that family. It is not a name-dispatch table and it does not replace the
full original `Own::called`, typed class writer, class graph or general
method/Frame translator.

A new source plan identifies a simple same-class primitive return method
by its declaration token, lexical owner and actual body range. Only a
single return expression, a small primitive signature with no overloads,
closed primitive argument literals and a bounded acyclic pure-return
expression graph are admitted. The topological proof refuses recursive
cycles and unknown calls before the ownership transaction sees them. Every
method-name occurrence in the supplied source set must either be the exact
declaration, or an exact same-class call in the listener or another
admitted return expression. Unused read-only helper definitions can be
recognized when their complete supplied-source call set is empty. Calls,
receivers, literal argument widths and the actual instance/static context
are rechecked during rendering. External references, virtual/inherited or
unknown receivers, public/escaped methods, method references, reflection,
static-import ambiguity, subclass/constructor ambiguity, mutable arguments,
nonliteral parameter expressions and effectful return bodies do not enter
this route.

The existing whole-listener retained-state ownership transaction still
proves every mutable candidate's actual writes and state declarations on
both SDK projections. It may count a read inside the admitted return graph
when the field is an exact same-class static package-private mutable field
or independently established constant. The existing private mutable
class-state policy is not relaxed by this new eligibility rule (avoiding a
second Kept/atomic representation); no writes in getter ranges are admitted.
The actual approved getter identities are carried by the binding, not
reconstructed at the call site. A missing/failed state transaction does
not authorize the retained getter path.

At an admitted call, the inline method scope clears caller-local names,
collections, role values and aliases; key/host effects cannot enter the
closed primitive syntax proof. Only its exact primitive
parameters and independently proven retained fields remain available.
Literal arguments are coerced to the real declared parameter semantics;
numeric width, wrapping, boolean operations and declared return widening
reuse the existing typed hook expression engine. Return expressions can
be used in null-free primitive conditions or, with the same closed RHS
proof, retained-state assignments. Repeated use observes the actual field
value at each source call, not a cached earlier value. No recursive,
effectful/general Java method or unsupported repeated scope is inferred.

## Original raw fixtures and runtime evidence

[retained-getter-original.json](retained-getter-original.json) retains the
exact seven original capture requests (zero-based rows 157–163). They
come from `core/src/convert/own.rs::tests::what_a_method_gives_back`, and
the receipt pins the source file hash and every normalized input hash. The
four positive raw cases are:

* row 157, hash prefix `4bafb310`: `Main.isOn()` reads the owned boolean;
* row 158, `d66f6dce`: `isOff()` is a closed negated getter chain;
* row 159, `2327b25e`: the literal `twice(2) + 1 > LIMIT` primitive return;
* row 160, `9aae775d`: `half() > 0` and declared double return widening.

Both the exact original raw files and their import-only repaired copies
are replayed. The only repair adds the genuine missing
`net.minecraft.client.KeyMapping` and `org.lwjgl.glfw.GLFW` imports. The
original accompanying `demo.util.Helper` source is retained. The raw
sources and repaired variants improve from 0/2 to 3/3 each, with all eight
matching actual original Rust hook/count/state and other compared core
fields exactly except class files. Class files retain their exact prior
Blood projections; unrelated preexisting class differences (including the
recursive/effectful class paths) are explicitly recorded rather than
misrepresented as fixed.

The exact original effectful `both()`, recursive `loops()` and unknown
`twice(client.fps())` cases (rows 161–163) remain refusal controls, including
import-only repaired variants. Additional negative controls cover unknown
receivers, inheritance, overloads, external method access, method-reference
escapes, reflection, private mutable ownership, unknown/literal-unsupported
arguments and missing owner statement proof. The existing unbraced-else
state-owner boundary remains refused rather than broadening it as part of
getter rendering.

[retained-getter-results.json](retained-getter-results.json) records 106
original and prior regression replays. All 106 integrated default CLI
projections exactly reproduce the independently linked converter with the
original Rust fallback unavailable. Twelve valid cases are newly complete
(eight original raw/repaired cases and four direct closed getter variations
with retained numeric/boolean writes). All 74 previous wave13 retained
numeric, owner and guard cases keep the exact previous CLI and core
projections. All 20 refusal controls, including the unbraced-else boundary,
remain exact.

The actual Java source modified only by the import repair executes on
OpenJDK with minimal Fabric tick/chat and otherwise irrelevant KeyMapping /
GLFW stubs. The real Java primitive method semantics and static fields are
used, with three input seed tuples and three callback invocations each.
The raw original source itself is not fabricated into a compilable source;
its runtime counterpart is the exact import-repaired form. The four new
valid variants run their actual source. Both Horizon and Sunrise emitted
Rust hooks and generated atomic declarations execute separately with the
same recording-state protocol, matching the Java state/chat observations
in debug and optimized builds. Both exact target projections also pass
actual pinned SDK ClientHost source checks. No full SDK-linked/game
runtime or general recursive/virtual-dispatch parity is claimed.

Five focused VM and native release Blood test groups pass. Isolated
converter check passes; lint retains existing baseline warnings/advice
without a clean-lint claim. Reproduce using
the pinned tools, original CLI/core oracle and SDK sources:

```sh
python3 blood/converter/retained_getter_replay.py \
  --baseline /path/to/wave13/hopper-blood \
  --baseline-backend /path/to/wave13/hopper-converter \
  --backend blood/bin/hopper-converter --front blood/bin/hopper-blood \
  --reference target/debug/hopper --oracle /path/to/hopper-owned-reference \
  --java "$(command -v java)" --cargo "$(command -v cargo)" --rustc "$(command -v rustc)" \
  --horizon /path/to/horizon/crates/horizon-mod-api \
  --sunrise /path/to/sunrise/crates/sunrise-mod-api \
  --horizon-lock /path/to/pinned/horizon-probe/Cargo.lock \
  --sunrise-lock /path/to/pinned/sunrise-probe/Cargo.lock \
  --target /path/to/cargo-target
```

Subsequent checkpoint: [closed retained write-return conditions](RETAINED-EFFECT-CONDITIONS.md)
adds only source-proven ordered static Boolean helper effects in a direct
if condition. The original effectful-request refusal is superseded for
that bounded profile; recursive, escaped, non-direct and unknown calls
remain refused, and this checkpoint's receipt stays pinned.
