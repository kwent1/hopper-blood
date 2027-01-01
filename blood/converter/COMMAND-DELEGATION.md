# Typed command delegation

The existing direct same-owner command wrappers and direct method references
remain unchanged. Actual captured original command inputs 169 and 170 use an
unresolved raw `CommandContext`, undeclared builder and wrong/missing Text
type. They are deliberately still inert. Their exact-import,
`CommandContext<FabricClientCommandSource>`, nonvirtual method derivatives
continue to emit the same original compatible projection.

The new typed invocation projection handles the next genuine family: a
Brigadier executor that forwards its exact command context through a
bounded graph of Java helper methods, rather than a single leaf. An
expression lambda, explicit-return block, local exact context alias, or
same-owner method reference can enter the graph. A method can execute
bounded rich typed scalar/String local expressions and ordered feedback,
including a helper invocation whose independently proved success result is
ignored, then delegate its final success to another helper. Conditional
ignored-result calls use the existing closed scalar condition evaluator.
A called method begins a new lexical scope, so equal caller/callee source
names do not share locals or capture unrelated variables. The helper's final
success is not a Rust hook return when the caller intentionally ignores it;
subsequent Java feedback/effects keep their original order.

Every recursively selected helper must be an exact same-owner unique
method with one source-authorized
`CommandContext<FabricClientCommandSource>`, nonvirtual dispatch,
no receiver evaluation/rebind, and a complete supported int-returning body.
The only proved result is Java `1` or the exact imported actual
Brigadier `Command.SINGLE_SUCCESS`. The total expanded statements and
call depth are bounded; cycles, unknown returns, overloads, virtual
methods, synchronization, arbitrary context substitutions, escaped locals,
wrong imports, uncertain arithmetic and side effects are refused.
Context aliases cannot be reassigned. Methods outside the graph are not
translated simply because they have the same method name.

This extension is **typed-only**. Horizon routes on its actual resolved
client invocation; Sunrise uses its actual typed closure. If a root cannot
establish complete typed sibling dispatch, the new helper arm cannot
downgrade to the raw matcher. Any independently safe existing legacy
literal can remain according to the existing disjoint-route policy. The
pinned Sunrise SDK does not accept uppercase literal names, so the entire
affected Sunrise root is retained as TODO, while the actual Horizon usage
remains available. General dynamic `.requires`, arbitrary command result
values, unknown overloaded/virtual methods, cross-owner helpers and
unproved Brigadier parsing/registration remain explicit gaps.

Portable proof: `command_delegation_proof.py --help`; receipt
`command-delegation-proof.json` records actual official Brigadier JDK
parser/action execution with recording Fabric source/Text objects,
original and native emitted Rust comparison, and both pinned SDK source
checks. This does not claim a game launch, actual Fabric loader or
Horizon/Sunrise runtime dispatcher execution, or package admission.

A structural preflight admits an additional context-forwarding call outside
the registration, or a compound callback that contains a candidate
same-owner int method call. This avoids re-running expensive recursive proof
on every previously refused simple command wrapper. The preflight is an
optimization only: it does not authorize a method. Actual owner resolution,
import/argument proof and complete body verification remain mandatory.
The existing invalid-helper regression and new delegation tests pass the
default VM timeout; the graph does not retry unresolved one-level handlers
without a new delegation shape.

## Verified checkpoint

The eight new supported roots emit **95/95 expanded statements**, previously
0/8 (one unresolved registration per fixture). A separate uppercase root
emits 9/9 for Horizon and is wholly inert for Sunrise. The two corrected
legacy capture projections remain exactly the same as the prior Blood and
original Hopper output (4/4 each); their raw untyped captures remain inert.

Actual official Brigadier executes 109 source queries. The emitted native
Rust recording proof passes 125 Horizon and 119 Sunrise checks, plus six
explicit Sunrise uppercase-root omission checks. Nineteen original
source-supported valid runtime cases match their JDK feedback, including
the nested original method calls, typed integer argument chain, conditional
ignored-result calls (nonoverflow inputs), and mixed literal/argument
registration. The new typed route also independently reproduces Java
i32 wrapping at the overflow boundaries; original i64 arithmetic is not
misrepresented as equivalent there. Twenty negative/disjoint-routing guards
and two raw invalid-capture controls passed. Both pinned actual SDKs
typechecked eleven fixture modules each (22 total). The final isolated
command VM filter passed 35/35 at the default per-case timeout, including
all six new test groups.
