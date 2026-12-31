#!/usr/bin/env python3
"""Verify a generated Rust-only native .hmod with a pinned local Horizon source checkout."""
import argparse
import json
import os
import pathlib
import shutil
import subprocess
import tempfile

here = pathlib.Path(__file__).resolve().parent
p = argparse.ArgumentParser()
p.add_argument("horizon_source", type=pathlib.Path, help="Exact Horizon source checkout b7fad5b4222906033b3a3621924169e9256b1eee")
p.add_argument("--mod", type=pathlib.Path, default=here.parent / "mod")
p.add_argument("--out", type=pathlib.Path, default=here.parent / "artifacts/blood_pulse.hmod")
p.add_argument("--offline", action="store_true", help="Require all Cargo registry dependencies already cached")
p.add_argument("--source-check", action="store_true", help="Also check and build generated adapter against the pinned source API")
args = p.parse_args()
horizon = args.horizon_source.resolve()
mod = args.mod.resolve()
out = args.out.resolve()
out.parent.mkdir(parents=True, exist_ok=True)
assert (horizon / "crates/horizon-mod-package/Cargo.toml").is_file(), "missing Horizon source tree"
cargo = ["cargo"]
offline = ["--offline"] if args.offline else []
manifest_template = (here / "Cargo.toml.in").read_text()
with tempfile.TemporaryDirectory(prefix="hopper-native-admission-") as d:
    work = pathlib.Path(d)
    admit = work / "admit"
    admit.mkdir()
    (admit / "Cargo.toml").write_text(manifest_template.replace("@HORIZON_MOD_PACKAGE@", json.dumps(str(horizon / "crates/horizon-mod-package"))))
    shutil.copyfile(here / "admission.Cargo.lock", admit / "Cargo.lock")
    shutil.copytree(here / "src", admit / "src")
    subprocess.run(cargo + ["run", "--locked"] + offline + ["--manifest-path", str(admit / "Cargo.toml"), "--", str(mod), str(out)], check=True)
    if args.source_check:
        test = work / "source-check"
        test.mkdir()
        shutil.copytree(mod / "src", test / "src")
        manifest = (mod / "Cargo.toml").read_text()
        old = '".horizon/sdk/api/crates/horizon-mod-api"'
        assert old in manifest, "expected portable SDK declaration in packaged manifest"
        manifest = manifest.replace(old, json.dumps(str(horizon / "crates/horizon-mod-api")))
        (test / "Cargo.toml").write_text(manifest)
        shutil.copyfile(here / "source-check.Cargo.lock", test / "Cargo.lock")
        for verb in ("check", "build"):
            subprocess.run(cargo + [verb, "--locked"] + offline + ["--manifest-path", str(test / "Cargo.toml")], check=True)
print(f"Validated native archive: {out}")
