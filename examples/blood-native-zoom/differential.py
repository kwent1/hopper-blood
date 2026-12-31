#!/usr/bin/env python3
"""Rebuild and compare three pinned Zoom scalar kernels (no game or SDK needed)."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import struct
import subprocess
import tempfile

HERE = Path(__file__).resolve().parent
REPO = HERE.parent.parent
SOURCE = HERE / 'logic' / 'zoom_logic.blood'
UPSTREAM = REPO / 'blood/generator/zoom-template/src/lib.rs'
PIN = '85ce71e25954cc8c31160f52c567cbe3ed4e871ee2c06d03254bcb61222b43ab'

def run(*args, cwd=None):
    subprocess.run(list(map(str, args)), cwd=cwd, check=True)

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('generator', type=Path, help='Built hopper-generator binary')
    parser.add_argument('--blood', default='blood')
    parser.add_argument('--rustc', default='rustc')
    args = parser.parse_args()
    assert hashlib.sha256(UPSTREAM.read_bytes()).hexdigest() == PIN
    up = UPSTREAM.read_text()
    for expression in ('const MIN: f32 = 1.25;', 'const MAX: f32 = 10.0;',
                       'const STEP: f32 = 1.25;', 'settings.level.clamp(MIN, MAX)',
                       '(*zoom * STEP.powf(steps)).clamp(MIN, MAX)',
                       'if settings.sensitivity { 1.0 / factor } else { 1.0 }'):
        assert expression in up, expression
    with tempfile.TemporaryDirectory(prefix='hopper-zoom-diff-') as td:
        work = Path(td)
        emitted = work / 'zoom_logic_generated.rs'
        run(args.generator.resolve(), 'typed-rust', SOURCE, emitted)
        shutil.copy(HERE / 'zoom_rust_probe.rs', work)
        run(args.rustc, '--edition=2024', '-O', work/'zoom_rust_probe.rs', '-o', work/'rust_probe')
        run(args.blood, '--frozen', 'build', 'zoom_probe.main', '--release', '--offline', '-o', work/'blood_probe', cwd=HERE/'logic')
        rust = subprocess.check_output([work/'rust_probe'], text=True).splitlines()
        blood = subprocess.check_output([work/'blood_probe'], text=True).splitlines()
        assert len(rust) == len(blood) == 100003
        fields = ['starting_zoom', 'wheel_zoom', 'turn']
        maxulp = [0]*3; maxabs = [0.]*3; exact = [0]*3
        for i, (x,y) in enumerate(zip(rust,blood)):
            a = list(map(int,x.split('\t'))); b = list(map(int,y.split('\t')))
            assert len(a) == len(b) == 4 and a[0] == b[0] == i
            for j,(v,w) in enumerate(zip(a[1:],b[1:])):
                # All measured values are positive finite f32; bit distance is ULP distance.
                assert 0 < v < 0x7f800000 and 0 < w < 0x7f800000
                maxulp[j] = max(maxulp[j], abs(v-w)); exact[j] += (v == w)
                f = lambda q: struct.unpack('!f',q.to_bytes(4,'big'))[0]
                maxabs[j] = max(maxabs[j], abs(f(v)-f(w)))
        report = dict(rows=len(rust), fields=fields, exact=exact,
                      max_ulp=maxulp, max_absolute_error=maxabs,
                      tolerance_ulp=2, original_rust_vs_generated_rust='bit-identical')
        print(json.dumps(report, indent=2))
        assert max(maxulp) <= 2

if __name__ == '__main__':
    main()
