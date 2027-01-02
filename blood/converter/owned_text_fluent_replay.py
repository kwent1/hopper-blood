#!/usr/bin/env python3
"""Closed first fluent chat observation and immutable suffix, original + JVM/Rust."""
import argparse
import hashlib
import importlib.util
import json
import os
import pathlib
import tempfile
import subprocess

spec=importlib.util.spec_from_file_location("branch_proof", pathlib.Path(__file__).with_name("owned_text_branches_replay.py"))
branch=importlib.util.module_from_spec(spec)
spec.loader.exec_module(branch)
base=branch.base
base.JAVA_SRC.update({
 "ClientModInitializer.java": "package net.fabricmc.api; public interface ClientModInitializer{void onInitializeClient();}",
 "KeyMapping.java": "package net.minecraft.client; public class KeyMapping{public KeyMapping(String k,int v,String c){}}",
 "GLFW.java": "package org.lwjgl.glfw; public class GLFW{public static final int GLFW_KEY_N=78;}",
 "Logger.java": "package org.slf4j; public interface Logger{}",
 "Probe.java": """import net.fabricmc.fabric.api.client.event.lifecycle.v1.ClientTickEvents;
class Probe{public static void main(String[] a)throws Exception{
 var main=new Main(); java.lang.reflect.Method start;
 try{start=Main.class.getDeclaredMethod("init");}
 catch(NoSuchMethodException e){start=Main.class.getDeclaredMethod("onInitializeClient");}
 start.invoke(main);ClientTickEvents.END_CLIENT_TICK.fire();ClientTickEvents.END_CLIENT_TICK.fire();}}"""
})
DECL='MutableComponent t=Component.literal("a");'
FIRST='client.player.sendSystemMessage(t.append("b"));'
PLAIN='client.player.sendSystemMessage(t);'
MIXED=base.MIXED
CASES={
 "fluent-style-then-read": (DECL+'client.player.sendSystemMessage(t.withStyle(ChatFormatting.RED));'+PLAIN,base.MOJ,"full"),
 "fluent-append-and-style-three-reads": (DECL+'client.player.sendSystemMessage(t.append("b").withStyle(ChatFormatting.BOLD));'+PLAIN+PLAIN,base.MOJ,"full"),
 "standalone-then-fluent": (DECL+'t.append("b");client.player.sendSystemMessage(t.withStyle(ChatFormatting.ITALIC));'+PLAIN,base.MOJ,"full"),
 "fluent-only-observation": ('MutableComponent t=Component.empty();client.player.sendSystemMessage(t.append(Component.literal("b")));',base.MOJ,"full"),
 "fluent-yarn": ('MutableText x=Text.literal("a");x.append("b");client.player.sendMessage(x.formatted(Formatting.BOLD),false);client.player.sendMessage(x,false);',base.YARN,"full"),
 "conditional-before-fluent": (DECL+'if(client.isPaused()){t.append("b");}else{t.append("c");}client.player.sendSystemMessage(t.withStyle(ChatFormatting.RED));'+PLAIN,base.MOJ,"full"),
 "scoped-two-fresh-lifetimes": ('{'+DECL+FIRST+PLAIN+'}{'+DECL+'client.player.sendSystemMessage(t.withStyle(ChatFormatting.ITALIC));'+PLAIN+'}',base.MOJ,"full"),
 "refuse-mutation-after-observation": (DECL+FIRST+'t.append("c");'+PLAIN,base.MOJ,"refuse"),
 "refuse-second-fluent-observation": (DECL+FIRST+'client.player.sendSystemMessage(t.withStyle(ChatFormatting.RED));',base.MOJ,"refuse"),
 "refuse-alias-before": (DECL+'MutableComponent alias=t;'+FIRST+'client.player.sendSystemMessage(alias);',base.MOJ,"refuse"),
 "refuse-unknown-child": (DECL+'client.player.sendSystemMessage(t.append(other));'+PLAIN,base.MOJ,"refuse"),
 "refuse-reset": (DECL+'client.player.sendSystemMessage(t.withStyle(ChatFormatting.RESET));'+PLAIN,base.MOJ,"refuse"),
 "refuse-unknown-observer": (DECL+'unknown(t.append("b"));'+PLAIN,base.MOJ,"refuse"),
 "refuse-observer-in-branch": (DECL+'if(client.isPaused())'+FIRST+PLAIN,base.MOJ,"refuse"),
 "refuse-escape-between-reads": (DECL+FIRST+'unknown(t);'+PLAIN,base.MOJ,"refuse"),
 "refuse-gap-between-reads": (DECL+FIRST+'unknown();'+PLAIN,base.MOJ,"refuse"),
 "refuse-wrong-player": (DECL+'other.player.sendSystemMessage(t.append("b"));'+PLAIN,base.MOJ,"refuse"),
 "refuse-self-append": (DECL+'client.player.sendSystemMessage(t.append(t));'+PLAIN,base.MOJ,"refuse"),
 "refuse-capture": (DECL+FIRST+'other.run(()->client.player.sendSystemMessage(t));',base.MOJ,"refuse"),
 "refuse-yarn-overlay": ('MutableText x=Text.literal("x");client.player.sendMessage(x.append("y"),true);client.player.sendMessage(x,false);',base.YARN,"refuse"),
}
for name,(code,imports,mode) in base.CASES.items():
 CASES["wave8-"+name]=(code,imports,"full" if name=="original-dual-local-proper-imports" else "prior")
