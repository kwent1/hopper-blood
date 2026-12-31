#!/usr/bin/env python3
"""Local developer workflow: Blood logic → tested Rust source → parity proof.

No download, no game launch, no launcher modifications. Set PATH to verified Blood 0.0.29,
Clang and the Rust toolchain first. The native package lives in mod/; the Blood source,
compiler, tests and this script stay OUTSIDE the .hmod.
"""
import argparse
import hashlib
import os
from pathlib import Path
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parent
p = argparse.ArgumentParser()
p.add_argument("--blood", default="blood")
p.add_argument("--cargo", default="cargo")
p.add_argument("--scratch", type=Path, required=True, help="Build output directory outside any project checkout")
p.add_argument("--generate-only", action="store_true", help="Check, then regenerate Rust; do not run parity corpus")
a = p.parse_args()
a.scratch = a.scratch.resolve()
a.scratch.mkdir(parents=True, exist_ok=True)
env = os.environ.copy()
env.setdefault("BLOOD_TOOLCHAIN", "local")
env.setdefault("BLOOD_JOBS", "2")
env["BLOOD_NO_VERDICT_CACHE"]="1"

def call(cmd, cwd, *, input=None, capture=False, specific_env=None):
    return subprocess.run(
        cmd, cwd=cwd, env=env if specific_env is None else specific_env,
        input=input, capture_output=capture, check=True, timeout=180
    ).stdout
def blood(cmd, folder, **kw):
    cache=a.scratch/("cache-"+folder)
    return call([a.blood,*cmd],ROOT/folder,specific_env=env|{"BLOOD_CACHE_DIR":str(cache)},**kw)

for folder in ("logic","codegen"):
    blood(["check"],folder)
    blood(["test","--engine","vm"],folder)
    if not a.generate_only:
        blood(["test","--engine","native","--release"],folder)

codegen=a.scratch/"pulse-codegen"
blood(["build","pulse_codegen.main","--release","-o",str(codegen)],"codegen")
generated=call([str(codegen)],ROOT,input=(ROOT/"logic/pulse.blood").read_bytes(),capture=True)
destination=ROOT/"mod/src/pulse.rs"
# If generation failed, subprocess check raises before the existing Rust is touched.
with tempfile.NamedTemporaryFile(dir=destination.parent,prefix=".pulse-",delete=False) as temp:
    temp.write(generated)
    new=Path(temp.name)
new.replace(destination)
print("Generated", destination.relative_to(ROOT), flush=True)
if a.generate_only:
    raise SystemExit(0)

blood_bin=a.scratch/"pulse-blood"
blood(["build","pulse_logic.main","--release","-o",str(blood_bin)],"logic")
cargo_target=a.scratch/"rust-target"
rust_env=env|{"CARGO_TARGET_DIR":str(cargo_target)}
call([a.cargo,"test","--locked","--offline","--release"],ROOT/"rust-proof",specific_env=rust_env)
call([a.cargo,"build","--locked","--offline","--release"],ROOT/"rust-proof",specific_env=rust_env)
left=call([str(blood_bin)],ROOT,capture=True)
right=call([str(cargo_target/"release/pulse-rust-proof")],ROOT,capture=True)
if left!=right: raise RuntimeError("Blood and generated Rust differ")
rows=len(left.splitlines())
assert rows==100003
print(f"PARITY OK: {rows} rows, sha256={hashlib.sha256(left).hexdigest()}",flush=True)
