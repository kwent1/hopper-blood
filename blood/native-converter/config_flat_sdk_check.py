#!/usr/bin/env python3
"""Actual original/native flat-config starter archives + exact stock SDK hooks."""
import argparse,json,os,sys,tempfile,zipfile,subprocess
from pathlib import Path
from stateful_class_hook_differential import digest,invoke
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"generator/proof"))
from native_upstream_source_differential import class_stub,members,compare
def main():
    ap=argparse.ArgumentParser(description=__doc__)
    for k in ("proof","generator","oracle","out"):ap.add_argument("--"+k,type=Path,required=True)
    ap.add_argument("--repo",type=Path,default=Path(__file__).resolve().parents[2])
    ap.add_argument("--sdk",type=Path,default=Path("/tmp/hud-wave6-sdk"))
    ap.add_argument("--cargo",type=Path,default=Path("/workspace/shared/toolchains/rust/bin/cargo"))
    ap.add_argument("--target-dir",type=Path,default=Path("/workspace/shared/toolchains/hud-sdk-check/target"))
    a=ap.parse_args();proof=json.loads(a.proof.read_text())
    out={"native_sha256":proof["native_sha256"],"backend_sha256":proof["backend_sha256"],"generator_sha256":digest(a.generator),"original_generator_oracle_sha256":digest(a.oracle),"targets":{}}
    with tempfile.TemporaryDirectory() as d:
        root=Path(d);jar=root/"demo.jar"
        with zipfile.ZipFile(jar,"w",zipfile.ZIP_DEFLATED) as z:
            z.writestr("fabric.mod.json",json.dumps({"schemaVersion":1,"id":"demo","name":"Demo","version":"1.0.0","environment":"client","license":"MIT"}))
            z.writestr("demo/Main.class",class_stub("demo/Main",True))
            z.writestr("demo/ModConfig.class",class_stub("demo/ModConfig",False))
            z.writestr("LICENSE","MIT synthetic fixture notice")
        for side in ("horizon","sunrise"):
            rows=[];hooks=[]
            for i,r in enumerate(row for row in proof["rows"] if row["positive"]):
                name=r["case"];src=r["source"];req=root/(side+"-"+name+".json")
                req.write_text(json.dumps({"target":side,"build":"newest","title":"Config root-only","url":"","license":"MIT","converted_from":"https://example.test/demo","source_code":"https://example.test/demo","source_game":"26.4.1",
                                           "java_files":[{"path":k,"text":v} for k,v in sorted(src.items())]}))
                n=root/(side+"-"+name+"-native.zip");o=root/(side+"-"+name+"-original.zip")
                nn=invoke([a.generator,"upstream-project",a.repo/"library",a.repo/"core/data",req,jar,n],a.repo,120)
                rr=invoke([a.oracle,a.repo/"library",req,jar,o],a.repo,120)
                assert nn.returncode==rr.returncode==0,(nn.stderr,rr.stderr)
                actual=members(n);reference=members(o);diff=compare(reference,actual)
                assert not any(k.endswith((".hmod",".smod",".so",".dll",".wasm",".class")) for k in actual)
                lib=next(v.decode() for k,v in actual.items() if k.endswith("/src/lib.rs"))
                core=r["native_core"]
                if side=="horizon":
                    expected=core["hooks"]["client_tick_post"][0]["lines"]
                    assert any("host." in line for line in expected) and not any("TODO" in line for line in expected)
                elif "client_tick_post" in core["sunrise"]:
                    expected=core["sunrise"]["client_tick_post"][0]["lines"]
                    assert any("TODO (Java): " in line for line in expected)
                else:
                    expected=[line.replace("host.open_mod_settings(ID);","// TODO: open the mod's settings page. Sunrise has no function for it.") for line in core["hooks"]["client_tick_post"][0]["lines"]]
                    assert any("Sunrise has no function" in line for line in expected)
                assert len(expected)>0
                if side=="sunrise":assert not any(any(m in line for m in ["host.set_setting","host.setting_bool","host.setting_f64","host.setting_choice","host.open_mod_settings","host.chat_line"]) for line in expected)
                # The actual starter embeds exactly this core projection.
                # Extract the real source body, not hand-authored SDK code.
                want=[line.strip() for line in expected];lines=lib.splitlines();trim=[line.strip() for line in lines]
                offsets=[j for j in range(len(trim)-len(want)+1) if trim[j:j+len(want)]==want]
                assert len(offsets)==1,(name,side,want,lib)
                j=offsets[0];body="\n".join(lines[j:j+len(want)])
                hooks.append(f"fn tick_{i}(host:&mut dyn mod_api::ClientHost){{\n{body}\n}}")
                rows.append({"case":name,"full_members":len(actual),"differences":diff,"exact_members":not diff,"actual_generated_hook":body})
                print(side,name,"ZIP differences",diff,flush=True)
            work=root/side;(work/"src").mkdir(parents=True)
            api=a.sdk/side/"crates"/f"{side}-mod-api"
            vocab=a.sdk/side/"crates"/f"{side}-mod-vocab"/"src/host/config.rs"
            v=vocab.read_text()
            if side=="horizon":assert "fn set_setting(&self, mod_id: &str, key: &str, value: &str);" in v and "fn setting_bool(&self, key: &str) -> Option<bool>" in v
            else:assert "SettingKey" in v
            (work/"Cargo.toml").write_text(f'[package]\nname="hopper-config-flat-{side}-proof"\nversion="0.0.0"\nedition="2024"\n[workspace]\n[dependencies]\nmod_api={{package="{side}-mod-api",path="{api}"}}\n')
            code='#![allow(dead_code,unused_variables,unused_imports,unused_parens)]\nuse mod_api::Text;\nconst ID:&str="demo";\n'+"\n".join(hooks)+"\n"
            (work/"src/lib.rs").write_text(code)
            env=dict(os.environ);env["PATH"]=str(a.cargo.parent)+":"+env.get("PATH","");env["CARGO_HOME"]="/workspace/shared/toolchains/cargo-home";env["CARGO_TARGET_DIR"]=str(a.target_dir)
            p=subprocess.run([str(a.cargo),"check","--offline"],cwd=work,capture_output=True,text=True,env=env,timeout=150)
            out["targets"][side]={"rows":rows,"sdk_check_passed":p.returncode==0,"source":code,"stderr":p.stderr[-2000:],"stock_config_api_sha256":digest(vocab)}
    assert out["generator_sha256"]==digest(a.generator),"generator replaced during replay"
    a.out.write_text(json.dumps(out,indent=2)+"\n")
    assert all(v["sdk_check_passed"] for v in out["targets"].values())
    assert all(r["exact_members"] for v in out["targets"].values() for r in v["rows"])
if __name__=="__main__":main()
