#!/usr/bin/env python3
"""Original/direct generated Rust and native Blood ordered Building Wand geometry differential."""
import argparse, hashlib, json, shutil, subprocess, tempfile
from pathlib import Path
from patch_wand import shape,check,PLAN_PIN
HERE=Path(__file__).resolve().parent

def main():
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('generator',type=Path);ap.add_argument('--output',type=Path);args=ap.parse_args()
    with tempfile.TemporaryDirectory(prefix='building-wand-diff-') as td:
        root=Path(td);shutil.copytree(HERE/'upstream',root/'upstream');shutil.copytree(HERE/'logic',root/'logic');(root/'rust').mkdir();shutil.copy(HERE/'rust/probe.rs',root/'rust/probe.rs')
        check((root/'upstream/plan.rs').read_bytes(),PLAN_PIN)
        (root/'rust/shape_patched.rs').write_text(shape((root/'upstream/shape.rs').read_bytes()))
        subprocess.run([str(args.generator.resolve()),'typed-rust',str(root/'logic/building_wand_logic.blood'),str(root/'rust/wand_logic_generated.rs')],check=True)
        subprocess.run(['rustc','--edition=2024','-O','-Awarnings','--test',str(root/'rust/probe.rs'),'-o',str(root/'rust-tests')],check=True)
        subprocess.run([root/'rust-tests'],check=True)
        subprocess.run(['rustc','--edition=2024','-O','-Awarnings',str(root/'rust/probe.rs'),'-o',str(root/'rust-probe')],check=True)
        subprocess.run(['blood','--frozen','build','building_wand_probe.main','--release','--offline','-o',str(root/'blood-probe')],cwd=root/'logic',check=True)
        rust=subprocess.check_output([root/'rust-probe']);blood=subprocess.check_output([root/'blood-probe'])
        assert rust==blood, 'complete ordered output mismatch'
        rows=rust.splitlines();headers=sum(row.startswith(b'H\t') for row in rows);points=sum(row.startswith(b'P\t') for row in rows)
        assert headers==10003 and headers+points==len(rows)
        result={'shapes':headers,'position_and_range_rows':points,'ordered_rows':len(rows),'exact_bytes':len(rust),'sha256_of_exact_tsv':hashlib.sha256(rust).hexdigest(),'comparison':'original Rust vs generated Rust direct assertions; native Blood vs generated Rust full TSV byte-for-byte','boundary_cases':'four modes, both wall planes, backward and tied line axes, i32 coordinate extremes and resize wrapping, saturating u64 counts, exact 50000 and over-cap shape refusal, original order and per-point range'}
        print(json.dumps(result,indent=2))
        if args.output:args.output.write_text(json.dumps(result,indent=2)+'\n')
if __name__=='__main__':main()
