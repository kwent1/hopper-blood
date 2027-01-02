# Exact deeper typed command rank

The existing native converter proves typed invocation for a bounded
terminal sibling family. Two different argument children with deeper
suffixes were intentionally refused because Java Brigadier discovers
children in insertion order, while the pinned Horizon and Sunrise native
hosts merge usage report nodes in `serde_json::Map` key order. A terminal
path's order is not necessarily its parent's child-discovery order: a
later registration may revisit an earlier shared node.

This rule admits a narrow complete group of deeper paths when the
actual child discovery order and the pinned SDK's lexical key order
are provably identical. The generated registration still uses the real
SDK usage grammar and parser-resolved typed invocation. No second raw
whitespace parser or guessed branch is introduced.

## Exact bounded scope

- All supplied source files must lex, and the new rule requires exactly
  one ordinary, source-resolved command registration callback across
  them. A static EVENT alias, captured/competing receiver, Unicode
  preprocessing or multiple callbacks cannot establish this authority.
  This scope restriction applies only to the newly admitted deeper
  rule, not existing command translation. Another callback may reserve
  a literal or merge a competing sibling, so knowing one local tree is
  insufficient.
- The full root consists of 2–16 proven terminal usages, each with the
  same depth of 3–8 required nodes. Only actual trusted literal,
  Brigadier word, and Java-width i32 argument nodes (including exact
  bounds) are admitted. No name normalization, greedy or quoted
  readers, availability predicates, duplicate executors, unknown
  effects, unequal-depth routes or conflicting parser definitions.
- Exact prefix identity includes actual node spelling, parser type,
  source argument type and bounds. Every divergent argument pair must
  be word/i32, or two disjoint inclusive i32 domains, and the first
  discovery order of each distinct child *under that exact shared
  parent* must match the lexical key order. This is computed over all
  earlier terminal usages, not just the two current registrations.
  Same-kind overlapping domains remain unsupported.
- Literal relevance is the actual stock and Java rule: an exact
  literal child is considered before competing argument children, even
  if the literal's deeper suffix cannot execute. Matching
  literal/argument invocation signatures must remain unique.
- Equal terminal depth and single-token grammar avoid the additional
  stock executable-vs-incomplete rank tiebreaker changing a complete
  match. Both actual SDKs try the relevant children and stably sort by
  full input, absence of errors, then executable validity. The
  corresponding Java parse and actual completion behavior are checked.
  Arbitrary error messages, unknown/custom argument readers and
  completion providers are outside this rule.

The genuine pinned SDK evidence is recorded by source hashes and line
anchors: the host usage parser, report map and recursive dispatcher
attachment; integer/word readers, literal relevance and stable sort;
lockfile serde_json dependency without indexmap and no preserve_order
feature in SDK manifests. The exact target mod APIs are also actually
typechecked. The independent SDK parser executable remains unverified
because of the previously recorded full-world build resource blocker.
The Rust recording host receives the official JDK's actual typed
invocation and does not pretend to be that stock parser.

## Why the guards matter

The actual original Rust converter captures 217 and 218 omitted imports;
their raw reports must remain unchanged. The separate corrected source
cases resolve real imports and preserve the exact builder order. In
capture 218 the third registration revisits the first argument child,
so a pairwise terminal-order comparison would be wrong. Actual
Brigadier chooses the first discovered shared node where both argument
paths consume the full input.

A reversed group with disjoint terminal suffixes can still change
completion: Java suggests `one` for the aligned `zone 1 ` prefix, but
`two` for the reversed discovery order. The final complete command
languages alone do not establish equivalent completion, so both the
mismatched complete-overlap and the mismatched disjoint-suffix groups
remain inert. A separate actual Java example registers a later callback
with the literal `1 b`: Java selects that handler for `a 1 b`, and
rejects `a 1 2` without falling back to the earlier argument node. The
new deep rule therefore cannot use a partial callback-local tree when
another callback may participate. A separate actual Java unequal-depth
tree has an earlier integer node requiring a literal suffix and a later
terminal word node: Java rejects `a 1` despite the word alternative, but
accepts `a x` and `a 1 one`. The stock source includes an extra
executable-validity tie-break, so an unequal-depth expansion would be
unjustified without stronger proof.

The original raw split-whitespace matcher also has demonstrated
differences: it accepts a plus-prefixed token or an out-of-i32 token as
an integer, selecting the wrong overlapping branch, and collapses a
valid empty word separated by spaces. The proof executes the old
generated Rust and records these divergences separately. The new
translator follows the actual typed Java result, not the original
approximation on those cases.

Run `command_deep_rank_proof.py --help` for the portable real-JDK,
prior/current CLI/backend, original generated Rust, current generated
Rust and pinned SDK source/typecheck receipt. The original valid
supported subset is separately compared. Live game/Fabric execution,
independent stock parser execution and complete mod packaging are not
claimed.

Final integrated converter SHA-256
`599f70da7013710d015de8e56b3cf2b7f6ff96b0e1941019faae51d775deee9f`
and CLI SHA-256
`a0595c1ad4227265abebe90f5fc01a7762b51b2e55952e41a8ae26514d25d513`
pass the complete proof. Seven valid fixture families convert 43/43
statements on both targets (previous native 0). Corrected original
captures 217/218 convert 4/4 and 6/6; their unresolved raw reports
remain exactly 0/1 each, including the prior/current CLI/backend
projection. Fourteen previous/current positive CLI/backend projection
checks and sixteen negative CLI/backend projection checks agree.
Three additional multi-source guards agree on the actual CLI and
backend: unknown competing callback and unlexed file remain inert;
unrelated earlier supported legacy command remains 2/2.

Actual official Brigadier executed 120 fixture input queries, three
reverse-order guard queries, four cross-callback reservation queries,
four unequal-depth guard queries, and twenty completion queries.
Current generated Rust passed 134 Horizon and 129 Sunrise recording
checks, plus five whole-root uppercase Sunrise absence controls.
Thirty-six valid original generated Rust runtime checks match Java;
five actual original parser divergences are recorded separately.
Both pinned SDK APIs typechecked eight fixture modules each. The
receipt also records the exact Horizon serde_json BTreeMap dependency
source; the exact Sunrise registry dependency source was not cached,
so its lockfile and pinned SDK manifest/source order evidence are
reported without claiming executed parser parity. Sixteen focused Blood
VM test groups passed. See `command-deep-rank-proof.json`.
