# Java class writer in Blood

This is a bounded, typed implementation of the class-output portion of the
upstream Hopper's Java-to-Rust converter (`core/src/convert/classes/`). It is
not a general Java translator. The implementation itself is Blood 0.0.29; the
generated native mod code is Rust and uses the pinned Horizon Rust SDK.

## Implemented

* One non-generic, non-inheriting outer class or immutable top-level record per source file; deterministic
  module and Rust identifier names, typed primitive and selected game-value
  fields and method arguments. Emits Rust structs and impls, static functions,
  instance methods, static constants, default construction and one simple
  explicit constructor. The constructor instantiates supported fields with
  their original initializer or Java primitive default, then executes
  supported statements before returning the object. Explicit field access
  resolves correctly even when the constructor parameter has the same name.
  Blank final known immutable reference fields (for example String,
  Identifier, BlockPos, Vec3) are accepted only when a leading direct
  assignment prefix proves every missing field. The declaration initializers
  run first, then the original constructor assignment order in typed
  temporaries, then Self is made. No null/default reference is fabricated.
  Unsupported or overloaded constructors do not generate a replacement
  default constructor.
* Top-level records with supported scalar or immutable game-value components
  get an explicit canonical constructor and accessors. Explicit accessor
  overrides use the whole-method converter; an unavailable override is never
  replaced by a raw field getter. Compact/explicit record constructors,
  mutable record component types and nested records remain unsupported.
  A final immutable class or supported record may use its own object type in
  read-only borrowed parameters, freshly constructed locals, owned return
  values and exact immutable receiver method chains.
* Cross-source immutable user-defined values use distinct typed source slots.
  Same-package names and explicit public imports resolve exact qualified
  identities; a same-shaped different record cannot satisfy a parameter or
  constructor slot. The generated Rust aliases point to the actual emitted
  class modules. Constructors, direct visible final fields, implicit record
  accessors, and already-emitted immutable instance methods are accepted only
  after the target class has an actual usable constructor and all immutable
  fields proved. Multiple different foreign record types can occur in one
  caller. A slot referring back to the current class is normalized to Self
  only on exact identity. A foreign final immutable field may be initialized
  directly or by an explicit leading constructor assignment; an immutable
  record component or final field stores a cloned, proven immutable value
  when its input is borrowed. This supports nested acyclic value layouts,
  while arbitrary reference/object identity, borrowed-object returns,
  existing-local aliases, recursive layouts, mutable foreign objects,
  inherited/virtual dispatch and inaccessible fields/constructors are refused.
  Immutable value cloning does not preserve Java object identity. Public
  foreign class/method/constructor/field accessibility is checked, not inferred.
* A whole-method writer for return, primitive and supported value declarations,
  assignment, increments, compound arithmetic, if/else, while, break and
  continue. The [counted-loop rule](class_counted_loops.blood) emits a Rust range
  for invariant ascending integer bounds. A changing local bound or a changed
  counter uses a scoped `while` that retests the bound. It also admits descending
  and inclusive comparisons with their matching unit update. A targeted
  `continue` executes the update; a nested loop, `break` or `return` does not
  execute that outer update. Field/call bounds, non-unit updates and labelled
  jumps are outside this rule.
* The [class String rule](class_string_values.blood) handles typed `contains`,
  one-argument `startsWith` and `endsWith`, `concat`, `toString`, Java's
  U+0020-and-below `trim`, and checked `repeat` on ordinary UTF-8-representable
  Java strings. Literal nonempty String replacement is supported. Empty or
  dynamic replacement targets are refused by this portable rule: Java's empty
  target matches between UTF-16 code units even inside a supplementary character.
  Default-locale case conversion is not inferred.
* Typed Java `switch` value expressions with single-expression arrow arms:
  integral byte/short/int or proven non-null String selectors, decimal case
  literals (including negative values), literal String alternatives, and one
  explicit default. It emits a Rust `match`, evaluates the selector once,
  preserves selected-arm evaluation and the scalar type of every arm, and
  rejects duplicate/out-of-range labels. Mixed numeric result types, null
  labels, patterns, guards, colon groups, fallthrough and block `yield`
  remain explicit whole-method refusals. This is a subset of the original
  class switch writer, not full Java switch coverage. The [native
  differential](classes-switch-differential-results.json) compiled and
  ran both original and Blood-emitted Rust for seven cases (25 scalar
  observations), including UTF-8 case text, f32 bits and exactly-once
  selector/lazy arm evaluation; seven unsupported cases remained unported.
