# Production original nullable class analysis

Wave19 connects five previously draft-proven original helpers in
`core/src/convert/classes/writer.rs` to the live Java AST writer:
`gives`, `nulls`, `nullable`, `gives_null` and `leaves`.
The earlier four production helpers (root, change, changed and
declared) retain their exact behavior and are re-tested together
with the new nullable family.

The actual AST adapter retains original node identities, named
non-extra children, exact source byte ranges and nested ternary
values. Nullable names are stored as copied string values in the
existing owned writer context. The `gives_null` callback preserves
the original input-lender view, visit order and short-circuit
behavior; original reference traces include a state-dependent
predicate, not merely fixed membership. The original `leaves`
predicate recognizes the last named non-extra child of a block,
return, throw, break and continue; it is not substituted for the
different general return-validation predicate.

## Narrow production route

The new `class_writer_nullable` profile is opt-in exclusively in
`original_core_classes` for a single actual standalone class with
no fields, a single actual static scalar/String method, and a
fully parsed, restricted source body containing a null literal.
It verifies the actual declaration, supported types, local
declarations, direct identifier/null comparisons, relational
conditions, exact String length/emptiness calls, and known
exception throws. The default class-writer method, nested-value,
linked, stateful and hook routes retain their preexisting nullable
refusal.

The opted-in method signature derives nullable String parameter
types and nullable String return type from the original nullable
and return analyses. Explicit String locals derive optional
types from the same exact original facts. The existing writer
takes the expected optional type through nested ternary branches,
preserves owned strings and return Some/None behavior, and uses
the original `leaves` predicate with the absence of a subsequent
assignment to prove a post-return/throw non-null fact. Existing
non-null flags are scoped and restored. The profile does not
infer foreign method returns, arbitrary Java object identity,
nullable non-String ownership, fields, receiver mutation,
cross-method nullable signatures or arbitrary flow.

Actual default Wave18 CLI and converter backend baseline calls
returned no class for eight valid original Rust class fixtures,
including guarded nullable parameter returns, nullable local
and nested ternary returns, nullable assignment, and guard throw
before String length. Previously supported simple null guards,
short-circuit guards and direct ternary null returns remain
independent controls. The production focused native tests pass
all eight formerly unresolved examples through
`convert_native_selected → augment_closed_classes →
original_core_classes`, alongside unchanged refusal/default
guard tests.

## Direct original oracle

[Production analysis proof](class-writer-nullable-analysis-proof.json)
replays all nine original full-core helper functions from the
actual Wave17 Rust Tree-sitter oracle. Exact original source and
pinned parser/vendor hashes are re-verified. The actual native
production C parser must match the entire original cursor
projection; pure VM replays those same projections in the
production AstFile type because native C host effects are
unavailable in VM.

**13,923 vectors** passed both 28/28 VM and 28/28 native groups:
8,393 new nullable analysis vectors and 5,530 prior mutation and
declaration vectors. Native and VM assertion counts are 14,791
and 14,735 respectively, including exact original callback
invocation traces. The isolated final package check and all
three nullable/default guard test groups passed, as did all five
focused actual native converter groups before final common
integration.

No broader Writer method, arbitrary Java nullable conversion,
or lexical converter function is implied by these five helper
implementations.

Reproduce the direct helper proof:

```sh
BLOOD_JOBS=1 python3 blood/java-ast/class_writer_nullable_analysis_proof.py \
  --repo "$PWD" --blood "$(command -v blood)" \
  --out /tmp/class-writer-nullable-analysis-proof-new
```

## Actual common production release

[Final CLI and backend receipt](../native-converter/class-writer-nullable-differential-results.json)
records both final common executable SHA-256 hashes. All eight
previously unresolved valid static nullable class fixtures now
emit one original-equivalent complete class module from both
the default CLI and converter backend. The full CLI conversion
reports equal the unchanged original release. The five prior
exact controls and six prior refusal/unsupported controls
retain their exact previous CLI and backend reports. The
unsupported nullable instance case remains unsupported; this
is a narrow static-class route, not general Java conversion.

[Expected original source proof](../native-converter/class-writer-nullable-source-proof.json)
ran the genuine original release's classes against JDK 25
original Java and both actual pinned SDK source dependencies.
It is explicitly an original-source precheck, not a native
acceptance claim. The final common executable subsequently
emitted exactly those full original reports and class Rust
sources; its actual emitted Rust was compiled with Rust 1.99.1
and executed against the same verified original/JVM trace.

All **2,974** final native runtime observations are exact,
including null/Some returns, non-null strings, Unicode astral
and control characters, UTF-16 length and throwing guard
behavior. Both Horizon and Sunrise actual SDK source checks
passed all eight exact emitted class modules with the warmed
Rust 1.101.0 compiler. The final proof reuses those SDK results
only after exact emitted source equality. The pure class lane
does not invent any game API calls, and this is not a
stock launcher build or Minecraft gameplay proof.

All 69 prior original class-test captures retained their
complete previous CLI and backend reports, with zero lost
public methods or previously exact class modules. The final
common executable proof therefore justifies exact
implemented-tested status for the five pure original analysis
declarations only. The broader Writer methods and unrelated
nullable feature routes remain outside this claim.
