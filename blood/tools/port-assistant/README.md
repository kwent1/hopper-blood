# Hopper port assistant (developer tool, v1)

A **development-only** Rust AST assistant for the Rust→Blood migration. It does not
replace or run inside Hopper's production implementation. It uses the original
upstream lock's exact `syn 2.0.119`, `proc-macro2 1.0.107`, `quote 1.0.47`, serde/JSON
versions; the standalone Cargo workspace is not a production workspace member.
No generated code is applied to the repository, no file is overwritten, and it
never pushes, opens pull requests, fetches or checks out a Git ref. The authorized
user/agent reviews, compiles and tests drafts separately.

## Build and use

```sh
cargo build --locked --manifest-path blood/tools/port-assistant/Cargo.toml
# --offline also works when the pinned crates are already cached.
TOOL="$PWD/blood/tools/port-assistant/target/debug/hopper-port-assistant"
UPSTREAM="/absolute/path/to/pinned/original/Hopper"
"$TOOL" inventory "$UPSTREAM" core/src/convert/java.rs
"$TOOL" draft "$UPSTREAM" core/src/convert/java.rs widened hopper.draft
"$TOOL" draft-all "$UPSTREAM" core/src/convert/classes/writer.rs hopper.draft
"$TOOL" diff "$UPSTREAM" OLD_LOCAL_REF NEW_LOCAL_REF core/src
python3 blood/tools/port-assistant/proof/scan_ledger.py --assistant "$TOOL" --root "$UPSTREAM" --ledger blood/reports/function-inventory.tsv --out /tmp/draft-triage.json
```

`inventory` and `draft` return JSON with exact UTF-8 function spans, signature,
visibility-bearing declaration, body, full source, exact `rust_file::rust_symbol`
ledger ID, line range, attributes and syntactic dependency categories (calls,
methods, macros, type paths and value paths). Inline module and inherent impl
owners are included; trait impls use `<Type as Trait>::method` to avoid accidental
collisions. A duplicate exact symbol refuses single-symbol drafting and ambiguous
ref diffs instead of silently discarding one implementation. Dependencies are
syntactic, not a resolved Rust type/call graph. `draft-all` is a candidate list; do
not paste every generated function into one namespace without resolving collisions.

Each draft is either `status: "draft"` with Blood source or `status: "refused"`
with **null Blood source and structured issues** (source line, zero-based column,
construct, reason). Refusal is a normal successful analysis response; no compilable
fake stub is emitted. Invalid arguments, unresolved symbols and invalid local refs
exit nonzero with structured JSON on stderr. The assistant is not a Rust compiler;
`draft` is not parity. Review ownership, effects, numeric overflow/panic, Unicode,
ABI and external dependencies before applying anything. `usize/isize` maps to
64-bit in this wave. Only same-mapped-type and proven widening primitive casts
are automatically drafted; narrowing/unknown cast requires review.

Supported initial pure subset: primitive/bool/string and basic Option/Vec type
shapes, literal and variable expressions, typed locals, simple branches/returns,
match literal alternatives/wildcards, `matches!` without guards, basic Boolean
and arithmetic operators, verified string methods/ASCII predicates, byte/char
`all`/`any` closures, named/simple positional `format!` interpolation, literal
same-module constants and selected scalar conversions. Unknown type/method/call,
self receiver, unresolved field/path, generics/lifetimes/FFI/async/unsafe/cfg,
complex closures, iterator pipelines, destructuring, macro formatting specs,
unsupported control flow, collection mutation or error propagation is refused.
The tool does not guess library APIs or silently assume a target configuration.

## Read-only upstream-ref workflow

`diff REPO OLD_REF NEW_REF PREFIX` resolves both explicit local refs to commits,
reads Git blobs directly with lazy fetch disabled, and produces added/removed/
modified function records and all changed Rust file paths. It never switches refs,
stages, fetches or writes into the checkout. Source-only diff cannot prove semantic
unchanged behavior: constants, types, configuration, macros and linked dependencies
may change without changing a function body. Review changed files and dependency
inventory too. The synthetic private two-commit proof covers addition, removal,
modification, unchanged Unicode source spans and independently qualified trait
impls; worktree and HEAD remain unchanged. The original local working copy had only
one commit visible, so asking it for `HEAD~1` correctly refused rather than fetch.
The actual separately staged local upstream refs `refs/remotes/upstream/pinned` and
`refs/remotes/upstream/main` were also compared: **zero changed Rust files/functions
under core/src**, both exact ref IDs unchanged. Data/build/static changes are outside
this function-source inventory; see `proof/actual-upstream-ref-diff-results.json`.

