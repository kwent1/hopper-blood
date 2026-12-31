#!/usr/bin/env python3
"""Compile exact generated Building Wand archive against a locally obtained pinned Horizon SDK."""
import argparse,hashlib,subprocess,tempfile,zipfile
from pathlib import Path
HERE=Path(__file__).resolve().parent
EXPECTED={'Cargo.toml','LICENSE','NOTICE-Hopper.txt','README.md','horizon-mod.toml','src/client.rs','src/config.rs','src/gui.rs','src/lib.rs','src/net.rs','src/plan.rs','src/server.rs','src/shape.rs','src/wand_logic_generated.rs','src/world.rs','assets/building_wand/items/building_wand.json','assets/building_wand/lang/en_us.json','assets/building_wand/lang/es_es.json','assets/building_wand/models/item/building_wand.json','assets/building_wand/textures/item/building_wand.png','data/building_wand/horizon/creative_tab/tools.json','data/building_wand/horizon/item/building_wand.json','data/building_wand/recipe/building_wand.json'}
PIN='13c7657be316f0f3590e8e0b283a8282dad492c88857915f9079c749a767066b'

def main():
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('archive',type=Path);ap.add_argument('horizon_sdk_checkout',type=Path,help='Exact b7fad5b4222906033b3a3621924169e9256b1eee checkout');args=ap.parse_args()
    assert hashlib.sha256(args.archive.read_bytes()).hexdigest()==PIN
    with tempfile.TemporaryDirectory(prefix='wand-sdk-') as td:
        root=Path(td)
        with zipfile.ZipFile(args.archive) as z:
            names=z.namelist();assert set(names)==EXPECTED and len(names)==len(EXPECTED) and z.testzip() is None
            for n in names:
                p=root/n;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(z.read(n))
        sdk=args.horizon_sdk_checkout.resolve()/'crates/horizon-mod-api';assert (sdk/'Cargo.toml').is_file()
        manifest=root/'Cargo.toml';s=manifest.read_text().replace('.horizon/sdk/api/crates/horizon-mod-api',str(sdk));manifest.write_text(s+'\n[workspace]\n')
        (root/'Cargo.lock').write_bytes((HERE/'sdk-check-Cargo.lock').read_bytes())
        subprocess.run(['cargo','test','--offline','--locked'],cwd=root,check=True)
        subprocess.run(['cargo','build','--offline','--locked'],cwd=root,check=True)
if __name__=='__main__':main()
