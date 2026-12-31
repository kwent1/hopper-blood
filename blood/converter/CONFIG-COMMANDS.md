# Incremental configuration, key and command parity

This native Blood 0.0.29 slice extends the preceding Mixin and state/collection
converter. The model is a conservative subset of Hopper's Rust
`core/src/convert/{config.rs,commands.rs,mod.rs,java.rs}`, not an arbitrary source
translator or proof of real-game compatibility. Output remains Rust HMod-shaped
hook fragments and metadata, and `complete` remains false.

## Configuration

- Direct fields in a top-level class explicitly implementing `ConfigData` can
  provide settings metadata. Primitive/wrapped booleans with literal default
  values, direct `@ConfigEntry.BoundedDiscrete(min = ..., max = ...)` int/float/double
  bounds, and bare nested enum choices with literal default constants are supported.
  Missing primitive defaults use Java defaults; missing boxed defaults are not
  guessed. Numeric steps follow the original Hopper rules: one for whole
  numbers, then 0.01/0.1/0.5 for the original fractional widths. Defaults outside
  the validated bounds, absent maxima, invalid/multiple annotations, unbounded
  numbers, final/transient/volatile/static instance configuration fields,
  unrecognized field types and unknown nested objects are omitted.
- A top-level class explicitly extending `MidnightConfig` admits only its
  annotated `@Entry` static fields. The direct boolean and bounded numeric
  subset uses the same range metadata. Unsupported comments, unannotated
  entries and unknown field logic remain unconverted.
- Exact JSON representation is `{"Toggle":true}`, a `Range` object with
  min/max/step/default, or a `Choice` object with ordered human-readable option
  names and a zero-based default index. Duplicate option keys receive class
  prefixes without changing labels. Older conventional `ConfigV1`,
  `OldConfig`, and `LegacyConfig` names are omitted when the current variant
  exists in the supplied source. The 200-setting limit remains.
- Direct setting reads use the class's admitted simple getter spelling or
  static MidnightConfig field. Boolean reads, bounded numeric comparisons,
  enum equality, boolean literal assignment and fully known logical conjunction
  and disjunction are translated with the original Horizon setting APIs.
  Sunrise settings remain Java TODO, since there is no verified equivalent
  mapping. Getter chains, already-supported simple getter bodies and lexical
  class/field resolution are bounded; this is not general Java identity or
  reflection analysis. NeoForge ConfigSpec holders, nested configuration
  objects, arbitrary Gson/AutoConfig discovery, save/persistence methods,
  custom annotations, and arbitrary setting assignments are not implemented.

## Keys and a remaining baseline positive

Recognized key mappings now admit qualified same-file references (`Class.KEY`,
`this.KEY`) and a cross-file public static final field whose simple class and
field resolve uniquely in the supplied source/package/imports. `isDown()` and
Yarn's `isPressed()` emit a non-consuming host key read, including read-only HUD
contexts; consumption remains subject to the earlier read-only restrictions.
Conflicting imports and unresolved/mutable cross-file bindings are not inferred.
Local/dynamic registration and arbitrary input APIs remain out of scope.

The previous `more_client_rules` baseline fixture now matches exactly: the
terminal tick-only `client.execute(() -> { long now = System.currentTimeMillis();
if (Objects.equals(now,0)) return; })` pattern is recognized. The admitted body
has no externally visible action, is terminal and does not change surrounding
control flow. This deliberately does **not** generalize arbitrary asynchronous
callbacks, nonterminal execution, thread transfers, or variable capture. The
original use of mixed boxed integer widths in that exact terminal comparison
has no observable effect at the callback's end.

The `hud_elements_by_layer` baseline remains different intentionally: drawing
after an unresolved early return stays an inert Java comment instead of emitting
a potentially unconditional draw.

## Commands

The structural Brigadier parser still consumes the entire registration and all
admitted actions. Builder chains may have disjoint literal branches, nested
argument chains, and explicitly imported static `ClientCommands.literal` or
`argument` names. Unqualified calls without the verified explicit static
import, competing static imports, ambiguous/overlapping argument branches,
permissions (`.requires`), redirects, custom types and unknown actions stay
in Java.

Unlike the original Rust CLI's generated TODO-only argument restrictions,
the generated Horizon command code checks:

- `integer()` parses a signed Java-width i32; `longArg()` uses i64.
  Numeric lexemes permit only digits and minus; a supplied integer lower
  and/or upper literal bound is enforced even when the handler never reads
  the argument. Invalid/reversed bounds and getter/type mismatches reject the
  registration rather than changing its meaning.
