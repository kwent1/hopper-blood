# Stock-verified Java-to-native source packages

These are **source-only** packages generated automatically from the same authored MIT Fabric Java guard fixture, not arbitrary Java mods. The native Blood autoport command verified source and JDK class bytes, accounted for the complete strict admitted source profile, emitted the target SDK Rust hook, and the genuine official stock tool checked and built the exact generated project. No original Java class, Blood compiler/runtime, SDK binary, or compiled mod binary is shipped inside either package. The user-side native launcher still compiles Rust. Actual gameplay and registry publication/signing are not claimed.

| Package | SDK | Official checks | SHA-256 |
|---|---|---|---|
| `guard-horizon.hmod` | Horizon `b7fad5b4222906033b3a3621924169e9256b1eee` (26.4.1) | stock source `check --uses`, `build`, exact-build `fits` succeeded | `5b2035130583ab0d6f8cc3bea37e3676b3c292c17cb02303ed566daeb64c334d` |
| `guard-sunrise.smod` | Sunrise `814d486a73389a36d02a4e5b1e04e43edd13a439` (26.3) | stock source `check --uses`, `build`, exact-build package `check` succeeded | `f3bf67649e6fad15aaa1ed75ad80d23cd5ac950a3f956d6656a6ea639baa77bb` |


Both target SDKs specify Rust 1.99.1. The Sunrise package adds only stock-generated schema-3 `uses.json` to the nine immutable source candidate entries. Horizon adds stock-generated Cargo.lock and schema-1 `uses.json`; all nine original source/manifest/notice entries remain byte-identical. See the [independent QA](../../../qa/autoport/README.md), [Sunrise production proof](../../../qa/autoport/sunrise-production/README.md) and [generator](../../../generator/AUTOPORT.md).
