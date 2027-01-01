# Original Hopper source project generation in Blood

The `upstream-project` command is a native Blood 0.0.29 port of the original
Hopper `core/src/generate.rs::generate` source-project renderer. This is **not**
the certified complete-profile autoporter, an installable mod, or a claim of
full Java translation. It preserves the original starter's TODOs, build
availability limits, partial/unknown mappings, license terms and source-project
layout. The generated code remains ordinary Rust for the pinned target SDK.
No SDK download, compilation or installation happens in this command.

```sh
hopper-generator upstream-project library core/data request.json original.jar project.zip
```

Request fields: `target` (horizon/sunrise), `build` (newest/commit/prefix),
`title`, `url`, `license`, `private`, optional `sha512` (reported external
JAR reference, not independent attestation), `source_code`, `unconverted`,
`converted_from`, and either `converted` (trusted typed precomputed converter
result) or `java_files` (actual Blood converter source files, path/text).
The CLI reads regular bounded files and creates a new ZIP without overwriting.
Inside the ZIP all files live under the normalized original mod ID. The public pure API now lives in hopper.projectgen: projectgen.generate_upstream_project(library,catalog,index,source,jar) returns Project{id,files}; projectgen.upstream_project_zip creates the ZIP. This same renderer is used by CLI, browser WASM and starter driver.

The renderer implements target adaptation (Sunrise hook overrides, key handles,
settings page TODO), build/side-filtered hook signatures and historical
signatures, parts, import/unused-parameter detection, labeled multiple
listeners, default returns, key collision handling and default registration,
setting toggle/range/choice registration, referenced atomics and missing-write
notices, exact original class support templates, Cargo and native manifest,
license-file ranking and selected bundled fallback, normalized language JSON,
external JAR resource selection, README, PORTING, AGENTS, CLAUDE and .gitignore.
Sunrise generation deliberately preserves the upstream *Horizon* status sort
before rendering Sunrise-specific mappings; the report's own ordering remains
unchanged. Private-only port requests remove source conversion, copied language
and license files, external JAR references and descriptions. A contradictory
embedded license is rejected (a deliberate additional guard beyond the raw
historical core renderer). Input source/class paths and ZIP member collisions
are guarded. An external JAR hash is only recorded as supplied, never certified
by this compatibility renderer; verified-source and stock-build paths remain
separate.

## Actual differential, pinned original source

`core/examples/starters.rs` is the independent fixture/oracle source. The
unmodified original Rust `generate::generate`, with its original converter
projection exported for isolation, produced 9 examples at each of three real
pinned builds (Horizon c666da0, Horizon b7fad5b and Sunrise 814d486). The oracle
emitted 27 complete original source-project trees. Native Blood
`upstream-project` produced **27/27 exact project inventories, all 228/228
member byte contents identical**, including settings, classes, kept/graphics
templates, state atomics, mapped TODO hooks/parts, manifests, comments, license
and external-JAR metadata. ZIP compression bytes themselves are not compared;
member content and inventory are. The largest fixture exercises hundreds of
original library hooks and mappings.

The separately evaluated complex original source fixture fed to this snapshot's
actual Blood converter produced 3/3 unfinished projects with 21/33 expected
member contents identical. Four files differ for each target: README, lib.rs,
and two classes modules. This difference is in the still-partial legacy Java
converter, not hidden by the exact typed projection. The renderer output did
not fabricate missing classes or declare conversion complete. The original
example intentionally includes a synthetic supplied JAR hash; this is an
oracle fixture, not evidence of a publishable or verified external reference.

Reproduction (with the original Rust oracle fixture emitter):
```sh
python blood/generator/proof/upstream_projects.py /path/to/hopper-generator \
  /path/to/pinned-hopper /path/to/rust-oracle /path/to/results --java
```

`blood check` and native `blood build --dev` both passed. Exact differential
results (including all failed converter-side file diffs) are in
`proof/upstream-project-results.json`. Neither original nor generated starter
projects are asserted to compile or work in game as-is. Source templates are
the original Hopper MIT-licensed templates, included unchanged. No protected
third-party game assets or original JAR/class bytes are included in this slice.