* Class-level `switch` statements with arrow arms use the same bounded
  selector and literal-label rules. A single typed effect or a supported
  braced body is emitted as a Rust match arm. Existing assignment, list/map/
  array mutation, known method call, and return analysis preserve local scope
  and the receiver's mutation requirements. An absent default is a no-op
  wildcard; all-return analysis requires an explicit default and every arm
  returning. Nested switches are admitted, but in arrow arms every `break`,
  `continue`, `yield`, unknown side effect, and non-effect expression remains
  a whole-method refusal. The same differential compiled and executed
  seven additional statement fixtures with 21 exact observations, including
  mutable instance fields, a reassigned owned String selector, nested switches
  and exactly-once selector/selected-call side effects.
* Colon-style statement groups share the same literal selector and label
  rules, including stacked empty labels, a default co-label, and a final
  empty group. A group must finish with an unconditional, unlabeled
  switch-local `break;` or a proven return, except for the final group
  which may reach the switch end. A terminal `break;` is consumed rather
  than incorrectly targeting a surrounding Rust loop. Locals are permitted
  in a sole explicit Java block; unbraced local declarations could have
  switch-wide scope, so are refused. Actual cross-group fallthrough,
  mixed arrow/colon styles, conditional, nested, or labelled jumps,
  and `continue`/`yield` remain refusals. The [combined differential](classes-switch-differential-results.json) now contains 22 executable
  fixtures, all matched against original Hopper output (71 independent
  scalar observations, 25 from the new colon fixtures), and 23 safe
  whole-method refusals. The loop fixture explicitly verifies that a
  switch-local break does not exit the enclosing loop. This does not
  claim general Java switch parity.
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
  wildcard cross-package resolution is guessed. Object-valued signatures are
  published only with exact source slots and actual immutable-value proof.
  Foreign qualifications are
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
* One-dimensional primitive arrays (byte, short, int, long, float, double,
  boolean) support literal/explicit-size initialization, owned local values,
  read-only borrowed parameters, checked fixed-length indexing, foreach,
  assignment, compound arithmetic and increments. A private static final
  primitive array may use Kept when its complete use proof is available;
  index/old value/RHS are evaluated before the write lock. Negative sizes and
  indices explicitly panic before allocation or access rather than using an
  unchecked signed-to-usize cast. Object arrays, null elements,
  multidimensional arrays, mutable input aliases and retained array
  reassignment are not modeled.
* Known Java Map/HashMap imports resolve Map<String,Integer> and
  Map<String,String>. Empty HashMap construction, owned local maps, read-only
  parameters, private static final retained maps, put/remove/clear,
  size/isEmpty/containsKey, integer get/unboxing and getOrDefault are supported.
  getOrDefault evaluates the fallback eagerly, and map mutations evaluate
  all arguments before acquiring Kept's lock. Nullable String lookup returns
  Option<String> rather than inventing a value. Map iteration, arbitrary
  generic keys/values, null entries and mutable borrowed aliases are refused.
* Explicit nullable String parameters use the original Rust parameter type
  &Option<String>; direct null return or null ternary yields Option<String>.
  The writer supports exact null comparisons, guarded String dereference,
  short-circuit conditions, nullable local assignment and simple guarded
  ternaries such as a String-valued map lookup followed by a null fallback.
  It does not infer arbitrary nullable return flow, nullable fields/boxed
  primitives, general Java reference identity, nullable concatenation or a
  nullable-to-nonnull call simply because an unrelated condition was present.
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
nested classes and records, compact/explicit record constructors, enums,
object/multidimensional arrays, general generic collections, arbitrary mutable/recursive user-defined
foreign object values or fields, static retained foreign object fields, overload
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
* 135 converter unit tests passed, including 106 new class cases; lint found no findings.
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
* 6/6 supplemental record and immutable user-object executions matched,
  including primitive/String canonical accessors, explicit accessor override,
  own-object method chains, and direct reference initializer order.
