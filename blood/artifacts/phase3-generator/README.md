# Complete recipe payloads and a native Rust source example

Two content-only archives are real MIT Modrinth releases converted using the bounded Blood generator. Every original recipe is present and byte-for-byte unchanged. Original MIT notices are retained, authors and publication URLs are included in each manifest. These are not claims of gameplay testing.

| Archive | Official pinned Horizon admission | SHA-256 |
|---|---|---|
| craftable_items_complete.hmod | Package::read + Content::read: 125 resources, 0 blocks | bf87f058cd15fac8532de97ded39d257975935bbfcfcb59e978051e7cba74c8a |
| classic_notch_apple_complete.hmod | Package::read + Content::read: 1 resource, 0 blocks | 3f15577826bbf2d496c45b810cbee8a3b2c3010f9ac2797272aa8aaa17b29d6c |
| blood_pulse_generator.hmod | Package::read + native Bundle::read; generated pulse.rs exactly matches existing tested proof | bcd92db6a5c401c62cde56c2bd0527d45089a1b2ebe1f66c4d6f5c271e8077e4 |

Original Craftable Items 1.9.0 (BadutZY), MIT: [project](https://modrinth.com/mod/craftable-items-mod), [publication jar](https://cdn.modrinth.com/data/5UBsskoI/versions/iiOKh7b4/craftable-items-1.9.0.jar), SHA-512 1c42ff7e69cfa7b589b0a5bb6a0591cb2e94929fb40d6bc5b250b23bb03a73a3b12a2161b88e06102cb671359a739a5b4b5e54953fe7c78a497904896e68e2f3. All 125 recipes, including 242 distinct vanilla item-model IDs and two vanilla tags, are preserved. The original 1200×1200 icon exceeds Horizon's bound; the first-party Blood image library resized it to 512×512. Original icon SHA-256 fc56926e44e2b061652c2723aab492054cf232df9c266844fd0ced5c49b90801; resized icon SHA-256 e258dd6230deb7c5da4d41f6c6e570a618a5305ff193a8d999540c2980fefc17. The original icon and its MIT notice are separately preserved here as provenance, not inside the installable archive.

Original Classic Notch Apple Recipe (levls), MIT, release 1.0.0+26.2: [project](https://modrinth.com/mod/classic-notch-apple-recipe), [publication jar](https://cdn.modrinth.com/data/htlRe60h/versions/K4FTGkda/classic-notch-apple-recipe-1.0.0%2Bmc26.2-26.3.jar), SHA-512 e5b510b56664e461a11e14f306e829089448846e0e388767c996276426208d46954420dfee885720719aa68f2923bb60c9bc1ab681c6a178b8b4351e0fe54b23. One original recipe and its original icon and notice are byte-identical. Original publication lists 26.2/26.3; the archive was admitted at pinned Horizon 26.4.1, not gameplay tested there.

Both full conversions refuse omitted resources, unsafe paths, unrecognized code, unexpected external dependency/loader effects, conflicting secondary license metadata, nonstandard MIT grant/conditions, wrong source hashes and unknown item identifiers. The catalog is generated from official vanilla client 26.4.1 (SHA-1 c51ee711a01fe08367403248f57ab6be85b372ac): 1,686 item model identifiers and 241 nonempty item tag identifiers; no Mojang assets/recipes are included. Static identifier evidence is not proof of full in-game registry validation.

Pulse is an original demonstration of author-side Blood-to-Rust source generation, not a Java mod port. The .hmod contains only normal Rust source/Cargo manifest, Horizon manifest, MIT notices; the previous proof checked the same generated Rust and exact SDK hook adapter. No Blood compiler is required by the end player. It is not a precompiled library and was not launched.

## Zoom v3.1.0 native source package

zoom_blood_native.hmod (SHA-256 537afbd3482d5536cf9145b46980afc510d084e6251e01959476ce5b11ffdd64): real upstream MIT Zoom adapter, unchanged SDK hooks and original icon/language/MIT notice, three scalar functions generated from canonical Blood by the typed Rust emitter. ZIP contents: Cargo.toml, LICENSE, NOTICE-Hopper.txt, assets/zoom/lang/en_us.json, horizon-mod.toml, icon.png, src/lib.rs, src/zoom_logic.rs. Official pinned Horizon Package::read and index::native::Bundle::read admit it. Actual extracted Rust builds against exact pinned SDK; 8/8 original tests pass. Native Blood versus generated Rust 100,003 × 3 outputs bit-identical. See [provenance/verification](../../../examples/blood-native-zoom/README.md). Native source only: no gameplay or native loader test. The upstream ID remains zoom; do not install alongside original Zoom.
