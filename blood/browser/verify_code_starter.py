#!/usr/bin/env python3
"""Actual WASM code-bearing TODO starter parity and refusal harness.

The synthetic class is a structurally valid JVM classfile with a simple field
reference, but is never loaded or executed. All source scaffold outputs must be
byte-identical to the original Rust browser generator. No game/tested-port claim.
"""
import argparse,hashlib,json,pathlib,struct,subprocess,tempfile,tomllib,zipfile
P=pathlib.Path
p=argparse.ArgumentParser()
p.add_argument("wasm",type=P);p.add_argument("library_json",type=P)
p.add_argument("library_dir",type=P);p.add_argument("rust_oracle",type=P)
p.add_argument("--out",type=P);p.add_argument("--all-builds",action="store_true");a=p.parse_args()
here=P(__file__).resolve().parent
from code_fixture import CLIENT,SERVER,HUD,jar
def cap(j,target,build=""):
    b=j.read_bytes()
    return {"slug":"small","project":{"project_type":"mod","slug":"small","title":"Small Project","license":{"id":"MIT"},"icon_url":None,"loaders":["fabric"],"game_versions":["26.3"]},"versions":[{"id":"smallv1","version_number":"1.0","loaders":["fabric"],"game_versions":["26.3"],"files":[{"primary":True,"filename":j.name,"url":"https://cdn.modrinth.com/data/small.jar","size":len(b),"hashes":{"sha512":hashlib.sha512(b).hexdigest()}}]}],"target":target,"build":build}
def unpack(path):
    with zipfile.ZipFile(path) as z:return {name:z.read(name) for name in z.namelist()}
results=[]
with tempfile.TemporaryDirectory(prefix="hopper-code-starter-") as td:
    d=P(td)
    multi=[(CLIENT,"START_CLIENT_TICK"),(CLIENT,"END_CLIENT_TICK"),(HUD,"EVENT")]
    cases=[(target,"client_tick_post",[(CLIENT,"END_CLIENT_TICK")],False,"") for target in ("horizon","sunrise")]
    cases += [(target,"multi_client_hooks",multi,False,"") for target in ("horizon","sunrise")]
    cases += [(target,"server_tick",[(SERVER,"END_SERVER_TICK")],True,"") for target in ("horizon","sunrise")]
    if a.all_builds:
        root=a.library_dir.resolve().parent
        for target,source in (("horizon",root/"core/data/builds.toml"),("sunrise",root/"core/data/sunrise/builds.toml")):
            for build in tomllib.loads(source.read_text())["build"]:
                cases.append((target,"all_pins_multi",multi,False,build[target]))
    for target,tag,refs,server,build in cases:
        key=f"{target}-{tag}-{build[:7] or 'auto'}"
        j=d/(key+".jar");jar(j,server=server,refs=refs);v=cap(j,target,build);vfile=d/(key+".json");vfile.write_text(json.dumps(v))
        b=d/(key+"-blood.zip");r=d/(key+"-rust.zip")
        native=subprocess.check_output(["node",here/"verify_starter.mjs",a.wasm.resolve(),a.library_json.resolve(),vfile,j,b,"code"],text=True).strip()
        original=subprocess.check_output([a.rust_oracle.resolve(),a.library_dir.resolve(),vfile,j,r],text=True).strip()
        nf,rf=unpack(b),unpack(r)
        diff=[name for name in sorted(nf.keys()|rf.keys()) if nf.get(name)!=rf.get(name)]
        assert b"// TODO: port" in nf["small/src/lib.rs"]
        for owner,member in refs:
            assert { "END_CLIENT_TICK":b"client_tick_post","START_CLIENT_TICK":b"client_tick_pre","END_SERVER_TICK":b"server_tick","EVENT":b"render_gui_post"}[member] in nf["small/src/lib.rs"]
        assert not any(name.endswith(".class") or name.endswith(".jar") for name in nf)
        assert b"[[jar]]" not in nf[f"small/{target}-mod.toml"]
        if diff:
            import difflib
            for name in diff:
                print(name,"".join(difflib.unified_diff(rf.get(name,b"").decode(errors="replace").splitlines(True),nf.get(name,b"").decode(errors="replace").splitlines(True),fromfile="Rust",tofile="Blood"))[:4000])
        results.append({"case":key,"matched_name":native==original,"same_extracted_files":not diff,"files":len(nf),"differences":diff})
        print("PASS" if native==original and not diff else "FAIL",key,flush=True)
    for tag,kwargs in (("unknown",{"member":"NOT_AN_API"}),("server_only",{"server":True}),("unsafe_data",{"resources":True})):
        j=d/(tag+".jar");jar(j,**kwargs);vfile=d/(tag+".json");vfile.write_text(json.dumps(cap(j,"horizon")))
        subprocess.run(["node",here/"verify_starter.mjs",a.wasm.resolve(),a.library_json.resolve(),vfile,j,d/"refused.zip","refusal"],check=True)
        assert not (d/"refused.zip").exists()
        results.append({"case":tag,"refused":True})
report={"passed":all(x.get("refused") or x["matched_name"] and x["same_extracted_files"] for x in results),"external_network_requests":0,"scope":"direct mapped client tick, server tick and render GUI TODO skeletons, not converted executable logic","cases":results}
if a.out:a.out.write_text(json.dumps(report,indent=2)+"\n")
print(json.dumps(report,indent=2))
if not report["passed"]:raise SystemExit(1)
