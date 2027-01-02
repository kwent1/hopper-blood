# Production original AST mutation analysis

The Wave17 translator produced exact original Rust drafts for
`core/src/convert/classes/writer.rs::{root,change,changed,declared}`
using the existing pinned Java Tree-sitter projection. Wave18
connects that verified family to the **actual production class writer**
instead of leaving the output as a developer-only draft.

## Production wiring

- `cw_analysis_root` strips parenthesized expressions and array
  subscripts exactly like original `root`.
- `cw_analysis_change` preserves the original AST Node identity
  and the whole-value-versus-inside boolean; its mutating-method
  list is the exact original 26-entry `CHANGE` constant.
- `cw_analysis_changed` yields the original sorted distinct
  variable names for each of the two categories. The existing
  `CWContext` owns its `BTreeSet<str>`, so the source-name
  adapter copies the borrowed names into the context rather than
  retaining a reference to an input that may be released.
- `cw_analysis_declared` recognizes the original variable,
  enhanced-for, formal-parameter and catch-parameter node kinds.

`cw_from_body` now derives assigned and changed facts from
these exact helpers. The separate, deliberately conservative
foreach guard retains all its previous rejections and additionally
checks the union of original whole and inside mutation facts.
The original helper named `root` is **not** substituted blindly
for the separate collection-target helper, whose call-chain
behavior is distinct.

The receiver mutation analysis in `cw_change_receiver` now
recognizes local/parameter shadowing using the exact declaration
analysis. It does not hide a real receiver mutation merely because
a same-named local appears somewhere in the method: a parameter
or a lexically enclosing and already declared local must be
proved at the mutation site. Later declarations, expired blocks
and sibling scopes retain the prior safety guard. This is a
conservative production boundary, not a blanket parity claim for
the original whole `Writer::changes` method.

## Original proof

[The production helper receipt](class-writer-analysis-proof.json)
replays the actual Wave17 full original Rust core oracle, with
every original source evidence snippet and the exact pinned
parser/vendor hashes re-verified. The native lane first compares
the entire production C parser projection to the genuine
original Rust cursor projection. The pure VM lane replays the
same original complete projection because C host effects are
native-only.

All **5,530 original vectors** pass: 2,471 original `root`
and 2,471 `change` observations over actual preorder nodes,
392 `changed` selection/whole-flag pairs, and 196
`declared` selections. 28/28 native and pure VM test
groups pass (5,614 and 5,558 assertions respectively).

The real production fixture is a nested immutable `Point`
whose final field `x` is shadowed by an assigned method
parameter or local. The previous release emitted an inert
three-statement Java TODO hook and no class, while the original
Rust release emitted an immutable receiver and four complete
statements. The corresponding renamed-parameter control was
already accepted. The corrected production route passes through
`augment_nested_values → nested_value_proofs →
original_nested_value_class → cw_member_info/cw_method` and
the new helpers. No new collection-method implementation,
general nullable flow, mutable receiver or alias capability
is inferred from this analysis.

Reproduce the direct helper proof:

```sh
BLOOD_JOBS=1 python3 blood/java-ast/class_writer_analysis_proof.py \
  --repo "$PWD" --blood "$(command -v blood)" \
  --out /tmp/class-writer-analysis-proof-new
```

The direct production class-writer tests also pass the exact
assignment/inside split and the receiver guard for parameters,
prior local declarations, real receiver writes, same-receiver call
propagation, writes before declaration, writes after an expired
block, and writes in a sibling block. The final scope-aware
workspace compiler check and both focused native tests passed.

## Actual production route and regression receipt

[Final common executable proof](../native-converter/class-writer-analysis-differential-results.json)
compares the published candidate executable, the previous Wave17
native executable and the unchanged original Rust release on four
complete immutable nested-class callbacks and four refusal
controls. The three real shadowing failures now convert 4/4
statements instead of 0/3 TODO statements, and all four positive
full conversion reports are byte-for-byte original-equivalent.
All four refusal reports remain exactly the previous native
reports.

The actual emitted class and hook Rust was compiled with
Rust 1.99.1 and executed against a deterministic host alongside
the genuine JDK 25 Java sources and original Rust output:
**1,612 exact runtime observations** (401 Point inputs and two
host states per fixture). The actual pinned Horizon and Sunrise
SDK source typechecks passed for all four generated class/hook
pairs with the warm Rust 1.101.0 compiler. The first stock
1.99.1 SDK source-check attempt timed out in the shared build
environment; this is not a claim that the stock launcher
compiled or loaded a mod. The final common binary generated
exactly the same reports and Rust sources whose runtime
and SDK proof was executed, so the earlier source proof is
reused only under complete report/source equality. Its exact
receipt is [class-writer-analysis-source-proof.json](../native-converter/class-writer-analysis-source-proof.json).

All 69 original class-test captures retained their complete
previous full native reports, with no lost public method or
previous exact class result. The native receiver scope guard,
direct production helper proof and final common executable
proof together justify exact implemented-tested status for
the four original helper declarations only; unrelated
class-writer, parsing and application feature gaps remain.