* 5/5 supplemental real SDK immutable field/record executions matched,
  including Identifier, BlockPos and Vec3.
* 6/6 new record/constructor/alias refusal cases passed (four shared upstream,
  two deliberately stricter Blood).
* 9/9 supplemental cross-source immutable object graph executions matched,
  including public imports, nested record/final fields, multiple distinct
  object slots, foreign static factories, current Self slot adaptation, and
  direct visible field resolution.
* 3/3 supplemental official SDK foreign object graph executions matched
  (nested BlockPos records, Identifier and Vec3). Eight additional refusal
  cases passed (five shared upstream, three deliberately stricter Blood).
* 19/19 supplemental arrays, maps and explicit nullable String executions
  matched (including retained self-reads, Unicode and missing map values).
* 2/2 supplemental real SDK container/value executions matched. Ten new
  refusal fixtures passed (eight shared upstream, two stricter Blood).
  An independent negative-length/index execution confirmed checked failure
  before allocation/access; the upstream unchecked negative length was not run.
* Overall 101/101 executed generated-Rust fixtures matched, of which 36
  compiled and executed against the pinned official Horizon SDK. 44
  conservative refusal fixtures passed (28 shared upstream, 16 stricter Blood).
  Two independent edge fixtures passed: canonicalized NaN equality and checked
  negative array size/index.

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

For the immutable user-object/record and reference-field constructor differential:

```sh
python3 converter/classes_records_differential.py \
  --rust /path/to/upstream/hopper \
  --blood ./hopper-converter \
  --upstream /path/to/upstream/hopper-checkout \
  --rustc /path/to/rustc \
  --cargo /path/to/cargo \
  --sdk /path/to/pinned/horizon-checkout
```

See `classes-records-differential-results.json` for the actual executable
outputs and refusals. All comparisons compile emitted Rust. Types that rely on
the SDK are checked against the pinned Horizon Rust crate, not substitutes.

For the cross-source immutable user-object graph differential:

```sh
python3 converter/classes_foreign_differential.py \
  --rust /path/to/upstream/hopper \
  --blood ./hopper-converter \
  --upstream /path/to/upstream/hopper-checkout \
  --rustc /path/to/rustc \
  --cargo /path/to/cargo \
  --sdk /path/to/pinned/horizon-checkout
```

See `classes-foreign-differential-results.json`.
Every matched fixture runs both converters, compiles all emitted class modules,
then compares runtime values. The source graph is bounded to 256 identified
classes, 16 fixed-point passes and the existing input/output limits. Unresolved
foreign constructor or field graphs are not completed with dummy values.
Same simple names with colliding Rust modules are refused as a whole instead
of resolving by file visitation order. No fixture certifies in-game loading.

For the bounded primitive-array, HashMap and explicit nullable String differential:

```sh
python3 converter/classes_containers_differential.py \
  --rust /path/to/upstream/hopper \
  --blood ./hopper-converter \
  --upstream /path/to/upstream/hopper-checkout \
  --rustc /path/to/rustc \
  --cargo /path/to/cargo \
  --sdk /path/to/pinned/horizon-checkout
```

See `classes-containers-differential-results.json` for matched values,
shared/stricter refusals, and the independently checked negative-size/index
case. The complete function-level evidence map is described in
`CLASSES-EVIDENCE.md` and its JSON/TSV companions. No individual
bounded helper row implies complete upstream function parity.

### Multi-file String and counted-loop checkpoint

The [runtime differential](classes-strings-loops-differential-results.json)
runs the actual Rust CLI and native Blood converter on the same two-file
projects. Eight methods that the previous fork (`4162e3b`) omitted now emit;
their 33 observations match **original Java 21**, the original Rust converter's
compiled output, and Blood's compiled output. The first loop body is the
upstream class test's changing-bound/continue case. Seven unsafe or outside-rule
inputs remain explicit refusals, and a negative repeat count still fails even
for an empty string. For each of the same eight singleton inputs the previous
canonical native class output, including counters, stays unchanged. Reproduce
with [classes_strings_loops_differential.py](classes_strings_loops_differential.py);
use `--previous` to supply the earlier native converter.

