#!/usr/bin/env python3
"""Compile the exact generated Replay archive against a locally obtained pinned Horizon SDK."""
import argparse,hashlib,subprocess,tempfile,zipfile
from pathlib import Path
HERE=Path(__file__).resolve().parent
EXPECTED={'Cargo.toml','LICENSE','NOTICE-Hopper.txt','README.md','horizon-mod.toml','src/commands.rs','src/editor.rs','src/freecam.rs','src/lib.rs','src/replay_logic_generated.rs','src/spline.rs','src/values.rs','src/view.rs'}
PIN='8b0613598b7e4636aab7d2ed41798fd613ce6bd1638e0dad4208995cfc70857b'

def main():
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('archive',type=Path);ap.add_argument('horizon_sdk_checkout',type=Path,help='Exact b7fad5b4222906033b3a3621924169e9256b1eee checkout');args=ap.parse_args()
    assert hashlib.sha256(args.archive.read_bytes()).hexdigest()==PIN
    with tempfile.TemporaryDirectory(prefix='replay-sdk-') as td:
        work=Path(td)
        with zipfile.ZipFile(args.archive) as z:
            names=z.namelist();assert set(names)==EXPECTED and len(names)==len(EXPECTED) and z.testzip() is None
            for n in names:
                p=work/n;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(z.read(n))
        sdk=args.horizon_sdk_checkout.resolve()/'crates/horizon-mod-api';assert (sdk/'Cargo.toml').is_file()
        manifest=work/'Cargo.toml';s=manifest.read_text().replace('.horizon/sdk/api/crates/horizon-mod-api',str(sdk));manifest.write_text(s+'\n[workspace]\n')
        (work/'Cargo.lock').write_bytes((HERE/'sdk-check-Cargo.lock').read_bytes())
        subprocess.run(['cargo','test','--offline','--locked'],cwd=work,check=True)
        subprocess.run(['cargo','build','--offline','--locked'],cwd=work,check=True)
if __name__=='__main__':main()
