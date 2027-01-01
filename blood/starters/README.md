# Native original starter fixture emitter (Blood 0.0.29)

This package ports the synthetic CI fixture logic from the pinned upstream
`core/examples/starters.rs` without changing its deliberately minimal Class format
or its made-up Java example. The class files are **not executable Java**, and the
original full Java example is a converter stress test, not an actual game fixture.
All original data and labels are preserved.

`ClassPool.add/text/class/annotation` and `class_file` write the original JVM pool,
annotation and method byte layout. Pool/name overflow fails closed outside the original
bounded synthetic use. `uses`, `fabric`, `mods`, `fixture_zip` emit the exact nine
fixture inventories in their original order, including all mapping-library reference
names chunked 500 per `demo/Names*.class` and the unchanged MIT `KEYS_JAVA` constant.
The first-party ZIP writer uses the same Deflate method and ordered member payloads;
outer ZIP byte/encoder metadata equality is not claimed.

`newest_per_game` selects the last build of each exact game in each target's original
catalog order (not simply the newest build of a target): Horizon 26.3 `c666da0`,
Horizon 26.4.1 `b7fad5b`, Sunrise 26.3 `814d486`. The matrix therefore has **27 projects**.
`project_request` preserves the original example title/empty URL/license/source link
and fake `0a`×64 SHA-512 metadata (clearly synthetic, never independent provenance).
`convert_fixture` uses the actual current Blood converter with the library-backed
hook mapping projection. `verify_project` checks the exact original required hook,
consume-click, class file and class call assertions. `verify_project_tree` executes
those checks on a generated directory; the fixture CLI refuses existing output paths.

## Independent original differential

`proof/make_oracle.py` copies original Rust sources and replaces **only** the example
main with a receipt driver. Original `Class`, `mods`, `zip`, `project` and converter
remain unchanged. Running it compiled the real Rust core and original example and
produced 27/27 projects with all original assertions passing. It exposes full original
converter projection, fixture JARs and each target request. Actual Blood native entry
point independently produced:

* 9/9 fixtures, **72 ordered members, 1,974,105 exact payload bytes**, Deflate method
  match, exact original Java source SHA-256. Raw outer ZIP bytes differ.
* 3/3 builds, 27/27 request metadata exact; 24/24 no-source requests fully exact.
* Native `--verify-projects` on all 27 actual Rust output trees passed original
  required hooks/classes and hook counts (converted 7/7/6, everything 607/639/569).
* 5/5 VM and 5/5 native unit tests passed, `blood check` and release build passed,
  lint advice only. Existing-output refusal confirmed exit1, no replacement.

**Remaining compatibility dependency:** The native converter snapshot used by the
receipt (`c2a5825`) differs substantially on the original converted Java example:
69/72 original statements versus 1/15 native, 7 versus 6 hook groups, missing key
registration, class/variables and Sunrise-specific conversions. Do not claim the
entire example project matrix is native-exact before those gaps are closed and the
upstream-compatible generator is integrated. `proof/differential.py` supports a
separate generator-isolation matrix using the actual Rust converted projection; it
reports that separately from fully native converter inputs and only asserts a selected
matrix's equality when requested. No original Rust fallback is hidden in production.

## Reproduce

This package is included in the root workspace members; its local path dependencies are
existing `checker` and `converter` plus pinned first-party `zip`. Build the actual
entry point:

```sh
blood --frozen check
blood test hopper.starters --engine vm
blood test hopper.starters --engine native
blood lint hopper.starters
blood --frozen build hopper.starters.main --release -o "$WORK/hopper-starters"
python3 starters/proof/make_oracle.py --upstream "$UPSTREAM" --out "$WORK/oracle"
(cd "$WORK/oracle" && cargo run -p hopper-core --features convert --example starters_fixture_oracle -- "$WORK/rust" "$WORK/oracle/library")
"$WORK/hopper-starters" --fixtures "$WORK/blood" "$UPSTREAM/library" "$UPSTREAM/core/data"
"$WORK/hopper-starters" --verify-projects "$WORK/rust/projects" "$UPSTREAM/library" "$UPSTREAM/core/data"
python3 starters/proof/differential.py --rust "$WORK/rust" --blood "$WORK/blood" --out "$WORK/results.json"
```

The receipts record historical input/output hashes and original fixture counts.
No proprietary game source, SDK, downloaded mod or binary artifact is included.