A separate [named native-writer audit](classes-native-named-differential-results.json)
checks the preexisting AST methods `cw_color` and `cw_formatted`, not a new
portable implementation. The real original and Blood-generated class modules
are byte-identical for these two fixtures. The compiled Rust outputs agree on
11 packed-color observations; four literal-format observations also agree with
Java 21 using the root locale. A lookalike ARGB import and unsupported float
precision remain unconverted by the tested Blood route. This is not evidence
of game execution or every locale and format.

### Portable static color and formatting rules

The shared class writer now admits the original ARGB calculation subset
in multi-file helpers through `class_static_values.blood`: the three-/four-
channel color forms, packed alpha color, white/black/opaque and individual
alpha/red/green/blue extracts. The exact Mojang ARGB import and typed scalar
arguments are required; lookalikes, conflicting imports, declared competing
types and unresolved/wider numeric arguments are not inferred. The f32
alpha route preserves the float intermediate.

The same module admits literal `String.format` using the original Hopper
locale-neutral subset: `%s` for non-null strings, integral or boolean values,
`%d` for integral values, optional single-digit zero-padded widths from
`%01d` to `%09d`, and `%%`. Rust brace escaping is independent of Java
format delimiters. Numeric formatting is compared using Java's root locale,
not claimed for differing default locales; explicit locale arguments,
runtime format strings, precision/other flags, nullables and mismatched or
malformed directives are refused. These rules are not a generic Java
Formatter implementation. Same-name project declarations, ambiguous imports
and local/field names prevent static-provider guessing. The previous
single-file native AST path remains the canonical choice where it already
emitted a complete class.

The [two-file executable differential](classes-static-multifile-differential-results.json)
covers 21 public methods including dependent calls from a second source file,
versus zero emitted methods in those two projects on the preceding native
class backend. All 23 runtime observations match the original Hopper CLI's
compiled Rust and the native Blood converter's compiled Rust. JVM observations
also match: formatting executes Java 21's real formatter with the root locale,
while color uses an independently authored Java bit/f32 arithmetic model of
the original converter's scalar contract (not the Minecraft runtime API).
Both previously working singleton class results remain unchanged. Nineteen
unsupported or shadowed inputs retain explicit refusals in the final native backend. The reproducible
driver is [classes_static_multifile_differential.py](classes_static_multifile_differential.py).

The 19 refusals include four unsupported shadow declaration shapes (generic
fields named ARGB/String, array fields and compound fields) so they do not
slip through when the class parser cannot record their bindings.

### Scoped inherited Minecraft screen helpers

The original `Writer::inherited` recognizes exactly the whole-window Minecraft
`Screen` and raw `AbstractContainerScreen` imports, not arbitrary widgets.
The portable [screen class rule](class_screen_inherited.blood) follows a
unique, local constructor-only ancestor chain (at most 16 links) to those
exact roots. It resolves `width`/`height` and explicit `this` forms, inherited
`font.width(String)`/`font.lineHeight`, and
`minecraft.getWindow().getGuiScaledWidth()/getGuiScaledHeight()` using the
same borrowed `Graphics` adapter passed as a proved `GuiGraphicsExtractor`
argument. Supported drawing effects are fill and text/centered text using
the inherited font. Every draw argument is evaluated before the mutable
adapter call. The original font line-height rule is retained (nine units).
It does **not** infer a Screen instance, widget-relative dimensions, Java
object identity, lifecycle hooks, generic screen roots, or constructor
execution.

The rule deliberately excludes fields, ambiguous/shadowed types or imports,
cycles, competing module names, inherited writes, static/no-context helpers
and escaped/rebound Graphics. Invalid or unsupported helper methods remain
TODO, as does each source constructor. Only original-adapter-backed class
source is emitted with `classes.draws`; this is not a finished screen or mod.

The [executable differential](classes-screen-inherited-differential-results.json)
uses the actual original Hopper CLI, native Blood backend, and exact pinned
Graphics adapters. Three source projects now emit nine helper methods where
the prior native backend emitted none: direct Screen, an imported local
ancestor, and raw AbstractContainerScreen. Six scalar observations per target
and all recorded rendering traces match the original generated Rust on both
SDK adapter doubles. Original and Blood class modules also typecheck against
both actual SDK crates. For the container's zero-alpha text (color 7), the Horizon
adapter emits no draw, consistently with original Hopper; Sunrise records
the text. Sixteen out-of-scope and shadow/cycle fixtures are refused. This is
source/runtime-oracle evidence, not actual gameplay or package admission.
See [the reproducer](classes_screen_inherited_differential.py).

