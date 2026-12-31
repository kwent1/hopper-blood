# Java class writer in Blood

This is a bounded, typed implementation of the class-output portion of the
upstream Hopper's Java-to-Rust converter (`core/src/convert/classes/`). It is
not a general Java translator. The implementation itself is Blood 0.0.29; the
generated native mod code is Rust and uses the pinned Horizon Rust SDK.

## Implemented

* One non-generic, non-inheriting outer class per source file; deterministic
  module and Rust identifier names, typed primitive and selected game-value
  fields and method arguments. Emits Rust structs and impls, static functions,
  instance methods, static constants, default construction and one simple explicit constructor. The constructor instantiates supported fields with their original initializer or Java primitive default, then executes supported statements before returning the object. Explicit field access resolves correctly even when the constructor parameter has the same name. Unsupported or overloaded constructors do not generate a replacement default constructor.
* A whole-method writer for return, primitive and supported value declarations,
  assignment, increments, compound arithmetic, if/else, while, canonical
  increasing for loops, break and continue. The loop shape is rejected when
  changing loop bounds or the counter cannot be represented by the Rust range.
* Decimal literals, Java integer promotion, explicit numeric casts, checked
  narrow constants, binary precedence, signed/unsigned shifts, boolean logic,
  integer wrapping operations (including MIN/-1), selected integral Math
  operations, floating-point arithmetic and selected f64 Math operations.
  Wrapping arithmetic intentionally avoids debug/release Rust profile
  differences; f32 literal operands are tagged to avoid accidental f64
  evaluation. JVM exception semantics and exact float-format/Math rounding
  behavior are not approximated.
* Unicode strings are represented as non-null Rust strings. Value equality
  through `equals`, concatenation for supported scalar types, `isEmpty`, and
  UTF-16 code-unit `length`. String reference identity and floating-point
  string formatting are not translated.
* Fixed-point conversion of unambiguous, already-emitted static calls within
  the same class, including void call statements. Immutable instance calls are
  accepted only when the receiver dispatch is provably private or final, or
  the class is final. Unknown overloads make a call target ambiguous. A
  bounded cross-class fixed point accepts qualified static calls in the same
  package or through explicit public imports, only when the target method's
  output was actually emitted. Recursive or cyclic graphs are never seeded,
  class/module collisions are refused, private targets are blocked, and no
  wildcard cross-package resolution is guessed. Foreign qualifications are
  detected lexically (including whitespace/comments), so kept state is blocked
  rather than silently detached from external source references. Recursion,
  mutable instance receiver calls, overloads and virtual dispatch remain Java.
* Bounded private primitive and proven non-null String mutable static values,
  plus private static final lists of boxed integers or strings, using the upstream
  `super::Kept<T>` helper. The writer removes state whose field declaration,
  references, initializer, or dependent methods cannot be converted. Explicit
  external class references also disable kept values. Atomic Java concurrency
  behavior is not modeled. A retained list must have a known Java collection
  type import and be created as an empty ArrayList. Only size, isEmpty, contains,
  get and standalone add, set, insert, positional remove, clear are accepted.
  Every write argument is evaluated before entering the Kept change closure,
  including a read of the same retained list. This prevents self-deadlock and
  preserves argument evaluation order. Aliases, reassignment and nullable list
  elements are not modeled; unsupported field references remove dependent methods.
  Public mutable collections, arbitrary constructors, boxed object removal, and
  imported lookalike types are refused.
* The same known list types may be read-only method parameters, uniquely owned
  local empty ArrayLists, or independent returned Vec values. Foreach over
  a read-only or owned list emits copied integers or cloned immutable strings.
  Local list methods use the same argument-before-mutation rules, including
  repeated String use after list insertion. A borrowed list cannot be
  mutated or returned as an owned value, alias assignment is rejected, and
  modification of the active foreach source is refused. Calls may lend owned
  lists to previously proved read-only targets. This does not emulate arbitrary
  custom Java list implementations, external aliases, or nullable elements.
* Explicit Minecraft imports determine supported SDK value types: BlockPos,
  ChunkPos, Vec3, Direction, Identifier/ResourceLocation, Component. Game methods
  have small, known mappings to the real Horizon SDK, including coordinates,
  offset/subtraction/relative positioning, coordinate and squared/manhattan
  distance/radius, chunk positioning and fields, vector arithmetic/dot/distance/
  length/centers/value equality, direction normal/opposite/ordinal/equality,
  identifier parsing/parts/path replacement/equality, text literal/
  translation and styling/appending a newly constructed, unshared component.
  Unsupported imports, unknown coloring constants and shared Text mutation are
  left unconverted. Vec3 equality follows Java's canonicalized NaN and
  signed-zero comparison behavior. These mappings use the
  native SDK and assume valid identifiers, non-null strings/references and
  applicable non-null value inputs; they are not a replacement for game tests.

## Refusal behavior and bounds

