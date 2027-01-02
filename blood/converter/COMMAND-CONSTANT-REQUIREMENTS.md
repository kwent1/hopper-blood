# Exact always-true command requirements

Brigadier consults each node's `.requires(Predicate<S>)` while resolving
input and while suggesting completions. The original Hopper translator
preserves the predicate as a TODO comment but emits the active executor.
The pinned stock client registration APIs cannot represent arbitrary
Java predicates. Dropping an unresolved predicate can therefore expose
a command that Java hides, or expose a different argument fallback.

This narrow native rule proves the predicate unconditionally true before
eliding it. The target registration is still the ordinary exact usage
with its genuine parser-resolved invocation: on Horizon `Command::new`
has level zero (everyone), and on Sunrise the ordinary command uses
`Command::new(...).executes_client(...)`. The actual pinned declarations
are in `horizon-mod-vocab/src/command/types.rs` and
`sunrise-mod-vocab/src/command/types.rs`, respectively. The proof does
not substitute a numeric permission level for a Java source predicate.

## Admitted forms

- A same-owner primitive `static final boolean` field initialized by a
  literal is a Java compile-time constant. The whole lexical source must
  prove an unambiguous declaration and no colliding field, parameter,
  local, import, nested owner or assignment. Qualified access must
  denote the actual unshadowed owner type.
- A bounded pure boolean expression uses literals, proved fields,
  parentheses, `!`, `&&`, and `||`. Both operands must independently
  be closed constants, even if Java short-circuiting would hide a
  dynamic operand. Its result must be true.
- A private, final, static or final-owner method may be used via a
  same-owner method reference or a single lambda call forwarding the
  untouched source parameter. The method is an unambiguous declaration
  with the exact Fabric source type corresponding to the imported
  registration API; its body is only one pure successful boolean
  return. Arbitrary receivers, virtual dispatch, overloads, generic
  ambiguity, mutable reads, synchronization and observable side effects
  are excluded.
- Nested requirements and repeated builder requirements are admitted
  only when every newly considered predicate is proved true. Brigadier's
  repeated setter replaces the earlier predicate; when all predicates
  are closed and true, no availability or registration effect changes.
  A false or unknown earlier or later predicate remains unsupported
  rather than being discarded.

Every newly admitted case requires the real imported callback, trusted
builders, a proved lexical owner and a completely supported typed root.
A missing/unknown action or unsupported sibling rolls the whole
registration back to Java. Newly admitted predicate elision never uses
the approximate legacy split-whitespace matcher. Java Unicode escape
preprocessing before tokenization is outside this authority proof.
Uppercase roots still obey the existing Sunrise omission rule; Horizon
keeps the exact spelling. Existing direct single literal-true legacy
compatibility remains unchanged.

A false predicate is deliberately *not* implemented by simply removing
the affected usage: with a literal and an argument sibling, Brigadier
first selects the matching literal node, then checks its availability.
Removing the denied literal can expose the competing argument handler.
The actual JDK negative proof includes this case. Arbitrary predicates
(including false, dynamic permission checks, stateful source callbacks,
or general captures) remain explicit TODO.

## Evidence

The source fixtures derive from actual original Rust converter captures
173/174/175, which omitted static imports and declarations. The raw
reports must remain exactly unchanged from the previous native converter;
the proof makes separate compilable corrections with actual imports and
declarations. The additional valid fixtures exercise field authority,
constant expression folding, private/static references, source forwarding,
typed numeric arguments, nested requirements, repeated predicates and
completion. The original active snippets are compared only on valid
always-true input controls; their predicate TODO is not full parity.

Run `command_constant_requirements_proof.py --help` for the portable
proof using the official Brigadier JDK, previous/final Blood backend and
CLI, original Rust converter, executable generated Rust recording hosts,
and both pinned SDKs. It checks execution and feedback order, actual
Brigadier availability/completion, an unavailable literal reserving its
branch, and exact whole-root typed invocation. The recording Fabric
source and Text objects are doubles. Independent actual SDK command
parser execution remains unverified (the Wave15 build-resource blocker
still applies); live game/Fabric execution and whole-mod packaging are
not claimed.

Final integrated converter SHA-256
`1b69526097f4b96c190a0fc0e2f7e14a5f267f74ccbe467a2428a0cd91011a41`
and CLI SHA-256
`ffcc43d04b1e24558eecebbf589785ed7af8a84b6eb5c40452e9e61dc7635a78`
passed the complete portable proof. Nine valid fixture families convert
37/37 statements on both targets (previous native 0). The 18
previous/current CLI/backend projection checks agree exactly on counts
and Horizon hooks. Actual official Brigadier executed 48 input queries
on the positive fixture families (including deliberate invalid-input
controls and uppercase family), seven negative-guard queries, and five
completion queries; the denied `mix hidden` literal correctly blocks
the competing word branch while `mix other` succeeds. Generated Rust
passed 50 Horizon and 46 Sunrise recording checks, plus four explicit
uppercase Sunrise absence controls. Thirteen valid original generated
Rust runtime checks match Java on the always-true subset. Twenty fixture
modules typechecked against the pinned SDK APIs (10 each). All 23
negative source guards were inert. Raw captures 173/174/175 remain
exactly 0/1, 0/1, 0/1 as before (unresolved source); corrected valid
counterparts improve to 3/3, 3/3, 5/5. Six focused Blood VM test groups
passed. See `command-constant-requirements-proof.json`.
