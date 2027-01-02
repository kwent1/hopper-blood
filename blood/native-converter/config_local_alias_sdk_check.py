#!/usr/bin/env python3
"""Actual exact-original starter archives and separate local-holder extension."""
import argparse,json,os,sys,tempfile,zipfile,subprocess
from pathlib import Path
from stateful_class_hook_differential import digest,invoke
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"generator/proof"))
from native_upstream_source_differential import class_stub,members,compare

def extract(lib,expected):
    lines=lib.splitlines();trim=[line.strip() for line in lines];want=[line.strip() for line in expected]
    offsets=[j for j in range(len(trim)-len(want)+1) if trim[j:j+len(want)]==want]
    assert len(offsets)==1,(want,lib)
    j=offsets[0];return "\n".join(lines[j:j+len(want)]),lines[:j],lines[j+len(want):]
def main():
    ap=argparse.ArgumentParser(description=__doc__)
    for k in ("proof","extension-proof","generator","oracle","out"):ap.add_argument("--"+k,type=Path,required=True)
    ap.add_argument("--repo",type=Path,default=Path(__file__).resolve().parents[2])
    ap.add_argument("--sdk",type=Path,default=Path("/tmp/hud-wave6-sdk"))
    ap.add_argument("--cargo",type=Path,default=Path("/workspace/shared/toolchains/rust/bin/cargo"))
    ap.add_argument("--target-dir",type=Path,default=Path("/workspace/shared/toolchains/hud-sdk-check/target"))
    a=ap.parse_args();proof=json.loads(a.proof.read_text());ext=json.loads(a.extension_proof.read_text())
    assert proof["native_sha256"]==ext["native_sha256"] and proof["backend_sha256"]==ext["backend_sha256"]
    out={"native_sha256":proof["native_sha256"],"backend_sha256":proof["backend_sha256"],"generator_sha256":digest(a.generator),"original_generator_oracle_sha256":digest(a.oracle),"targets":{}}
    fixtures=[r for r in proof["rows"] if r["kind"]=="exact"]+ext["rows"]
    with tempfile.TemporaryDirectory() as d:
        root=Path(d);jar=root/"demo.jar"
        with zipfile.ZipFile(jar,"w",zipfile.ZIP_DEFLATED) as z:
            z.writestr("fabric.mod.json",json.dumps({"schemaVersion":1,"id":"demo","name":"Demo","version":"1.0.0","environment":"client","license":"MIT"}))
            z.writestr("demo/Main.class",class_stub("demo/Main",True));z.writestr("demo/ModConfig.class",class_stub("demo/ModConfig",False))
            z.writestr("LICENSE","MIT synthetic fixture notice")
        for side in ("horizon","sunrise"):
            exact=[];extensions=[];hooks=[]
            for i,r in enumerate(fixtures):
                name=r["case"];src=r["source"];req=root/(side+"-"+name+".json")
                req.write_text(json.dumps({"target":side,"build":"newest","title":"Config local alias","url":"","license":"MIT","converted_from":"https://example.test/demo","source_code":"https://example.test/demo","source_game":"26.4.1",
                                           "java_files":[{"path":k,"text":v} for k,v in sorted(src.items())]}))
                n=root/(side+"-"+name+"-native.zip");o=root/(side+"-"+name+"-original.zip")
                nn=invoke([a.generator,"upstream-project",a.repo/"library",a.repo/"core/data",req,jar,n],a.repo,120)
                rr=invoke([a.oracle,a.repo/"library",req,jar,o],a.repo,120)
                assert nn.returncode==rr.returncode==0,(nn.stderr,rr.stderr)
                actual=members(n);reference=members(o);diff=compare(reference,actual)
                assert not any(k.endswith((".hmod",".smod",".so",".dll",".wasm",".class")) for k in actual)
                assert actual.keys()==reference.keys()
                libpath=next(k for k in actual if k.endswith("/src/lib.rs"))
                lib=actual[libpath].decode();libref=reference[libpath].decode()
                core=r["native_core"];old=r["original_core"]
                expected=core["hooks" if side=="horizon" else "sunrise"]["client_tick_post"][0]["lines"]
                assert expected
                if side=="horizon":assert any("host.set_setting(ID," in line for line in expected) and not any("TODO" in line for line in expected)
                else:assert any("TODO (Java):" in line for line in expected) and not any("host.setting_bool" in line or "host.set_setting" in line for line in expected)
                body,prefix,suffix=extract(lib,expected)
                hooks.append(f"fn tick_{i}(host:&mut dyn mod_api::ClientHost){{\n{body}\n}}")
                row={"case":name,"full_members":len(actual),"differences":diff,"exact_members":not diff,"actual_generated_hook":body}
                if r["kind"]=="exact":
                    assert not diff,(name,side,diff)
                    exact.append(row)
                else:
                    # Beyond original: verify only the admitted hook body
                    # and the explicit statement-count README can change.
                    old_lines=old["hooks"]["client_tick_post"][0]["lines"]
                    old_body,old_prefix,old_suffix=extract(libref,old_lines)
                    assert all("TODO (Java):" in l for l in old_lines)
                    assert suffix==old_suffix,(name,side,"changed unrelated hook suffix")
                    if side=="sunrise":
                        assert lib==libref and prefix==old_prefix,(name,"changed Sunrise source")
                    else:
                        # The genuine starter renderer renames the unused
                        # _host parameter and labels a now-executable block
                        # as converted. Validate these two exact adjacent
                        # wrapper-line changes, not arbitrary lib.rs edits.
                        file=old["hooks"]["client_tick_post"][0]["file"]
                        old_comment=f"// From {file}, which Hopper has no rules for:"
                        new_comment=f"// Converted from {file} by Hopper's rules: check it."
                        old_sig="fn client_tick_post(&self, _host: &mut dyn ClientHost,"
                        new_sig="fn client_tick_post(&self, host: &mut dyn ClientHost,"
                        assert sum(old_sig in line for line in old_prefix)==1
                        assert sum(old_comment in line for line in old_prefix)==1
                        expected_prefix=[line.replace(old_sig,new_sig).replace(old_comment,new_comment) for line in old_prefix]
                        assert prefix==expected_prefix and lib!=libref,(name,side,"changed unrelated hook prefix or extension missing")
                    for member in diff:
                        if member==libpath:
                            assert side=="horizon"
                        elif member.endswith("/README.md"):
                            ref=reference[member].decode();now=actual[member].decode()
                            old_count=f'Hopper converted {old["converted"]} of the {old["statements"]} Java statements'
                            new_count=f'Hopper converted {core["converted"]} of the {core["statements"]} Java statements'
                            assert ref.count(old_count)==1 and ref.replace(old_count,new_count,1)==now,(member,old_count,new_count)
                        else:raise AssertionError((name,side,"unexpected change",member))
                    row.update(original_generated_hook=old_body,original_explicit_todo=True,only_proved_hook_and_count_changed=True,
                               exact_sunrise_hook=side=="sunrise" and lib==libref)
                    extensions.append(row)
                print(side,name,r["kind"],"ZIP differences",diff,flush=True)
            work=root/side;(work/"src").mkdir(parents=True)
            api=a.sdk/side/"crates"/f"{side}-mod-api";vocab=a.sdk/side/"crates"/f"{side}-mod-vocab"/"src/host/config.rs"
            v=vocab.read_text()
            if side=="horizon":assert "fn set_setting(&self, mod_id: &str, key: &str, value: &str);" in v
            else:assert "SettingKey" in v
            (work/"Cargo.toml").write_text(f'[package]\nname="hopper-config-local-alias-{side}-proof"\nversion="0.0.0"\nedition="2024"\n[workspace]\n[dependencies]\nmod_api={{package="{side}-mod-api",path="{api}"}}\n')
            code='#![allow(dead_code,unused_variables)]\nconst ID:&str="demo";\n'+"\n".join(hooks)+"\n"
            (work/"src/lib.rs").write_text(code)
            env=dict(os.environ);env["PATH"]=str(a.cargo.parent)+":"+env.get("PATH","");env["CARGO_HOME"]="/workspace/shared/toolchains/cargo-home";env["CARGO_TARGET_DIR"]="/workspace/shared/toolchains/hud-sdk-check/target" if a.target_dir is None else str(a.target_dir)
            p=subprocess.run([str(a.cargo),"check","--offline"],cwd=work,capture_output=True,text=True,env=env,timeout=150)
            out["targets"][side]={"exact_original_rows":exact,"extension_rows":extensions,"sdk_check_passed":p.returncode==0,"source":code,"stderr":p.stderr[-2000:],"stock_config_api_sha256":digest(vocab)}
    assert out["generator_sha256"]==digest(a.generator),"generator replaced during replay"
    a.out.write_text(json.dumps(out,indent=2)+"\n")
    assert all(v["sdk_check_passed"] for v in out["targets"].values())
    assert all(r["exact_members"] for v in out["targets"].values() for r in v["exact_original_rows"])
    assert all(r["only_proved_hook_and_count_changed"] for v in out["targets"].values() for r in v["extension_rows"])
if __name__=="__main__":main()