## Prioritized actual ledger use

The current ledger triage receipt matched **475** partial/not-ported source IDs;
four are draftable by this narrow initial lowering (all currently partial, and all
included in the 74-case compiler/differential proof):

1. `core/src/convert/java.rs::widened` (numeric-expression text formatting).
2. `core/src/convert/classes/writer.rs::in_condition` (condition-parentheses helper).
3. `core/src/convert/commands.rs::parse` (literal Brigadier argument mapping).
4. `core/src/convert/classes/game.rs::each` (array formatting helper).

Six ledger trait-impl spellings did not exactly match this tool's fully qualified
symbols and are preserved as unmatched, not silently skipped. The other matched
functions require manual migration. High-value initial extraction candidates are
`core/src/convert/classes/writer.rs::end_of_text` (character-index iteration,
closure capture and Option), `core/src/jars.rs::checksum` (wrapping fold + endian),
`core/src/convert/classes.rs::Names::written`, `core/src/convert/config.rs::Config::any`,
`core/src/convert/java.rs::Frame::forget`, and `server/build.rs::main` (effects/FS).
Use `inventory`/`draft` to provide an agent exact source and dependency/error list,
then implement and test manually. No not-ported item was falsely marked draftable.
Most frequent refusal categories are method, expression, path, type, call, receiver,
pattern and local binding. The triage result is draftability, not completion status.

## Compiler and differential scaffold

`verify ABS_BLOOD WORKSPACE ABS_RUST_ORACLE ABS_BLOOD_ORACLE CASES.json` runs actual
Blood frozen check and VM/native test, then sends the exact case JSON to both
caller-provided prebuilt local oracles on stdin and compares parsed JSON output.
It performs no shell invocation or source rewriting. Child execution/capture is
bounded (180s compiler/test, 30s oracle/Git; direct-child timeout, not an isolated
process-group supervisor). The caller is responsible for trusting the explicit
local compiler/oracles. A compiler refusal or differential mismatch exits 2 and
includes structured results; an invalid invocation exits 1. Equality is evidence
for the supplied cases, not a universal proof or game compatibility claim.

Reproduce actual proof (fresh private output):

```sh
DIR=blood/tools/port-assistant
python3 "$DIR/proof/prepare_cases.py" --assistant "$TOOL" --upstream "$UPSTREAM" --out "$WORK"
cp "$DIR/Cargo.lock" "$WORK/rust/Cargo.lock"
(cd "$WORK/rust" && cargo build --offline)
(cd "$WORK/blood" && blood --all-errors check && blood test --engine vm && blood test --engine native && blood build proof.main --release -o "$WORK/blood-oracle")
"$TOOL" verify "$ABS_BLOOD" "$WORK/blood" "$WORK/rust/target/debug/assistant-rust-oracle" "$WORK/blood-oracle" "$WORK/cases.json"
python3 "$DIR/proof/regression.py" --assistant "$TOOL" --upstream "$UPSTREAM" --blood "$ABS_BLOOD" --proof "$WORK" --rust-oracle "$WORK/rust/target/debug/assistant-rust-oracle" --out "$WORK/regression"
```

The proof generator emits actual assistant drafts directly, without hand-editing
Blood draft source; oracle wrappers compile the exact original Rust function
source plus required literal constants. Witnesses: **15 actual Hopper functions,
74/74 exact original Rust vs native Blood JSON cases**, real Blood check/native
release and VM/native test execution; final hardened assistant re-emits the exact
same accepted function drafts. Includes numeric/Unicode/string/Option/format/match
edge cases. Actual 25 regression cases passed: ten original complex refusals,
seven synthetic unsupported/conditional/narrowing/etc. refusals, exact Unicode
span and read-only ref comparison, four invalid input structured errors, intentional
compiler refusal and differential mismatch (nonzero). No third-party source,
game client, SDK or compiled tool/binary is bundled. The historical JSON receipts
record only source/metadata, generated draft text and test outcomes.
