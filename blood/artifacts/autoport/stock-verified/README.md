# Stock-verified Java-to-native source packages

These are **source-only** packages generated automatically from the same authored MIT Fabric Java guard fixture, not arbitrary Java mods. The native Blood autoport command verified source and JDK class bytes, accounted for the complete strict admitted source profile, emitted the target SDK Rust hook, and the genuine official stock tool checked and built the exact generated project. No original Java class, Blood compiler/runtime, SDK binary, or compiled mod binary is shipped inside either package. The user-side native launcher still compiles Rust. Actual gameplay and registry publication/signing are not claimed.

| Package | SDK | Official checks | SHA-256 |
|---|---|---|---|
| `guard-horizon.hmod` | Horizon `b7fad5b4222906033b3a3621924169e9256b1eee` (26.4.1) | stock source `check --uses`, `build`, exact-build `fits` succeeded | `5b2035130583ab0d6f8cc3bea37e3676b3c292c17cb02303ed566daeb64c334d` |
| `guard-sunrise.smod` | Sunrise `814d486a73389a36d02a4e5b1e04e43edd13a439` (26.3) | stock source `check --uses`, `build`, exact-build package `check` succeeded | `f3bf67649e6fad15aaa1ed75ad80d23cd5ac950a3f956d6656a6ea639baa77bb` |


Both target SDKs specify Rust 1.99.1. The Sunrise package adds only stock-generated schema-3 `uses.json` to the nine immutable source candidate entries. Horizon adds stock-generated Cargo.lock and schema-1 `uses.json`; all nine original source/manifest/notice entries remain byte-identical. See the [independent QA](../../../qa/autoport/README.md), [Sunrise production proof](../../../qa/autoport/sunrise-production/README.md) and [generator](../../../generator/AUTOPORT.md).

## Modern Fabric SDL key profiles

The four following packages are entirely automatically produced from authored synthetic MIT Java fixtures compiled using checksum-verified JDK 25 against the **actual** official Minecraft 26.3 / 26.4.1 and Fabric API JARs. The source uses current `KeyMappingHelper.registerKeyMapping`, `InputConstants.KEY_O` (SDL scan code 18, not GLFW 79). Whole-source AST and symbolic JVM coverage reject extra behavior. Exact target-specific key registration and Sunrise key-handle consumption are emitted without hand-editing. Both stock toolchains separately compiled and fit-checked the generated source, and independent SDK factory/dispatch traces match the JVM fixture (15 events for single, 25 for multi, per target), including key retention when player absent and consumption on return. These are controlled host traces, not in-game gameplay.

| Stock source package | SHA-256 |
|---|---|
| `key-horizon.hmod` | `4d7cd582f592c6a50d8a790b3c39bd518cc1b44e5b4b0bb67a973d3d18201311` |
| `key-multi-horizon.hmod` | `fe530fd9e1e3ae74821db98621b54f2576f5f0fcf7a337d6310f63560522036c` |
| `key-sunrise.smod` | `3f186dc0c5a2bacd62a223acde7df5500db9a381ec046fd9cd82588b59a184b4` |
| `key-multi-sunrise.smod` | `d671a2e2cac15c93e11bd16e10a75cc390d738a72c80b23cd99fe518b345b003` |

See [actual signed SDK traces](../../../qa/autoport-wave2/README.md), [key generator](../../../generator/AUTOPORT-KEY.md) and [stock proofs](../../../cli/AUTOPORT-STOCK.md). Raw source candidates remain separate. No arbitrary mod support, in-game validation, or official registry publication is claimed.
