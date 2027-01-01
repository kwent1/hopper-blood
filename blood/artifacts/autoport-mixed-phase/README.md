# Authored official-classpath mixed START/END source-only stock fixtures

These synthetic MIT fixtures compile actual JDK25 official API classpaths,
with independently certified whole-source and original JVM pre/post identity.
The authentic stock tools check/build ordinary Rust source; the player still
uses the Rust launcher compiler. No embedded binary, in-game proof or
registry release.

| Stock package | Bytes | SHA-256 |
|---|---:|---|
| [pre-then-post.smod](pre-then-post.smod) | 7073 | `cf11e42073e4937c213ea7eaf8b4afdde886f7abf480e031ac15db206ab5032d` |
| [post-then-pre.smod](post-then-pre.smod) | 7076 | `23c17494272949c0da43d97506edadf1509ecf4026bac5d00ab44c2ab9220465` |
| [mixed-max.smod](mixed-max.smod) | 7164 | `4ca7e282d1fd5b840ce9edff517301d8cb44fbfd8020274679d070dba98531b9` |
| [post-then-pre.hmod](post-then-pre.hmod) | 9880 | `91adf81c2f7ba78541666e6db3e26187ae92335f20ff1b5de0ede834949227ed` |

[Whole-source/JVM/trace proof](../../generator/proof/autoport-mixed-phase-results.json),
[combined event contract](../../generator/proof/autoport-mixed-phase-event-contract.json),
[actual Sunrise stock fit](../../generator/proof/autoport-mixed-phase-stock-sunrise-results.json),
[actual Horizon stock fit](../../generator/proof/autoport-mixed-phase-stock-horizon-results.json).
