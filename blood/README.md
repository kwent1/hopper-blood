# Hopper Blood — experimental migration (part 2/4)

Part 2 adds deterministic Java conversion, typed native converter helpers, project generation and bounded network support on top of the parser/checker foundations from part 1. The full CLI, generator, HTTP/browser entry points and integration checks arrive in part 3. Stock Hopper Rust and mappings remain unchanged.

Blood 0.0.29 is pinned. From `blood/`, run `python3 java-ast/materialize_vendor.py`, `blood pkg fetch`, `blood --frozen --all-errors check`, and `BLOOD_NO_VERDICT_CACHE=1 blood --frozen test`. Unsupported conversion is explicitly incomplete, not a working mod or gameplay parity guarantee.

The foundation review corrections, native checker/source wrappers, and [first-part tested evidence](reports/part1-review/README.md) from PR #447 are preserved in this cumulative branch.
