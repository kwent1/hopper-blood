# Hopper Blood — experimental migration (part 3/4)

Part 3 adds the native CLI, generator, browser, HTTP server, survey adapter and Hopper benchmark harness on top of the parser/checker and converter layers. Stock Rust remains the reference and the standard player-side Horizon/Sunrise compiler. The final part adds the remaining audit, examples and proof corpus and restores the complete documentation.

Blood 0.0.29 is pinned. From the repository root, use `bash blood/verify.sh` and `bash blood/build.sh`; exact checks and boundaries are documented in the individual package READMEs. Source-only `.hmod`/`.smod` packages do not establish gameplay parity. Partial conversion remains TODO, never silently advertised as complete.

The foundation review corrections, native checker/source wrappers, and [first-part tested evidence](reports/part1-review/README.md) from PR #447 are preserved in this cumulative branch.