for name,(code,mode) in branch.CASES.items():
 CASES["wave9-"+name]=(code,base.MOJ,"full" if name in ("original-mixed-first-conditional-prefix","original-row0-unchanged") else "prior")
def write_case(root,name,files):
 folder=root/name
 folder.mkdir()
 for src in files:
  dest=folder/src["path"];dest.parent.mkdir(parents=True,exist_ok=True);dest.write_text(src["text"])
 return folder

def java_trace(java,folder,root,files):
 stub=root/"stubs";stub.mkdir(exist_ok=True)
 for name,src in base.JAVA_SRC.items():(stub/name).write_text(src)
 dest=root/("java-"+folder.name);dest.mkdir()
 inputs=[folder/src["path"] for src in files]
 base.run([java,"-m","jdk.compiler/com.sun.tools.javac.Main","-d",dest,*inputs,*sorted(stub.glob("*.java"))])
 return base.run([java,"-cp",dest,"Probe"]).decode().splitlines()

def main():
 p=argparse.ArgumentParser(description=__doc__)
 for role in ("baseline","backend","reference","oracle","java","cargo","rustc","horizon","sunrise","horizon_lock","sunrise_lock","target"):
  p.add_argument("--"+role.replace("_","-"),type=pathlib.Path,required=True)
 p.add_argument("--front",type=pathlib.Path)
 p.add_argument("--reuse-sdk",type=pathlib.Path,help="Reuse an earlier replay's completed SDK proof only after verifying identical inputs, rows and host source hashes.")
 a=p.parse_args()
 rows=[];sdk_cases={"horizon":[],"sunrise":[]};stale_cases={}
 reuse=json.loads(a.reuse_sdk.read_text()) if a.reuse_sdk else None
 hashes={}
 for role in ("baseline","backend","reference","oracle","front"):
  path=getattr(a,role)
  if path:
   with path.open("rb") as f:hashes[role]=hashlib.file_digest(f,"sha256").hexdigest()
 if reuse:
  for role in ("baseline","backend","reference","oracle"):assert hashes[role]==reuse["binary_sha256"][role],role
 raw=json.loads(pathlib.Path(__file__).with_name("owned-text-fluent-original.json").read_text())
 raw_wire=json.dumps(raw).encode()
 assert hashlib.sha256(raw_wire).hexdigest().startswith("c47d02ca")
 imports=base.MOJ+" import net.fabricmc.api.ClientModInitializer; import net.minecraft.client.KeyMapping; import org.lwjgl.glfw.GLFW; "
 proper=[{"path":f["path"],"text":imports+f["text"]} for f in raw]
 inputs={name:([{"path":"Main.java","text":base.EVENT_IMPORT+imports+" class Main {void init(){ClientTickEvents.END_CLIENT_TICK.register(client->{"+code+"});}}"}],mode) for name,(code,imports,mode) in CASES.items()}
 inputs["actual-row203-raw"]=(raw,"refuse")
 inputs["actual-row203-proper-imports"]=(proper,"full")
 with tempfile.TemporaryDirectory(prefix="owned-text-fluent-") as td:
  root=pathlib.Path(td);lib=root/"library";lib.mkdir()
  env=dict(os.environ);env.pop("HOPPER_BLOOD_NATIVE_CONVERT",None);env["HOPPER_RUST_BIN"]=str(root/"no-Rust-fallback")
  for name,(files,mode) in inputs.items():
   folder=write_case(root,name,files);wire=json.dumps(files).encode()
   old=base.front(a.baseline,folder,lib,env);stock_cli=base.front(a.reference,folder,lib,env)
   stock=base.jsonrun([a.oracle,lib],input=wire);blood=base.jsonrun([a.backend],input=wire);blood["classes"]=blood["classes"]["files"]
   projection={k:blood[k] for k in old}
   if a.front:assert base.front(a.front,folder,lib,env)==projection,(name,"default mismatch")
   diff=[k for k in base.FIELDS if stock[k]!=blood[k]]
   trace=None
   original_stale_trace=None
   if mode=="full":
    assert not blood["complete"] and blood["converted"]>old["converted"] and blood["converted"]==blood["statements"],(name,old,blood)
    trace=java_trace(a.java,folder,root,files)
    assert len(trace)>=2,(name,trace)
    for target,key in [("horizon","hooks"),("sunrise","sunrise")]:
     lines=blood[key].get("client_tick_post",blood["hooks"]["client_tick_post"])[0]["lines"]
     assert not any(l.strip().startswith("// TODO") for l in lines),name
     sdk_cases[target].append((lines,trace))
   else:
    assert projection==old,(name,old,projection)
   if name=="actual-row203-proper-imports":
    assert old["converted"]==3 and blood["converted"]==blood["statements"]==6
    assert trace[1]==trace[2] and "|red|" in trace[1] and trace[4]==trace[5]
    # The exact old Rust output dropped both mutating observations and
    # emitted two stale values. Record and execute it as a separate
    # counterexample, not as desired parity.
    original_stale_trace=["(a|-|false|false|false|false|false)","(b|-|false|false|false|false|false)"]*2
    assert stock["converted"]==4 and stock["statements"]==6 and original_stale_trace!=trace
    for target,key in [("horizon","hooks"),("sunrise","sunrise")]:
     old_lines=stock[key].get("client_tick_post",stock["hooks"]["client_tick_post"])[0]["lines"]
     assert any("// TODO (Java): a.append(" in l for l in old_lines) and any("// TODO (Java): client.player.sendSystemMessage(b.withStyle(" in l for l in old_lines)
     stale_cases[target]=(old_lines,original_stale_trace)
   rows.append({"case":name,"mode":mode,"source_sha256":hashlib.sha256(wire).hexdigest(),
                "baseline":[old["converted"],old["statements"]],"blood":[blood["converted"],blood["statements"]],
                "rust":[stock["converted"],stock["statements"]],"core_differences":diff,
                "original_cli_exact":stock_cli==projection,"expected_java_trace":trace,
                "executed_original_stale_counterexample":original_stale_trace})
  if reuse:
   assert len(rows)==len(reuse["rows"])
   for current,prior in zip(rows,reuse["rows"]):
    assert all(current[k]==v for k,v in prior.items()),(current["case"],prior,current)
  sdk={};original_counterexample={}
  for name,path,lock in [("horizon",a.horizon,a.horizon_lock),("sunrise",a.sunrise,a.sunrise_lock)]:
   if reuse:
    # branch.sdk_checks generates this exact host source from the admitted
    # lines. Reuse only when its source, manifest and runtime case count
    # prove the independent SDK/recording executions cover this replay.
    host_parts=[branch.RUN_PREFIX]
    for idx,(lines,trace) in enumerate(sdk_cases[name]):
     code="\n".join(lines)
     host_parts.append(f"fn host_case_{idx}(host:&mut dyn mod_api::ClientHost){{\n{code}\n}}\n")
    previous=reuse["sdk"][name]
    assert previous["host_source_sha256"]==hashlib.sha256("\n".join(host_parts).encode()).hexdigest()
    assert previous["sdk_manifest_sha256"]==hashlib.sha256((path/"Cargo.toml").read_bytes()).hexdigest()
    assert previous["cases"]==len(sdk_cases[name]) and previous["actual_sdk_host_typecheck"]=="passed" and previous["recording_model_runtime"]=="passed"
    sdk[name]=previous
   else:
    sdk[name]=branch.sdk_checks(a.cargo,a.rustc,path,name+"-mod-api",lock,a.target,root,sdk_cases[name])
   # Execute the exact original stale snippet independently against the
   # recording model. Its knowingly wrong trace is evidence of the gap;
   # don't count it as a successful Java-vs-SDK target comparison.
   lines,stale=stale_cases[name]
   code="\n".join(lines)
   runtime=f'#[test] fn original_stale(){{let mut p=Probe::default();for _ in 0..2{{let host=&mut p;\n{code}\n}}assert_eq!(p.lines,vec!{json.dumps(stale)});}}'
   model=base.RUST_PREFIX.replace("use mod_api::Text;","").replace("use mod_api::text::TextContent;","")+base.MODEL_PREFIX+"\n"+runtime
   model_path=root/f"original-stale-{name}.rs";model_path.write_text(model)
   executable=root/f"original-stale-{name}"
   base.run([a.rustc,"--test","--edition=2024","--crate-name","original_stale",model_path,"-o",executable])
   result=base.run([executable]).decode().strip()
   original_counterexample[name]={"recording_model_runtime":"passed","source_sha256":hashlib.sha256(model.encode()).hexdigest(),"trace":stale,"test_output":result}
  print(json.dumps({"cases":len(rows),"fully_new":sum(r["mode"]=="full" for r in rows),
   "prior_unchanged":sum(r["mode"]=="prior" for r in rows),"new_negative_preserved":sum(r["mode"]=="refuse" for r in rows),
   "sdk":sdk,"original_stale_counterexample":original_counterexample,"reused_sdk_verified_source_hashes":bool(reuse),"default_cli_replays":len(rows) if a.front else 0,"binary_sha256":hashes,"rows":rows},indent=2))
if __name__=="__main__":main()