- `word()` admits only nonempty Brigadier unquoted ASCII word characters
  (letters, digits, underscore, dash, dot and plus), not arbitrary whitespace
  tokens or quoted text. Greedy strings require a nonempty remaining suffix.
  Quoted `string()` branches remain Java as before.
- `bool()` uses the typed Rust boolean parser. Unbounded float/double arguments
  admit only decimal numeric lexemes and finite values. Float/double text
  interpolation remains unsupported because Java and Rust formatting differ.
- Command argument names that are Rust reserved identifiers receive a safe
  Rust binding while retaining the original external argument name.

The generated Sunrise closure uses typed invocation values and checks declared
integer bounds, finite values and string domains even for otherwise-unused
arguments. An unrestricted Java long cannot be represented by Sunrise's
integer invocation domain, so that Sunrise registration stays an inert TODO;
the Horizon branch still accepts i64. Only a long explicitly bounded inside
the i32 domain is emitted on both. Exact host parser behavior, whitespace
handling/default dispatch semantics beyond this admitted subset and real-game
ABI compatibility are not claimed. No arbitrary Brigadier condition is
executed from an unresolved permission comment.

## Evidence from real executables

| Check | Result |
|---|---:|
| New 24-case actual Rust CLI six-field comparison | 12/24 exact |
| Same cases with settings and Sunrise from direct Rust core (eight fields) | 12/24 exact |
| All 7 configuration-only cases, settings included | 7/7 exact |
| Previously existing 21-case CLI regression corpus | 17/21 exact |
| Previous 14-case Mixin corpus | 14/14 exact |
| Previous 29-case state/collection corpus | 19/29 exact (unchanged) |
| Blood VM tests | 57/57 |
| Blood optimized native tests | 57/57 |
| Generated positive Rust fragments compiled/executed with local stub hosts | 15/15 |

All twelve nonexact new cases are preserved with full per-field output in
`config-command-results.json`. Three bounded integer/long cases count the
now-enforced bound as converted, where upstream emitted a TODO condition.
The remaining divergences are strict numeric width/lexeme, word/greedy domain,
argument getter type checks, Sunrise long domain, permissions, safe reserved
Rust binding, or nonterminal callback retention. No actual CLI/direct-Rust-core
shared projection differed across these 24 cases. The three previously-exact
command fixtures now differ in runtime validation lines, while statement and
conversion counts remain equal; the earlier unsupported HUD draw difference
is retained. This is an intentional fidelity improvement, not lost capability.

`config_generated_rust.py` compiles and executes 11 command fragment harnesses
and 4 config/terminal-clock snippets against local Rust stub types. The runtime
checks include both edges of signed i32/i64, bounded and unused arguments,
invalid/out-of-domain integer and floating lexemes, word/greedy strings, bools,
two disjoint commands and reserved binding names, plus Sunrise typed validation.
These are actual compiled Rust fragments, not a Horizon or Sunrise game-runtime
test. The stub harness does not represent a verified mod SDK integration.

## Reproduce

Required: pinned Blood 0.0.29, Clang/LLD 19.1.7, Rust 1.101.0 and the source
of the pinned upstream Hopper checkout (phase-three f489b1c).

```sh
blood check
blood lint
blood test --engine vm
blood test --engine native --release
blood build converter.main --release -o /tmp/hopper-converter
```

The Rust CLI emits no settings or Sunrise JSON. The small `config_oracle.rs`
fixture uses the real public Rust core converter and serializes its actual
metadata without modifying upstream. To build it, put it into a temporary
Cargo package as src/main.rs, with this manifest (replace the path with your
pinned source's core directory):

```toml
[package]
name = "hopper-config-oracle"
version = "0.0.0"
edition = "2024"

[dependencies]
hopper-core = { path = "/path/to/pinned/hopper/core", features = ["convert"] }
serde_json = "1"
```

Build offline using the already populated cache, then:

```sh
python3 config_command_differential.py --rust /path/to/hopper --blood /tmp/hopper-converter --oracle /path/to/hopper-config-oracle --upstream /path/to/pinned/hopper > config-command-results.json
python3 config_generated_rust.py --rustc /path/to/rustc --report config-command-results.json
```

The evidence JSONs additionally retain the prior CLI, Mixin and state suites.
No test invokes Minecraft, performs network calls, or publishes remote changes.
