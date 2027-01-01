# Shared HUD drawing scope bridge

This extends the existing deterministic owned HUD translation rule. It continues to require the known Fabric HudElementRegistry callback, exact imported types and a closed-world nested static utility class.

- Uses the original Graphics adapter's `horizontal_line`, `vertical_line`, `outline`, `enable_scissor`, `disable_scissor`, and `contains_point_in_scissor`; each takes the same arguments as in the original class writer.
- Tracks independent clip and matrix stack depths. Both must finish balanced. Nested branch arms inherit the enclosing depths but cannot consume a parent's pushes or change its matrix in place. They must balance their own pushes. A single unproved shared effect, unknown receiver, underflow, escaping branch or malformed sequence retains the callback as Java TODO.
- Uses the same scoped Graphics object for window dimensions and font measurement, including exact private static singleton aliases, direct known Minecraft singleton calls and typed Client/Window parameters in admitted helpers. Uses original zero-sized `classes::Client` and `classes::Font` proxies, not invented game methods.
- A unique earlier drawing helper in the same nested static class is callable by its qualified or unqualified name. A helper cannot leave its pose/clip state open or mutate unowned graphics. No arbitrary recursion, forward calls, overloads, foreign receivers or unproved inheritance. Single-argument scale is admitted only for a proven literal.

## Evidence

Blood 0.0.29 compiler check and eight focused VM tests passed (four new tests, four existing owned HUD regression tests). Actual release standalone Blood converter compared with the original Rust Hopper CLI: 5/5 source fixtures emit all 28 callback statements, four exact Horizon JSON hook blocks. Both targets' emitted Rust bodies and class modules compiled and executed with overflow checking against the **unchanged original Graphics adapter templates** and a deterministic recording host double: all five traces matched original Hopper's emitted Rust on each target. All five original Java fixture classes also compiled and executed under OpenJDK 21's source launcher with a recording Java host double. The 17 drawing records matched both Rust target transcript hashes, including clipping, pose, window and font measurements. Nine adversarial inputs stayed wholly inert. All five actual emitted source/class groups also passed Cargo check against both Horizon source snapshot b7fad5b4222906033b3a3621924169e9256b1eee and Sunrise source snapshot 814d486a73389a36d02a4e5b1e04e43edd13a439 using Rust 1.101.0 (ten source/target typechecks). This is not a game or SDK package-admission proof. See `hud-scope-wave-proof.json`.

Reproduce:
```sh
cd blood
blood test converter --offline --engine vm -k "HUD scope wave"
blood build hopper.apps.converter.main --release -o /tmp/hud-convert
python3 converter/hud_scope_wave_proof.py --blood /tmp/hud-convert --rust-hopper /path/to/original/hopper
```
The JVM check is independently reproducible with `python3 converter/hud_scope_wave_jdk.py`. The same JSON corpus may be replayed through the integrated native Java front door. Optional `--sdk-horizon` and `--sdk-sunrise` run an additional real source-level Cargo check against local SDK snapshot directories.

The original Graphics adapters remain responsible for renderer operations and represent the original project's target semantics, not all of Minecraft's rendering behavior. Hard limits still apply to parser size, nesting, class methods and scope depths.