The scoped Screen writer additionally accepts the original converter's
source-proved, exactly shaped `@Override public void extractRenderState(...)`
helper with a GuiGraphicsExtractor and two integer coordinates plus float
tick parameter. The Java annotation is compile-time metadata here, not an
inferred Rust lifecycle registration. An unresolved annotation, other
override signature or a super-lifecycle call remains unsupported. The
original class constructor writer itself refuses `super(...)`; the Screen
constructor therefore remains an explicit TODO. The actual native SDK
screen render event type is used only in the source-level proof wrapper,
not as a substitute for constructing or registering the Java Screen.
The helper reuses the typed explicit Graphics receiver resolver and keeps
its previous parameter name. See the [both-target receiver proof](class-graphics-receiver-differential-results.json).

### Direct nested classes and explicitly imported nested records

The native class assembly now reuses the typed lexical writer through
[class_nested_projection.blood](class_nested_projection.blood) for one
AST-identified direct static nested class or record at a time. It preserves
the actual declaration and package/import prefix, preserves existing
enum/record module bytes and class paths, and never guesses an enclosing
instance, arbitrary Java inherited field, or same-name type identity.
The class-only route is excluded from active hook projects so it cannot
preempt their existing semantic class/receiver proof. Static or wildcard
imports, non-static inner classes, arbitrary superclass relationships and
same-name/collision paths remain refused by this scope.

The existing AST record writer remains authoritative for ordinary records.
The new record fallback is confined to fully closed integer-component
self-construction methods whose arguments are typed own or same-record
parameter components (or scalar parameters) and bounded arithmetic. It
refuses unsupported constructors, literals/constant overflow, division,
unknown member calls, and partial records, preserving the earlier strict
record boundary.

The original mixed nested-class capture now gains the original Point's
immutable `plus` and Counter's mutable integer `add` while retaining the
already proved Side enum. The unresolved ItemStack field and method using
it remain explicit TODOs, even with the legitimate Minecraft import. The
outer enum foreach consumer remains unsupported in this new slice.

A public nested immutable record under a public top-level owner can also
be imported by the other source's exact qualified Java name, e.g.
`import demo.Demo.Point`. Its actual emitted constructor, immutable
methods and accessors become distinct proven foreign slots in the lexical
writer. A linked caller is admitted only when its import resolves to that
already emitted class and its new Rust module does not replace any prior
module. Cross-package package-private owners/classes, wildcard or conflicting
imports, mutable foreign receivers and unresolved outer identity remain
refused. This adds the genuine original constructor/member/field chain
without fabricating a top-level Java class of the nested type.

The [integrated differential receipt](classes-nested-projection-differential-results.json)
records the original mixed-class capture improving from one to three methods,
the previously missing explicitly imported nested-record caller improving from
zero to five methods, both JVM/original-output/Blood-output runtime traces,
five visibility/import refusals, and exact native folder/FFI module agreement.
The [69 original class capture replay](classes-nested-projection-original-regression-results.json)
retained all previously emitted public methods and exact module lists:
68 class results byte-for-byte unchanged and one improved, with overall native
reported methods increasing from 100 to 102 (three exact original module lists
unchanged).


### Source-keyed nested enum consumers

The native [enum consumer](../java-ast/enum_consumers.blood) adds a separate
typed AST route for static methods consuming already-emitted direct nested
enums and integer-component records. It resolves the actual original class
identity and introduces only proven emitted provider imports; existing
record/enum/module bytes are never replaced. Public external types require an
exact single-type import and public enclosing class, and external Java
members must be public. Same-file nestmate reads obey the declared enum
and record structure.

The original mixed Demo.Side class fixture now also emits the outer
Demo.all method, iterating the actual declared enum values in their
declaration order and accumulating scalar fields. Distinct enum variants
can also participate in exhaustive arrow switches, zero-argument proved
enum methods, and immutable integer-record construction/accessor reads
in a separate explicitly importing source. Integer scalar arithmetic
uses wrapping Rust operations to retain Java behavior at the integer
bounds. The route is intentionally bounded: no mutable enum/record
receiver, unknown members, unproved aliases, wildcard/duplicate imports,
custom record constructors/accessors, unproved switch labels, missing
variants, instance state, or unsupported statements are guessed.

