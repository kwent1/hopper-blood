# Hopper Blood

An experimental fork of [Hopper](https://github.com/hopper-rust/hopper) that ports the rule-based Fabric/NeoForge Java mod porter to Blood **0.0.29**. The Horizon and Sunrise SDKs and end-user native Rust mod compilation remain Rust.

**Genuine Java autoport (certified initial profile):** [Java to Horizon and Sunrise](blood/qa/autoport/AUTOPORT-CHECKPOINT.md), [stock-verified source packages](blood/artifacts/autoport/stock-verified/README.md).

**Start here:** [Blood port documentation, features, commands and limitations](blood/README.md).

**Blood-first native mod development:** [Blood Pulse](examples/blood-native/README.md), [Zoom](examples/blood-native-zoom/README.md), [Replay Studio](examples/blood-native-replay/README.md) and [Building Wand](examples/blood-native-building-wand/README.md) — canonical Blood logic, generated Rust and standard native .hmod source bundles.

**Hopper benchmark harness and preliminary pilot:** [matched native Blood and Rust workloads](benchmarks/hopper/README.md).

**Real-mod performance benchmarks:** [Anti-Bot](benchmarks/anti-bot/README.md) and [Replay Studio](benchmarks/replay-studio/README.md).

**Missing API report:** [Horizon and Sunrise](blood/reports/MISSING-API.md).

This isn't a complete replacement for the original. Working Blood components have been compiled and tested; unsupported operations explicitly delegate to Rust until parity is demonstrated. Non-executable data-only content can be packaged into a real `.hmod`; incomplete native starters are never presented as finished mods.

The original documentation, Rust implementation and MIT license are preserved: [upstream README](README.upstream.md) · [LICENSE](LICENSE). This is not an official Horizon or Sunrise project.
