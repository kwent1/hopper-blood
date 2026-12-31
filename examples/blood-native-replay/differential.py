#!/usr/bin/env python3
"""Check pinned original and generated Replay spline paths, compare native Blood."""
import argparse, json, math, os, shutil, struct, subprocess, tempfile
from pathlib import Path
from patch_spline import patched
HERE=Path(__file__).resolve().parent

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('generator',type=Path)
    ap.add_argument('--output',type=Path)
    args=ap.parse_args()
    with tempfile.TemporaryDirectory(prefix='replay-native-') as td:
        work=Path(td)
        shutil.copytree(HERE/'upstream',work/'upstream')
        shutil.copytree(HERE/'rust',work/'rust',ignore=shutil.ignore_patterns('target','spline_patched.rs','replay_logic_generated.rs'))
        shutil.copytree(HERE/'logic',work/'logic')
        (work/'rust/src/spline_patched.rs').write_text(patched((work/'upstream/spline.rs').read_bytes()))
        subprocess.run([str(args.generator.resolve()),'typed-rust',str(work/'logic/replay_native_logic.blood'),str(work/'rust/src/replay_logic_generated.rs')],check=True)
        subprocess.run(['cargo','test','--release','--locked','--offline'],cwd=work/'rust',check=True)
        rust=subprocess.check_output(['cargo','run','--release','--locked','--offline'],cwd=work/'rust',text=True).splitlines()
        probe=work/'blood-probe'
        subprocess.run(['blood','--frozen','build','replay_native_probe.main','--release','--offline','-o',str(probe)],cwd=work/'logic',check=True)
        blood=subprocess.check_output([probe],text=True).splitlines()
        assert len(rust)==len(blood)==100003
        exact=[0]*7;maxabs=[0.]*7;maxulp=[0]*7
        f=lambda v:struct.unpack('!d',v.to_bytes(8,'big'))[0]
        rank=lambda v:(~v & ((1<<64)-1)) if v>>63 else (v | (1<<63))
        for i,(left,right) in enumerate(zip(rust,blood)):
            a=list(map(int,left.split('\t')));b=list(map(int,right.split('\t')))
            assert len(a)==len(b)==8 and a[0]==b[0]==i
            for j,(u,v) in enumerate(zip(a[1:],b[1:])):
                x,y=f(u),f(v); assert math.isfinite(x) and math.isfinite(y)
                exact[j]+=u==v;maxabs[j]=max(maxabs[j],abs(x-y));maxulp[j]=max(maxulp[j],abs(rank(u)-rank(v)))
                assert abs(x-y)<=1e-9+1e-12*max(abs(x),abs(y)),(i,j,x,y)
        report={'rows':len(rust),'fields':['pos_x','pos_y','pos_z','yaw','pitch','roll','fov'],'exact':exact,'max_absolute_error':maxabs,'max_ulp_f64_after_f32_conversion':maxulp,'tolerance':'1e-9 + 1e-12 * max(abs(a),abs(b))','original_rust_vs_generated_rust':'bit-identical'}
        print(json.dumps(report,indent=2))
        if args.output:args.output.write_text(json.dumps(report,indent=2)+'\n')
if __name__=='__main__':main()
