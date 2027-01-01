#!/usr/bin/env python3
"""Compile the exact config-read code against stock Horizon/Sunrise SDKs."""
import argparse,json,os,subprocess,tempfile
from pathlib import Path
from stateful_class_hook_differential import digest
def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--proof",type=Path,required=True)
    p.add_argument("--sdk",type=Path,default=Path("/tmp/hud-wave6-sdk"))
    p.add_argument("--cargo",type=Path,default=Path("/workspace/shared/toolchains/rust/bin/cargo"))
    p.add_argument("--target-dir",type=Path,default=Path("/workspace/shared/toolchains/hud-sdk-check/target"))
    p.add_argument("--out",type=Path,required=True)
    a=p.parse_args();proof=json.loads(a.proof.read_text());horizon=[];sunrise=[]
    for i,r in enumerate(row for row in proof["rows"] if row["positive"]):
        c=r["native_core"];hook="client_tick_pre" if r["event"]=="START_CLIENT_TICK" else "client_tick_post"
        h=c["hooks"][hook][0]["lines"];s=c["sunrise"][hook][0]["lines"]
        assert h and s and "host.local_player().is_none()" in s[0]
        assert any(x.strip().startswith("// TODO (Java):") for x in s)
        assert not any("host.setting_" in x or "host.set_setting" in x or "host.chat_line" in x for x in s)
        horizon.append(f"fn tick_{i}(host:&mut dyn mod_api::ClientHost) {{\n{chr(10).join(h)}\n}}")
        sunrise.append(f"fn tick_{i}(host:&mut dyn mod_api::ClientHost) {{\n{chr(10).join(s)}\n}}")
    result={"native_sha256":proof["native_sha256"],"backend_sha256":proof["backend_sha256"],"targets":{}}
    with tempfile.TemporaryDirectory(prefix="hopper-config-read-sdk-") as d:
        root=Path(d)
        for side,lines in (("horizon",horizon),("sunrise",sunrise)):
            work=root/side;(work/"src").mkdir(parents=True)
            api=a.sdk/side/"crates"/f"{side}-mod-api"
            vocab=a.sdk/side/"crates"/f"{side}-mod-vocab"/"src/host/config.rs"
            text=vocab.read_text()
            if side=="horizon":
                for method,sig in [("setting_bool","bool"),("setting_f64","f64"),("setting_choice","u32")]:
                    assert f"fn {method}(&self, key: &str) -> Option<{sig}>" in text
            else:
                for method,sig in [("setting_bool","bool"),("setting_f64","f64"),("setting_choice","u32")]:
                    assert f"fn {method}(&self, key: SettingKey) -> Result<{sig}, SettingAccessError>" in text
            (work/"Cargo.toml").write_text(f'[package]\nname="hopper-config-read-{side}-proof"\nversion="0.0.0"\nedition="2024"\n[workspace]\n[dependencies]\nmod_api={{package="{side}-mod-api",path="{api}"}}\n')
            code="#![allow(dead_code,unused_variables,unused_imports,unused_parens)]\nuse mod_api::Text;\n"+"\n".join(lines)+"\n"
            (work/"src/lib.rs").write_text(code)
            env=dict(os.environ);env["PATH"]=str(a.cargo.parent)+":"+env.get("PATH","");env["CARGO_HOME"]="/workspace/shared/toolchains/cargo-home";env["CARGO_TARGET_DIR"]=str(a.target_dir)
            p=subprocess.run([str(a.cargo),"check","--offline"],cwd=work,capture_output=True,text=True,env=env,timeout=150)
            result["targets"][side]={"ok":p.returncode==0,"returncode":p.returncode,"source":code,"stock_config_api_sha256":digest(vocab),
                "scope":"exact actual Horizon config bool/range/choice and guarded literal chat operations" if side=="horizon" else "exact preserved player guard and explicit config condition TODO only; owner-bound SettingKey reads not emitted",
                "stderr":p.stderr[-2500:]}
    a.out.write_text(json.dumps(result,indent=2)+"\n")
    assert all(r["ok"] for r in result["targets"].values())
    print("stock SDK checks passed: exact Horizon setting reads/chat; Sunrise existing player guard + TODO")
if __name__=="__main__":main()