The [differential proof driver](enum_consumer_differential.py) replays the
actual original capture plus an equivalent two-file Java project through
the original Rust converter and Blood, then compiles and runs both Rust
outputs and the Java source. The two-file fixture exercises both exhaustive
enum arms, real enum member calls and same-source values iteration with
integer limits; the raw original fixture keeps its explicitly unsupported
ItemStack operations as TODOs. This is a scalar class proof, not game or
arbitrary Java integration.

The [integrated differential receipt](enum-consumer-differential-results.json)
records all eleven matching runtime traces (including both signed integer
bounds), eighteen refusal variants and identical native folder/backend
class output. The [69 original class replay](enum-consumer-original-regression-results.json)
retains every prior exact module and public method, with one improved
capture and 102 to 103 reported methods.


### Unique fresh MutableComponent locals in class methods

The [owned class Text rule](class_owned_text.blood) now ports the original
class fixture that creates a fresh MutableComponent, conditionally appends,
and returns it. This is separate from the listener-owned Text route.
The exact imported Mojang MutableComponent and Component identities,
an independently fresh literal/empty factory, every source occurrence of
the local, bounded standalone append/style chains, and one direct final
return are checked before the lexical class writer grants exclusive local
ownership. The already typed class value and style writers render each
operation, using the SDK's consuming append and an explicit reassignment;
returning the unique owner moves the value instead of cloning a mutable
reference. Imported-name/declared-type shadowing, shared arguments,
parameters, aliases, reassignments, unknown styles, derived-copy calls,
and other escapes remain refused.

The actual captured original class emits children.push and is correct for
this proven case. The [differential driver](class_owned_text_differential.py)
also checks a valid instance constructor and field-dependent branch using
sequential append, against the actual original converter's generated
Rust. A chained local style+append variant is an explicit extension: the
original converter leaves render as a TODO and Blood's output is checked
against Java source semantics separately, not called original parity for
that previously refused case. The Java recording adapter models only
the real imported Text calls used here and the independent Rust recording
model executes the unmodified generated methods. Both pinned Horizon and
Sunrise SDKs typecheck those actual generated methods. This does not claim
game integration or shared mutable Text support.

The [integrated differential receipt](class-owned-text-differential-results.json)
records 17 matching Java/original-Rust/Blood observations, 12 additional
Java/Blood style-chain observations, thirteen explicit refusal variants,
exact generated method typechecking on both pinned SDKs, and all three
native folder outputs equal to the app backend. The
[69 original class capture replay](class-owned-text-original-regression-results.json)
checks retention of all earlier public methods and exact module lists.

The [source-resolved key class helper route](KEY-CLASS-HELPERS.md) covers
class methods called from a tick listener with verified KeyMapping/client
arguments, the exact registered key identity, and closed source-scoped
delegation. It is separate from the general immutable class module writer.


### Source-declared scalar overload families

The [scalar overload rule](class_overloads.blood) replaces blanket
overload refusal only for bounded, fully source-known primitive
signatures. Static families and statically dispatched private/final
instance families receive the original source-order Rust names
(first unchanged, then suffixes 2, 3, and so on). Constructors,
mixed static/instance families, unresolved signatures, virtual instance
receivers, shared/reference signatures and normalized or generated
method/field-name collisions remain refused.

A call is resolved against the **complete declared family before checking
which methods actually emitted**. One arity match permits primitive
widening only; several arity matches require a unique exact argument-type
signature, as in the original Writer::pick. Method invocation cannot
borrow assignment-context integer-literal narrowing. The selected body
must itself be ready. A failed but known sibling never redirects a call
to a different ready Rust method. External class metadata carries the
whole declared scalar family even when a member is unavailable; source
identity, visibility and the actual emitted selected target are still
required. Mixed visibility outside the source owner remains refused.

