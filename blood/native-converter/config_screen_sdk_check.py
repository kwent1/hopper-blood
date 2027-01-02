#!/usr/bin/env python3
"""Actual original/native starter generator + SDK source typechecks for screen route."""
import argparse,json,os,sys,tempfile,zipfile,subprocess
from pathlib import Path
from stateful_class_hook_differential import digest,invoke
from config_screen_hook_differential import cases
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"generator/proof"))
from native_upstream_source_differential import class_stub,members,compare

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--generator",type=Path,required=True)
    ap.add_argument("--oracle",type=Path,required=True)
    ap.add_argument("--out",type=Path,required=True)
    ap.add_argument("--repo",type=Path,default=Path(__file__).resolve().parents[2])
    ap.add_argument("--sdk",type=Path,default=Path("/tmp/hud-wave6-sdk"))
    ap.add_argument("--cargo",type=Path,default=Path("/workspace/shared/toolchains/rust/bin/cargo"))
    ap.add_argument("--target-dir",type=Path,default=Path("/workspace/shared/toolchains/hud-sdk-check/target"))
    a=ap.parse_args();out={"generator_sha256":digest(a.generator),"original_generator_oracle_sha256":digest(a.oracle),"targets":{}}
    with tempfile.TemporaryDirectory() as d:
        root=Path(d);jar=root/"demo.jar"
        # Scanner-only synthetic archive, not source certification. Real
        # selected source is compiled/executed in the separate JVM harness.
        with zipfile.ZipFile(jar,"w",zipfile.ZIP_DEFLATED) as z:
            z.writestr("fabric.mod.json",json.dumps({"schemaVersion":1,"id":"demo","name":"Demo","version":"1.0.0","environment":"client","license":"MIT"}))
            z.writestr("demo/Main.class",class_stub("demo/Main",True))
            z.writestr("demo/ModConfig.class",class_stub("demo/ModConfig",False))
            z.writestr("LICENSE","MIT synthetic fixture notice")
        for side in ("horizon","sunrise"):
            rows=[];hooks=[]
            for i,(name,src,pos) in enumerate(cases()):
                if not pos:continue
                key=side+"-"+name;req=root/(key+".json")
                req.write_text(json.dumps({"target":side,"build":"newest","title":"Config screen","url":"","license":"MIT","converted_from":"https://example.test/demo","source_code":"https://example.test/demo","source_game":"26.4.1",
                                           "java_files":[{"path":k,"text":v} for k,v in sorted(src.items())]}))
                n=root/(key+"-native.zip");o=root/(key+"-original.zip")
                nn=invoke([a.generator,"upstream-project",a.repo/"library",a.repo/"core/data",req,jar,n],a.repo,120)
                rr=invoke([a.oracle,a.repo/"library",req,jar,o],a.repo,120)
                assert nn.returncode==rr.returncode==0,(nn.stderr,rr.stderr)
                actual=members(n);reference=members(o);diff=compare(reference,actual)
                assert not any(k.endswith((".hmod",".smod",".so",".dll",".wasm",".class")) for k in actual)
                lib=next(v.decode() for k,v in actual.items() if k.endswith("/src/lib.rs"))
                expected="host.open_mod_settings(ID);" if side=="horizon" else "// TODO: open the mod's settings page. Sunrise has no function for it."
                assert expected in lib and "TODO (Java): client.setScreen" not in lib
                if side=="sunrise":assert "host.open_mod_settings(ID);" not in lib
                # Compare actual starter ZIP contents, then compile only the
                # generated hook body with actual pinned SDK. Leave original
                # full starter explicitly incomplete.
                start=lib.index(expected)
                # Pull the actual registration block's function from output;
                # locate exact enclosing hook by balanced Rust braces.
                # The fixture emits only literal/simple guard syntax.
                lines=lib.splitlines()
                ix=next(j for j,l in enumerate(lines) if expected in l)
                # Source generator wraps original statements in a named hook
                # and file comment. Extract exact guard/action lines via
                # matching source fragment from independent core proof shape.
                if name=="early_screen_return":
                    want=["if !host.playing() {","return;","}",expected]
                elif name=="guarded_player_then_screen":
                    want=["if host.local_player().is_none() {","return;","}","if host.playing() {",expected,"}"]
                else:want=["if host.playing() {",expected,"}"]
                trim=[l.strip() for l in lines]
                offsets=[j for j in range(len(trim)-len(want)+1) if trim[j:j+len(want)]==want]
                assert len(offsets)==1,(name,side,want,lib)
                j=offsets[0];body="\n".join(lines[j:j+len(want)])
                hooks.append(f"fn tick_{i}(host:&mut dyn mod_api::ClientHost){{\n{body}\n}}")
                rows.append({"case":name,"full_members":len(actual),"differences":diff,"exact_members":not diff,"actual_generated_hook":body})
                print(side,name,"ZIP differences",diff,flush=True)
            work=root/side;(work/"src").mkdir(parents=True)
            api=a.sdk/side/"crates"/f"{side}-mod-api"
            vocab=a.sdk/side/"crates"/f"{side}-mod-vocab"/"src/host"
            if side=="horizon":
                v=(vocab/"screens.rs").read_text()
                assert "fn open_mod_settings(&mut self, mod_id: &str) -> bool;" in v
                assert "#[access(WorldOnly)]\n    fn open_mod_settings" in v
            else:assert not any("fn open_mod_settings(" in p.read_text() for p in vocab.glob("*.rs"))
            (work/"Cargo.toml").write_text(f'[package]\nname="hopper-config-screen-{side}-proof"\nversion="0.0.0"\nedition="2024"\n[workspace]\n[dependencies]\nmod_api={{package="{side}-mod-api",path="{api}"}}\n')
            code='#![allow(dead_code,unused_variables)]\nconst ID:&str="demo";\n'+"\n".join(hooks)+"\n"
            (work/"src/lib.rs").write_text(code)
            env=dict(os.environ);env["PATH"]=str(a.cargo.parent)+":"+env.get("PATH","");env["CARGO_HOME"]="/workspace/shared/toolchains/cargo-home";env["CARGO_TARGET_DIR"]=str(a.target_dir)
            p=subprocess.run([str(a.cargo),"check","--offline"],cwd=work,capture_output=True,text=True,env=env,timeout=150)
            out["targets"][side]={"rows":rows,"sdk_check_passed":p.returncode==0,"source":code,"stderr":p.stderr[-2000:]}
    assert out["generator_sha256"]==digest(a.generator), "generator replaced during replay"
    a.out.write_text(json.dumps(out,indent=2)+"\n")
    assert all(v["sdk_check_passed"] for v in out["targets"].values())
    assert all(r["exact_members"] for v in out["targets"].values() for r in v["rows"])
if __name__=="__main__":main()