An unsupported statement rejects the entire method; emitted sibling methods
retain a TODO for unavailable declarations. No runnable stub fills a gap. A
file with no meaningful complete method emits no class module. In that case,
the caller must not treat an empty classes list as successful conversion of
the Java class. Field dependencies, source collisions, input size, lexer
limits, expression nesting and output size are bounded. Overloaded/delegating constructors, constructors with unsupported reference defaults,
nested classes, records, enums, arrays, general generic collections, overload
resolution, object aliasing, exception handling, synchronized/volatile,
dynamic dispatch, unsafe code, arbitrary external calls, config graphs,
graphics and integration into game events are not full-parity in this slice.

The native generator must place emitted files in `src/classes/<module>.rs`,
declare the modules in `src/classes/mod.rs` and add `mod classes;` in the root.
When `Classes.keeps` is true, include the exact upstream
`core/src/convert/classes/kept.txt` helper in `src/classes/mod.rs`. Do not treat
class output alone as a complete mod: a source-only helper with no working
entry point does not make a playable artifact.

## Executable validation

From the Blood workspace root, with the official Blood 0.0.29 toolchain and a
populated package cache:

```sh
blood check converter --offline
blood test converter --offline
blood build converter.main -o hopper-converter --offline
python3 converter/classes_differential.py \
  --rust /path/to/upstream/hopper \
  --blood ./hopper-converter \
  --upstream /path/to/upstream/hopper-checkout \
  --rustc /path/to/rustc \
  --cargo /path/to/cargo \
  --sdk /path/to/pinned/horizon-checkout
```

The script passes the same Java source to both *actual* Hopper executables,
compiles both emitted Rust outputs and compares stdout, not simply canned
expected strings. It uses the original Kept helper and the actual Horizon
`horizon-mod-api` Cargo dependency for SDK cases. Omitting `--cargo` and
`--sdk` leaves SDK execution explicitly untested.

Observed result (Rust 1.101.0 / Blood 0.0.29, offline):
* 87 converter unit tests passed, including 58 new class cases; lint found no findings.
* 12/12 primitive/string/loop/Kept fixture executions matched.
* 10/10 SDK-value executions matched when compiled and run against the
  pinned Horizon SDK; 8/10 generated method bodies matched exactly.
* 5/5 unsupported-source fixtures were refused by both implementations.
* 6/6 supplemental constructor, explicit field shadowing, immutable dispatch
  and static void-call executions matched; 3 additional cases intentionally
  use stricter Blood refusal rules than upstream.
* 5/5 supplemental private retained state/list executions matched, including
  reading a list from an argument before its own update lock and a Unicode
  string. 11/11 supplemental game-value/style executions matched using the
  pinned official Horizon Rust SDK.
* 5/5 additional collection/text refusal cases were refused by Blood; two
  were also refused upstream, and three were deliberate stricter limits.
* 8/8 supplemental cross-class and owned-list executions matched.
* 5/5 supplemental official SDK executions matched, including signed-zero
  vector equality; seven new refusal fixtures passed (four shared, three
  deliberately stricter Blood). One independent distinct-NaN-payload fixture
  compiled and matched Java's canonicalized equality expectation, not
  upstream's raw-bit result.
* Overall 57/57 executed generated-Rust fixtures matched; 20 conservative
  refusal fixtures passed (11 shared upstream, 9 stricter Blood). One separate
  numeric edge test passed its expected Java behavior.

The supplemental differential is reproducible as follows (same executables):

```sh
python3 converter/classes_dispatch_differential.py \
  --rust /path/to/upstream/hopper \
  --blood ./hopper-converter \
  --upstream /path/to/upstream/hopper-checkout \
  --rustc /path/to/rustc
```

The result files `classes-differential-results.json` and
`classes-dispatch-differential-results.json` record the comparisons
and outputs. This is a native type/behavior check, not an in-game test, a
complete class converter, or proof that all third-party Java mods can run.

For the collection/state and expanded SDK differential:

```sh
python3 converter/classes_state_differential.py \
  --rust /path/to/upstream/hopper \
  --blood ./hopper-converter \
  --upstream /path/to/upstream/hopper-checkout \
  --rustc /path/to/rustc \
  --cargo /path/to/cargo \
  --sdk /path/to/pinned/horizon-checkout
```

The state differential result file is `classes-state-differential-results.json`.
The two executables emitted the compared code. The retained values were
executed with the original Hopper Kept helper and the game values were
compiled against and executed with the real pinned SDK, not substitutes.

For the cross-class, owned-list and remaining SDK differential:

```sh
python3 converter/classes_cross_differential.py \
  --rust /path/to/upstream/hopper \
  --blood ./hopper-converter \
  --upstream /path/to/upstream/hopper-checkout \
  --rustc /path/to/rustc \
  --cargo /path/to/cargo \
  --sdk /path/to/pinned/horizon-checkout
```

The result file is `classes-cross-differential-results.json`.
It verifies the native generated class graph by compilation and execution,
including all referenced modules. The Java numeric edge check is independently
asserted and does not inflate the matched upstream count.
