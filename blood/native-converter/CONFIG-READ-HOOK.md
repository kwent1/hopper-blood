# Source-owned config read conditions

The existing source-owned Cloth Config proof now serves a bounded read-only
callback profile. It addresses eight actual original converter capture
families `ed3558e25c`, `625fa6dca0`, `a4d5d589bc`, `fcd47234c5`,
`6610e962da`, `b1e5ca1189`, `e17cde4905`, `7acf23d7b3`.
Their captured static config slot is not actually initialized, and the
captured library imports/public filenames are not valid standalone Java.
The route continues to refuse these raw captures. The valid counterparts
preserve the exact read conditions and chat action, supply real explicit
imports and filenames, register the exact config class with the standard
Gson serializer, and initialize a single private static config slot from its
exact standard getter before registering the callback. They preserve an
explicit player-null early-return guard. The valid complete source and the
raw captures are both retained in the runtime receipt.

The root and uniquely owned fresh nested configuration schema is shared with
the prior verified config alias write route. The installer has one exact
standard config registration, one initialization of the private static
config slot, and one direct Fabric tick registration. The slot is never
reassigned or escaped; field uses outside its exact initializer and closed
read-only callback are refused. The standard direct AutoConfig holder chain
requires the canonical imported class receiver and exact config class
literal. The static wrapper getter and a private nested bool's trivial
public getter are exact source method identities. When external holder
generic return types cannot be fully inferred, the recognized standard
holder chain fixes the root type, and only a unique public source field of
that exact class may be selected. No arbitrary method is evaluated or
translated by matching a spelling alone.

Supported reads include the initialized static slot or its exact class
qualification, the exact static config getter, the standard direct holder
chain, nested boolean fields and their proved trivial getters. Integer
range reads require the actual standard BoundedDiscrete annotation, finite
exact int bounds, default within range and existing prior settings metadata
with the exact key, bounds, default and unit step. Enum reads require a
resolved source enum field, inert supplied constants, exact initializer and
metadata labels/default/indices; the compared enum constant must resolve to
that same source enum identity. Both directions of the scalar comparison
are supported. Nested boolean settings reuse the earlier schema and append
the original metadata without replacing existing root settings. Duplicate
or colliding keys and mismatched metadata refuse.

The initial callback profile consists of one real player presence
early-return guard followed by one proved config condition and exact
source-resolved literal system-chat message to the callback's client player.
The original already-emitted player guard must match byte-for-byte; only the
exact AST conditional source TODO can be replaced. Entire previously typed
report prefixes and unrelated hook/class/variable/setting projections are
not overwritten. Horizon gets the proved string-keyed settings reads and
literal chat line. Sunrise keeps the actual original player guard followed
by the explicit Java condition TODO: the real SDK uses registered
owner-bound SettingKey values for settings, not Horizon name strings.
No new Sunrise settings operation is claimed.

The profile assumes ordinary valid registered configuration values and the
proved fresh owning nested instance (not externally replaced by aliases, a
malformed persisted null or a wrong enum value). Runtime fixtures exercise
registered boolean/range/choice values with both present and absent players;
there is no claim of arbitrary Java exceptions, malformed config files,
external mutation or actual game deployment.

## Reproduction

```sh
python3 blood/native-converter/config_read_hook_differential.py \
 --native /path/to/hopper-blood --backend /path/to/hopper-converter \
 --prior /path/to/previous/hopper-blood --prior-backend /path/to/previous/hopper-converter \
 --rust /path/to/unchanged/original/hopper --oracle /path/to/original/owned-reference \
 --rustc /path/to/rustc --java /path/to/java \
 --out /tmp/config-read-hook-proof.json
```

The harness compares actual original and native CLI and complete core
projections, including configuration metadata, Horizon/Sunrise hooks,
class/variable outputs and source statement counts. Ten positive fixtures
include the eight capture conditions, the exact wrapper getter and reversed
bounded range on START_CLIENT_TICK, and explicit negative controls cover
ownership/initialization, source identity, wrong guard/receiver/import,
metadata, extra effects and unresolved raw captures. The real Java files
are compiled on a JVM with minimal standard API stubs and actual config
registration; generated original and native Rust callbacks use a
deterministic host-state observer. Every tick observes config values,
player presence and chat count/text; no read route is allowed to persist a
setting. Stock SDK type-checks use the actual emitted Horizon operations and
the Sunrise preserved guard/TODO projection.

## Final integrated measurements

`config-read-hook-proof.json` records integrated CLI SHA-256
`56af73d002cc6a517a19af5c08b2903de08179e837e3c59cc3738aa11b50be0b`
and backend SHA-256
`dc62b316d0980ebec8412fb30bbf8f1ef2bdebe72e8c8fa38ad6018ae53f09a0`.
All ten imported/initialized valid fixtures have exact original default
CLI and full core reports: 4/4 source operations instead of the prior 2/3,
five original settings, full Horizon code and the exact preserved Sunrise
player guard with its configuration condition TODO. Actual JVM, native
generated Rust and original generated Rust agree over 50,010 observations
(5,001 per fixture). All 31 negative/control full prior CLI/core reports
remain unchanged, including the eight exact unresolved raw source captures.

`config-read-hook-sdk.json` records successful compilation of all ten
actual emitted Horizon setting bool/f64/choice and guarded literal-chat
hooks against the stock Horizon SDK. The actual stock Sunrise SDK compiles
the preserved player guard and explicit Java TODO-only projection. The
actual distinct owner-bound Sunrise SettingKey signatures are verified;
no functioning Sunrise config read or in-game deployment is claimed.

`config-read-hook-regression.json` records all 77 previous standalone,
nested, cross-stateful, multifile and linked source full reports unchanged;
all 10 previous exact original reports remain exact. The 18 previous
config persistence and 21 previous alias CLI/core reports are unchanged,
and all previous positive config projections remain original-exact. The
three prior config alias JVM/native/original generated Rust runtime cases
were re-executed and matched all 15,003 observations. The seven focused
native tests passed (three prior alias plus four new read tests, including
the exact prior guard and metadata mismatch rollback).
