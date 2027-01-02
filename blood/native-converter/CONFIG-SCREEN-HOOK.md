# Registered AutoConfig settings screen in a world-only callback

The genuine Rust converter capture `7bd32abe6cff8cb31a7b1e6c687d2f70f846c08c0d52d4f3e885627f02542206` contains `client.setScreen(AutoConfig.getConfigScreen(ModConfig.class, client.screen).get());`. That raw capture is incomplete/unresolved and deliberately remains unchanged. The separate custom-screen constructor capture `3f703692026d289af6b4f3ef99739cb6ed5df2a56f392756de8c978a832c6291` is likewise not admitted.

The native converter now handles a narrower, proved source graph: a complete two-file Fabric initializer and exact registered AutoConfig root with a uniquely owned nested settings object, the standard serializer, and either registration alone or an initialized private static configuration slot. The callback must have the same typed client receiver, an exact null-screen test, the actual registered class literal, and the real AutoConfig screen supplier's zero-argument get. The parent must be the current null screen or a null literal. No arbitrary constructor/parent, foreign receiver, unguarded screen replacement, unknown serializer, escaped config, or unrelated callback statement is emitted. An optional existing player-null guard and an early non-null-screen return preserve source ordering.

The source proof and existing failed Java fragment must agree exactly, as must the hook identity, statement counts, settings metadata, and full surrounding guard. This is a transactional one-statement improvement: a failed proof leaves the complete previous report unchanged. The common registration proof is shared with the existing config-read route.

The actual Horizon SDK exposes `open_mod_settings(&mut self, mod_id: &str) -> bool` as WorldOnly. It opens the current mod's own settings page over the world, not arbitrary Java screens. The native core output matches the original Hopper shared hook; the existing project generation target policy replaces its open line with the exact explicit Sunrise TODO, since Sunrise does not expose that operation. This is NOT a claim of arbitrary screen parity, a game/mod UI implementation, player launcher compilation or an installable package.

Proof:
- `config_screen_hook_tests.blood`: direct native graph, guarded output, and transaction rollback.
- `config_screen_hook_differential.py`: actual original and native folder CLI and core output, imported registered fixtures, raw captures/refusal controls, previous config-read reports, JVM source compiled/executed with independently defined recording SDK doubles, and generated native/original Rust runtime. Repeated callbacks test that the first successful open prevents a second open while a screen remains active.
- `config_screen_sdk_check.py`: actual original and native generator ZIPs and exact emitted hook source typechecked against the pinned stock target APIs. Its JAR is a synthetic scanner-only fixture; the separate JVM source harness verifies executable source behavior. The starter remains explicitly incomplete.
- Receipts: `config-screen-hook-proof.json`, `config-screen-hook-sdk.json`.

Original audit keys (partial, no blanket promotion): `core/src/convert/java.rs:1874 Translator::sets_screen`; `core/src/convert/config.rs:89 Config::new`; existing target policy `core/src/generate.rs:347 for_build`.
