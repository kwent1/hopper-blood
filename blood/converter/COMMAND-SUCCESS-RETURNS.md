# Exact successful command returns

The typed command action evaluator now admits closed Java early successful
returns from an actual Brigadier executor. The only represented result is
Java literal `1` or the actual source-resolved
`com.mojang.brigadier.Command.SINGLE_SUCCESS`. Bounded conditions and
scoped immutable scalar/String/Text locals still use the current exact
Java-width expression and argument-getter rules. A successful return can
occur in an unbraced branch, an ordinary nested branch, or in both arms of
a terminal direct lambda. When a branch returns successfully, statements
after that branch run only on paths that did not return. If both branches
return, unreachable statements following them are refused rather than
silently reordered or executed.

Horizon consumes the handled command with its actual `Flow::Cancel`
result. Sunrise's actual typed executor returns `Option<i32>`: a Java
early successful return becomes `return Some(1);` inside the generated
closure, and an ordinary unindented terminal return keeps the closure
tail expression `Some(1)`. The emitted return does not merely leave the
conditional block. Both-terminal branches diverge by returning success
from the executor. This is a target-specific Rust control-flow
translation using the real SDK result types, not an invented command API.

Private/nonvirtual same-owner terminal references and terminal wrapper
calls with a final explicit successful return reuse the same early
success rule; the command leaves at that helper's successful exit.
Ignored-result or compound delegation scopes continue to refuse branch
returns because returning from one helper is not necessarily returning
from its caller. Unknown effects, invalid arithmetic, unresolved
contexts, wrong source/constant type, arbitrary command result values,
unreachable suffixes, incomplete typed roots and dynamic predicates
remain outside this rule.

## Exact constant authority

The new typed early-return and implicit-expression rule requires the
actual Brigadier `Command` import and an unshadowed exact
`Command.SINGLE_SUCCESS` receiver. A Java local lookalike class whose
`SINGLE_SUCCESS` equals zero demonstrates a real prior semantic bug: old
legacy generated Rust treated it as success 1, but valid Java returns
zero. The fixed route refuses the competing class/import/binding. It
does not infer arbitrary non-success integer results.

For compatibility only, the previous simple raw explicit-return
heuristic without an actual `Command` import remains isolated when the
supplied source contains no explicit competing class/import/binding.
It never authorizes the new typed early-success or implicit-expression
rule. Exact raw original capture 172 omitted the Command/ClientCommands
imports and had an unresolved unused raw context; its historical
legacy 2/2 projection remains unchanged, not a source-valid claim.
The actual-import/generic-context correction is separately tested.

The old rich command fixture's deliberately unsupported successful early
exit is now an exact supported rule; its negative test is narrowed to
non-success result zero. The other unknown-effect, divisor, mutation,
branch-local and route guards retain their assertions.

## Validation

Portable proof `command_success_returns_proof.py --help` checks actual
official Brigadier JDK registration, parsing and source callbacks using
recording Fabric/Text objects; the actual previous/current/original
converter outputs; generated Rust runtime on recorded typed
invocations; and both pinned SDK source checks. The valid Java
lookalike-zero counterexample is independently executed and recorded.
The receipt distinguishes original raw incomplete compatibility from
corrected valid source and newly admitted exact early execution. Actual
independent SDK command-parser execution from Wave15 is still
unverified due to build-resource failures, and this proof does not
claim live game/Fabric execution or stock package admission.

Final integrated converter `f3a279ac2f0f0bedfa7e8045e741ffc3886fbedda56cd92c9514038d21eba5c8`
converted all 60/60 statements across seven corrected valid command
roots (previous native 0). The actual JDK executed 83 Brigadier input
queries plus a separate lookalike-constant counterexample; generated
native Rust matched 97 Horizon and 93 Sunrise recording checks, with
four further checks proving whole-root Sunrise omission for uppercase
literal `Early`. Twenty fixture modules typechecked against the pinned
SDKs (10 per target). Twenty-seven valid original Rust runtime checks
matched Java on the original-supported subset. The previous rich
successful-return guard is now independently validated as a positive.
The raw original capture 172 report remains byte-identical to the
previous native converter (2/2, unresolved raw source); its corrected
valid import/context case is 2/2 and the implicit imported success
constant improves 0→2/2. Nine negative controls remained inert.
Measured checks and converter identities are in
`command-success-returns-proof.json`.