The original overdeep calls-in-calls capture (60 nested calls) keeps
its f method as a TODO while retaining the two independent original
overload declarations g and g_2. Separately valid small Java fixtures
exercise exact int/float calls, unique-arity widening, final instance
constructor/field calls, explicit public cross-file imports, and
signature-known unsupported siblings. The [differential driver](class_overloads_differential.py)
compares actual original and Blood-generated standalone Rust runtime
with JVM observations, including signed integer limits, NaN, signed zero
and infinities. It neither reconstructs missing bodies nor claims general
Java overload or gameplay support.

The [integrated differential receipt](class-overloads-differential-results.json)
records 220 matching runtime observations across six source projects,
retention of every prior emitted function's bytes, ten explicit refusal
variants (including the reproduced unresolved suffix collision), and
identical native folder/app class output. The
[69 original class capture regression](class-overloads-original-regression-results.json)
checks that earlier methods and exact modules are retained.

### Scalar and String callback helper frames

A separate source-resolved callback path now supports bounded void methods owned
by the exact lexical class (private/final or closed package-local instance,
or static), and explicitly imported public static helpers with inert class
initialization. It plans the declaration before reading caller values; arguments
are evaluated once, left-to-right, into fresh typed frame bindings. Parameter
mutation and helper return stay scoped to the frame. Scalar literals,
lexically declared callback locals, non-null String values and exact registered
key boolean operations are admitted; the helper body accepts typed local
parameter mutation, scalar/explicit Minecraft player guards, direct
Component.literal chat and helper-local return. String references are copied
as values; Java String identity, null, arbitrary object references, state writes,
recursive/ambiguous/virtual calls, shadowed APIs and unsupported initializers
remain explicit Java TODOs. Class and import identity are checked against the
provided source project; no new host API is fabricated.

See scalar-callback-helpers-differential-results.json and
scalar-callback-helpers-original-class-regression-results.json. Original raw
missing-import/undeclared-name captures stay unchanged; independently valid
corrected sources are evaluated against original Rust only where the entire
original hook converts, and otherwise against the JVM as an explicitly labeled
native extension. The pinned target SDK typechecks are not in-game playtests.

### Bounded acyclic callback helper graphs

The scalar callback frame path now resolves whole helper calls inside supported
helper blocks and if/else branches. Each edge carries its original file index,
source call span, exact lexical owner and target declaration. The active method
identity stack rejects direct, mutual and conditionally hidden cycles; depth,
expanded edges and emitted statements are bounded. An imported static target
must still have an exact named import, public method and inert class
initialization. An instance target must retain the closed nonvirtual owner
proof. A formal client/name binding, generic or array local receiver, or
nested/anonymous class boundary cannot be substituted with a top-level class.

The child receives only its own declared scalar/String values and exact
forwarded client role. Its argument evaluation order, parameter mutations and
helper-local early returns are independent of the parent. Hierarchical
source-span labels and argument names keep repeated or diamond-shaped call
paths separate. The folder CLI's canonical sorted file order yields stable
output; a differently ordered direct app input can change source-index labels
without changing runtime behavior (verified for the three-file branch graph).
Existing one-level frame output is unchanged; client-only
root methods additionally require an actual nonempty child graph. Both
branches are checked before emitting a root, even if one condition is false.
Unknown, recursive, virtual, dynamically evaluated receiver, object-state,
and unsupported statement families remain explicit Java TODOs.

See scalar-callback-graph-differential-results.json and
scalar-callback-graph-original-class-regression-results.json for the raw
original source capture 145, its independently valid acyclic derivative,
exact JVM/original Rust/target proofs, prior frame/guard preservation, and
bounded-refusal cases. Pinned SDK typechecks do not constitute live gameplay.

### Fixed-arity callback helper overload families

Callback helper dispatch now has a narrow original-compatible overload lane.
The established unique-name resolver remains first. Otherwise a complete
same-name source declaration family must have plain, fixed-arity signatures,
no invalid reserved/duplicate formal names, no duplicate normalized signature,
and exactly one candidate taking the actual number of arguments. The chosen
method must be void and must independently pass the existing owner, visibility,
receiver, exact type/import, argument frame, initialization and body proof.
Other fixed-arity siblings are not executed; recognized nonvoid siblings can
contribute their declarations without changing the selected call.

