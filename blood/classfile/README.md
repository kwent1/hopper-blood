# hopper.classfile — JVM ClassFile analysis and JAR reading limits

A port of Hopper from Rust to **Anomaly Blood 0.0.29**, without decompiling or retaining Java instructions. The original behavior is defined by `core/src/classfile.rs`, `core/src/limits.rs`, and `meta::one_line` in Hopper; the Rust source is unchanged. The `zip` dependency is the official Blood package, pinned in `package.lock` to the corresponding tag and commit.

## Files

- `classfile.blood`: checked cursor, constant pool (including two-slot Long/Double constants, MethodHandle, Dynamic/InvokeDynamic, and module entries), references to classes and their methods/fields, text constants, NeoForge parameter signatures, visible and invisible annotations, Mixin injectors and target classes/methods, Forge/NeoForge startup, and integration mods; annotation nesting is limited to 32. Unread attributes are skipped by their exact lengths rather than by searching all bytecode for strings. `RuntimeVisibleAnnotations` and `RuntimeInvisibleAnnotations` are the two attributes read, as in Rust.
- `limits.blood`: shared remaining budgets for the directory, file count, decompression, metadata, names, names within one class, and the report. Every `name` call charges the UTF-8 byte length plus 64, and `class()` resets the per-class usage. The first limit failure is preserved. Includes a direct port of `toml_nesting` and string scanning, as well as the ZIP64 end-record check.
- `zip_limits.blood`: checks input archive size, EOCD/ZIP64, and central directory entries before library allocation; limits the entry count, name/comment/extra-field sizes to 4 KiB, total directory size, size of each decompressed entry, and aggregate usage. Nested archives must be opened with the **same** `Limits`.
- `classfile_tests.blood`: 22 differential tests against the original Rust oracle, including malformed/truncated input, name and nesting limits, string constants and references, arrays, Mixin, NeoForge parameters, and mod annotations.
- `limits_tests.blood`: 19 tests of counters, limits, TOML, stored/deflated/ZIP64 entries, comments and names, and text helpers.
- `oracle/regenerate.py`, `oracle/rust_oracle.rs.in`: reproducible local generator of class fixtures and expected results. Does not require Cargo or third-party Rust dependencies.

## Integration API

The package is `hopper.classfile`, with namespaces `hopper.classfile` (model/parser) and `hopper.limits` (limits/ZIP).

```blood
// Archive data has already been read under an external size limit.
// Errors are handled by the caller; this code intentionally does not swallow them.
fn analyze(data: [u8]) -> Vec<hopper.classfile.ClassInfo>
    fails { hopper.limits.LimitError, zip.Error, hopper.classfile.ParseError } {
    let limits = hopper.limits.Limits.default()
    let archive = hopper.limits.open(data, mut limits)?
    let classes: Vec<hopper.classfile.ClassInfo> = []
    let entries = archive.entries()
    for i in 0..entries.len() {
        if entries[i].path.ends_with(".class") {
            let bytes = hopper.limits.extract(archive, i, mut limits, hopper.limits.MAX_FILE)?
            classes.push(hopper.classfile.parse(bytes, mut limits)?)
        }
    }
    limits.check()?
    move classes
}
```

This is a minimal integration example. The original Hopper skips malformed classes according to its policy and separately converts `ParseError.message == hopper.classfile.TOO_DEEP` into `limits.stop("its annotations nest too deeply")`. The complete scanner handles recursive JARs, name filtering, metadata, class reachability, sorting, classification rules, and prevention of partial reporting. Do not return an incomplete report to the user if `limits.check()` fails.

Methods:
- `Limits.default()`, `Limits.check() fails {LimitError}`, `Limits.stop(mut l, what)`, `Limits.class(mut l)`, `Limits.name(mut l, text) -> bool`, `Limits.report(mut l, length) -> bool`.
- `hopper.limits.open(raw, mut limits) -> zip.Archive`, `extract(archive, index, mut limits, max) -> Vec<u8>`, `extract_metadata(archive, index, mut limits) -> Vec<u8>`; all three declare `LimitError` and `zip.Error` failures.
- `zip.Archive.entries()` returns a borrowed slice, `zip.Entry.path` is the directory entry's name, and `archive.find(name)` returns the index as an `Option<u64>`. The `entry_name(raw)` function performs lossy UTF-8 conversion; see the ZIP limitations below.
- For a custom streaming implementation, `opening_begin/end`, `check_field`, `end_record`, `finish_open`, `read`, `unpack_ceiling`, `metadata_ceiling`, `unpack`, and `metadata` are available. `unpack` and `metadata` expect **already bounded decoder output**; `packed` has already been deducted through `read`. These functions do not read the stream themselves.

