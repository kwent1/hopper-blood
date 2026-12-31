# Hopper Checker in Blood 0.0.29

## Build and run

The package `hopper.checker` is part of the shared workspace with `hopper.classfile` and `hopper_metadata`. The workspace pins toolchain 0.0.29 and the first-party `toml` and `zip` dependencies. Run the following from the shared workspace root:

```sh
blood check
blood test checker
blood test checker --engine native
blood lint checker
blood build hopper.checker.main -o hopper-checker
```

Independent command examples (`library` is the original TOML mapping directory):

```sh
./hopper-checker library com.mojang.renderpearl.api.device.GpuDevice getDeviceInfo sunrise
./hopper-checker library --known-classes
./hopper-checker library --classify extracted-input.json
./hopper-checker library --jar example.jar MIT
./hopper-checker library --jar example.jar LicenseRef-Custom --private
```

A JSON list in the format of the original `/api/library/full` endpoint can be passed instead of a TOML directory.
The `--classify` option accepts JSON containing the `refs`, `own_classes`, and `mixin_targets` lists and the analysis flags (see `Input` in classify.blood); omitted fields use defaults.

**This is a static assessment, not generation of a complete mod.** The verdict reproduces upstream Hopper's rules, and its original English text is preserved for differential testing. In the JSON, `basis` identifies the theoretical assessment, `port_verified: false` explicitly indicates that a build or in-game test was not performed, and `note` explains the limitation. The deprecated `note_ru` alias is retained for compatibility and now contains the same English text as `note`; consumers should migrate to `note`. Even a `fully_portable` verdict does not prove that the new Blood generator has materialized the resources or that the .hmod works. The analysis does not execute Java code.

## Implemented

- Recursive TOML loading (the first-party Blood TOML library) and JSON loading; mapping identifiers, aliases, class index, precedence for exact members, mixin rules, and nested JVM classes.
- Horizon/Sunrise mapping, including status and `hook`, `host`, `api`, and `rust` overrides; direct/partial/missing counts and easy/partial/needs_a_person thresholds; resources, minor mappings, unknown classes, compatibility mixins, optional code, and dependencies.
- Bounded ZIP/JVM reading using the parser in `hopper.classfile`; Fabric/NeoForge metadata and reachability links from `hopper_metadata`; selection of bundled JAR parts and nested IDs up to depth 8; old intermediary names and obfuscation indicators.
- License validation before reading the local file; restricted and unknown licenses without private permission stop analysis. After reading the JAR, the supplied license is compared with SPDX information in the metadata, and root LICENSE/LICENCE/COPYING files (UTF-8/UTF-16) are checked, including those in bundled parts that were read. A conflict returns `cant_port`, `scan: null`, `classification: null`, and `basis: embedded_license_conflict`.

## Parity limitations

- The local CLI does not contact Modrinth, verify the JAR hash, ownership, or published license, or replace the user's own license confirmation. A public port still requires separately verifying the conditions checked by the original network-enabled CLI.
- The new command's `--jar` JSON contract differs from the original website/CLI: classification and Sunrise data are nested inside `classification`. This output must not silently replace the original API.
- At the initial synthetic test stage, the Blood ZIP adapter was stricter than Rust: it rejected padding following EOCD and oversized MANIFEST.MF files (64 KiB). The differential test results below describe that initial adapter; the malformed-archive error text can still differ.
- The mapping file loader is sequential; Rust uses up to eight reader threads. The code makes no promise of performance parity. The input JAR limit is 256 MiB; additional ZIP/JVM limits are defined in the classfile package. This early release of Blood is not presented as a production-ready, cross-platform port.

## Verification

- `blood --all-errors check` in a separate integration workspace.
- 17/17 targeted checker tests in the ordinary run and 17/17 with `--engine native`; lint succeeded with one for-else expression advisory.
- The native executable loads the original 5,680 Hopper TOML mappings. For `com.mojang.renderpearl.api.device.GpuDevice#getDeviceInfo`, Sunrise returns partial and `host.render_capabilities`.
- Native analysis of the real `craftable-items-1.9.0.jar` (MIT) reported 0 classes, only_files=true, and fully_portable (theoretical; port_verified=false).
- An independent agent compared 39 synthetic JARs with the Rust core oracle before the local license post-check: 31 matching normalized reports or errors, and 37/39 matching exit statuses. Ordinary valid JARs matched on common fields, summary, and Sunrise. The two initial exit-status differences were oversized MANIFEST.MF and trailing ZIP padding; six further failures differed in wording.
- The final CLI was separately verified against JARs with supplied MIT and ARR in metadata or a LICENSE file: both returned cant_port and scan=null. Explicit All-Rights-Reserved for a nonexistent path does not open the file. A private license remains a separate branch.

## Opt-in Rust-format reports

Use the existing Blood launcher, not the network-enabled Rust CLI:

```sh
bash blood/run.sh check-blood ./library --jar-report mod.jar MIT
bash blood/run.sh check-blood ./library --jar-report mod.jar MIT --target sunrise
bash blood/run.sh check-blood ./library --jar-report mod.jar MIT --without-original
```

The protocol is the upstream Rust `Report` JSON (including which empty fields are omitted). Without `--target` both games are reported; choosing either game drops the nested Sunrise report. `--without-original` is for a caller who knows the original JAR cannot be referenced: a “fully portable” resources verdict then becomes partial, while unrelated verdicts remain unchanged. `--private` is still a separate license decision. The reporting command neither resolves a Modrinth file hash nor downloads a copy. A report is a theoretical assessment, not proof of a finished mod or a game run; use the existing `--jar` format to retain the explicit provenance fields. Stronger checks on embedded local licenses are applied even in Rust-format mode. Bundles now report actual candidate components by name (`bundled_maybe`), and an unread bundle is not fabricated as a dependency.

The [complete-object oracle](proof/report_diff.py) invokes the upstream Rust core unchanged. The opt-in oracle supports `--target` using upstream `Report::for_game`. The checked-in [result](proof/report-differential.json) covers 45 deterministic JARs, both games and each single-game view, plus 12 private-file cases: 123 exact JSON values or diagnostic strings, 18 equal refusals whose diagnostic wording differs, and 6 intentionally stricter local-license decisions (2 JARs × 3 views). The differential run uses a real upstream mapping in a small library for speed; `--library ./library` selects the entire corpus. No normalized-field comparison is counted as exact here.

```sh
cargo build --locked --offline --manifest-path blood/qa/rust/Cargo.toml
python3 blood/checker/proof/report_diff.py --blood blood/bin/hopper-checker --rust blood/qa/rust/target/debug/hopper-qa-oracle
```