This is the original Own::method arity criterion rather than speculative Java
overload selection. The new lexical frame refuses same-arity ambiguity,
generic/varargs/array/annotation, native/throws or otherwise unresolved
sibling signatures, virtual dispatch and unsafe argument/receiver cases.
An already-established semantic graph may have admitted a particular fixed
call despite an unsupported sibling; its prior report is retained unchanged,
not counted as a new lexical admission or a new native refusal. Existing
leaf and nested graph frames are preserved. A client-only leaf with an actual
proved overload family now uses the same scoped frame even without a key
registration.

The new lexical frames are marked only at a proved arity root. This lets the
existing production AST-owned or direct semantic graph retain its complete
previous output for an entirely marked fallback block, under its unchanged
full source, hook-identity, key, state and gap checks. A marker never grants
replacement of mixed previously executable lines. Previously complete routes exercised here retain their exact hook/class bytes
and counts while newly supported source falls through to the verified frame
when the previous graph refuses.

See callback-arity-overloads-differential-results.json and
callback-arity-overloads-original-class-regression-results.json for actual
original capture 125, its proper-import valid derivative, neighboring
ambiguous/varargs/virtual/private controls, exact JVM/original Rust/target
proofs and prior callback graph/frame regression. Pinned SDK typechecks do
not constitute live gameplay.

### Exact formal identities and hygienic helper frames

A helper's formal argument identity is its exact Java source spelling, not
the suggested Rust variable name. Distinct Java parameters such as maxFPS and
max_f_p_s, or host and host_, may normalize to the same spelling. This
previously caused the entire fixed callback frame to remain Java, although all
generated frame variables are already disjoint source-call-path/argument-index
bindings. The parameter proof now rejects actual duplicate source names and
reserved SDK class/role shadows, but admits distinct formal spellings through
those hygienic bindings. Every read, mutation, forwarded argument and client
role is still checked by its exact Java name; nested mutable String, scalar and
registered boolean-key arguments retain their independent copies and Java
left-to-right evaluation order.

The historical arity fallback marker is reused for newly admitted formal
collisions. Previously complete semantic graphs retain their exact reports
under the same wholly-marked-block and semantic authority checks, while
mixed callbacks retain already executable independent lines. This is not
a general caller-local renaming pass; unresolved caller lexical collisions
and generated binding-name shadowing remain guarded.

Original capture 138 has missing imports in the raw fixture and remains
unchanged. With the exact required imports it is valid Java, but the original
Rust converter refuses one normalized-name collision while converting the
independent separate call. Completing both calls is an explicitly JVM-proven
extension, not a claim of identical full original behavior. The original
implemented subset is separately replayed with its isolated valid Java call.

See callback-formal-hygiene-differential-results.json and
callback-formal-hygiene-original-class-regression-results.json for the
complete graph, original partial correspondence, exact previous report
preservation, target SDK checks and refusal controls.

### Source-proved client Runnable helper scopes

For the exact directly registered Fabric START/END_CLIENT_TICK client lambda,
the original Translator::client_execute contract runs a current-client
Runnable in place on the game thread. The source proof requires the actual
named Fabric registration and containment in that callback, exact client
receiver, zero-parameter Runnable and imported API authority. The
statement-expression form, e.g. client.execute(() -> greet(client)), now
admits a complete source-owned typed helper frame, or the exact existing
Component.literal client chat operation. A block Runnable also admits
source-proved helper calls and nested current-client Runnable scopes. The
new scope retains independently verified immutable caller captures, staged
helper arguments and helper-local return labels; the callback's continuation
does not become the helper's return target. When any newly expanded block
is incomplete or unsafe, the established block route is re-rendered rather
than silently declaring that new scope complete.

This is a bounded inline current-client tick contract, not an asynchronous
scheduler emulation. Arbitrary receivers, worker executors, unverified
aliases, mutable captures, parameterized lambdas, unknown operations and
arbitrary source scheduling remain unproved. Existing complete block
Runnable routes retain their prior output. The raw original capture 122
lacks required game imports; its valid proper-import derivative is replayed
against the actual original Rust converter and a JDK model that asserts the
current client thread before invoking Runnable.run. Horizon/Sunrise actual
SDK checks validate the generated hooks, not live Minecraft scheduling.

See execute-helper-graph-differential-results.json and
execute-helper-graph-original-class-regression-results.json for exact
previous reports, complete inline cases, runtime observations and refusals.