## Verification

From the package directory, using Blood 0.0.29 and Clang and LLD 19 for native tests:

```sh
blood check
blood lint
BLOOD_NO_VERDICT_CACHE=1 blood test --engine vm
BLOOD_NO_VERDICT_CACHE=1 blood test --engine native
```

Verified on Linux x86-64: `check` succeeded, `lint` reported 0 warnings, **41 tests ran and passed on the VM**, **41 tests ran and passed natively**, and no tests were skipped or refused. The tests do not require network access once the pinned dependency is available. To independently verify the 22 differential tests:

```sh
python3 oracle/regenerate.py /path/to/original/hopper --out /tmp/classfile_tests.generated.blood
cmp classfile_tests.blood /tmp/classfile_tests.generated.blood
```

The oracle uses the original classfile.rs directly through a module attribute. Its minimal wrapper reproduces the class/name counters and `meta::one_line`, without ZIP or Cargo. Oracle output becomes assertions against all eight public ClassInfo fields or the exact ParseError message, as well as the remaining counters. Regeneration produced a **byte-for-byte match**. Rust 1.88+ is required because the source uses stabilized let chains. The actual verification used Rust 1.85.1 with let-chain support explicitly enabled only for the oracle (`--legacy-let-chains`). This is not a full run of the original Hopper.

## Differences and remaining limitations

1. **The ZIP adapter is not equivalent to Rust's Counted<Read+Seek>.** The official Blood `zip.Archive` builds the directory and holds compressed entries in memory. The preflight limits input to 256 MiB and bounds fields before creating the archive, after which the library validates metadata and CRC. The directory counter charges the size of EOCD, ZIP64, and the central directory, rather than every actual Rust ZIP `Read` call, including repeated reads. Archive-opening costs and some error paths may differ. On decompression failure, compressed bytes already read are counted, but the library does not expose the amount of partial, unsuccessful output.
2. ZIP preflight requires an unambiguous EOCD at the end of the buffer, including its declared comment, or before zero padding. Unambiguous trailing zeros after EOCD are accepted; searching for them is limited by the directory budget. Ambiguous alternatives are not supported. `zip.Archive` is stricter than Rust zip about invalid UTF-8 names, duplicates, overlapping headers, and CRC. The lossy `entry_name` helper handles supplied raw bytes but cannot intercept a name rejected by the library itself. Compression methods unsupported by the library are rejected. Exact parity would require a separate streaming ZIP parser rather than removing the protective checks.
3. A large signed `META-INF/MANIFEST.MF` is read as a prefix of at most 64 KiB: stored entries use the required slice, and DEFLATE uses the bounded `std.compress.deflate.inflate_prefix_into` decoder with accounting for the compressed bytes actually consumed. As with Rust's `Read::take`, the unread tail is not decoded and its full CRC is not verified. Full decompression of other metadata is bounded by its declared size before decoding. This is stricter than Rust, which checks observed bytes and reads up to the limit plus one. The TOML depth limit is preserved.
4. There is no exhaustive byte-for-byte comparison against all real Java/JAR classes and Unicode versions. Blood and Rust may have different Unicode tables; the library's lossy UTF-8 behavior matches the tested fixtures but is not claimed to be identical for every malformed byte sequence. Rust Hopper itself does not use a dedicated JVM Modified UTF-8 decoder; both implementations use lossy UTF-8.
5. Windows, macOS, Wasm, and the full Hopper CLI have not been tested here. Blood remains under development before 1.0; the separate integration QA results are documented in qa/README.md. Tests on real mods are still needed.

See the [zip 0.0.29 guide](https://github.com/anomalyco/blood/blob/v0.0.29/pkg/zip/README.md) and the [Blood 0.0.29 guide](https://github.com/anomalyco/blood/blob/v0.0.29/docs/guide/language.md).
