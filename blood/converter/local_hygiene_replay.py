#!/usr/bin/env python3
"""Original collision capture, imported Java fixture and exact emitted Rust traces."""
import argparse
import hashlib
import json
import os
import pathlib
import shutil
import subprocess
import tempfile
import bounded_collection_replay as common
import retained_primitive_replay as rp

HERE=pathlib.Path(__file__).resolve().parent
MOJ="import net.minecraft.network.chat.Component;"
YARN="import net.minecraft.text.Text;"
BASE='int maxFPS=10; int max_f_p_s=20; client.player.sendMessage(Text.literal("sum="+(maxFPS+max_f_p_s)),false); int safe=3; client.player.sendMessage(Text.literal(""+safe),false);'
def source(code,imports=YARN,extra=""):
 return [{"path":"Test.java","text":"import net.fabricmc.fabric.api.client.event.lifecycle.v1.ClientTickEvents; import net.minecraft.client.KeyMapping; import org.lwjgl.glfw.GLFW; "+imports+extra+' class Deep {static final KeyMapping KEY=new KeyMapping("key.deep.key",GLFW.GLFW_KEY_K,"deep");void init(){ClientTickEvents.END_CLIENT_TICK.register(client->{'+code+'});}}'}]

def repair(files):
 result=[];added=[]
 for f in files:
  text=f["text"];prefix=""
  for name in ("net.minecraft.client.KeyMapping","org.lwjgl.glfw.GLFW","net.minecraft.text.Text"):
   simple=name.rsplit(".",1)[1]
   if simple in text and "import "+name+";" not in text:
    prefix+="import "+name+";\n";added.append(name)
  result.append({"path":f["path"],"text":prefix+text})
 return result,added

POSITIVE={
 "reserved-existing-suffix-and-mixed-width":source('int maxFPS=10; long max_f_p_s=3000000000L; int max_f_p_s_1=3; client.player.sendMessage(Text.literal(""+maxFPS+"/"+max_f_p_s+"/"+max_f_p_s_1),false);'),
 "boolean-and-int-distinct":source('boolean firstName=true; int first_name=7; client.player.sendSystemMessage(Component.literal(""+firstName+"/"+first_name));',MOJ),
 "three-same-normalized-names":source('int maxFPS=10; int max_fPS=20; int max_f_p_s=30; client.player.sendMessage(Text.literal(""+(maxFPS+max_fPS+max_f_p_s)),false);'),
 "wrapped-int-sum":source('int maxFPS=2147483647; int max_f_p_s=1; client.player.sendMessage(Text.literal(""+(maxFPS+max_f_p_s)),false);'),
 "two-reserved-rust-word-collisions":source('int type=1; int type_=2; int host=3; int host_=4; client.player.sendSystemMessage(Component.literal(""+type+"/"+type_+"/"+host+"/"+host_));',MOJ),
 "immutable-string-and-long":source('String firstName="hi"; long first_name=9L; client.player.sendSystemMessage(Component.literal(firstName+"/"+first_name));',MOJ),
}
GUARDS={
 "mutating-collision":source('int maxFPS=10; int max_f_p_s=20; maxFPS++; client.player.sendMessage(Text.literal(""+maxFPS+max_f_p_s),false);'),
 "unknown-call":source('int maxFPS=10; int max_f_p_s=20; unknown(maxFPS); client.player.sendMessage(Text.literal(""+maxFPS+max_f_p_s),false);'),
 "sibling-scopes":source('{int maxFPS=10;client.player.sendMessage(Text.literal(""+maxFPS),false);} {int max_f_p_s=20;client.player.sendMessage(Text.literal(""+max_f_p_s),false);}'),
 "unobserved-declaration":source('int maxFPS=10; int max_f_p_s=20; client.player.sendMessage(Text.literal(""+maxFPS),false);'),
 "unknown-expression":source('int maxFPS=10; int max_f_p_s=20; client.player.sendMessage(Text.literal(""+maxFPS+unknown(max_f_p_s)),false);'),
 "non-direct-conditional":source('int maxFPS=10; int max_f_p_s=20; if(client.isPaused())client.player.sendMessage(Text.literal(""+maxFPS+max_f_p_s),false);'),
 "other-owner":source('int maxFPS=10; int max_f_p_s=20; client.player.sendMessage(Text.literal(""+maxFPS+other.max_f_p_s),false);'),
 "false-text-import":source('int maxFPS=10; int max_f_p_s=20; client.player.sendMessage(Text.literal(""+maxFPS+max_f_p_s),false);',"import fake.Text;"),
 "missing-text-import":source(BASE,""),
 "redeclared-same-name":source('int maxFPS=10; int max_f_p_s=20; {int maxFPS=1;client.player.sendMessage(Text.literal(""+maxFPS),false);}client.player.sendMessage(Text.literal(""+max_f_p_s),false);'),
 "unknown-scalar-init":source('int maxFPS=unknown(); int max_f_p_s=20; client.player.sendMessage(Text.literal(""+maxFPS+max_f_p_s),false);'),
 "capture":source('int maxFPS=10; int max_f_p_s=20; other.run(()->client.player.sendMessage(Text.literal(""+maxFPS+max_f_p_s),false));'),
 "division-zero-rolls-back":source('int maxFPS=10; int max_f_p_s=0; client.player.sendMessage(Text.literal(""+(maxFPS/max_f_p_s)),false);'),
 "type-shadow":source(BASE,YARN,"class Text{static Text literal(String s){return new Text();}}"),
}

JAVA={
 "net/minecraft/client/KeyMapping.java":"package net.minecraft.client;public class KeyMapping{public KeyMapping(String k,int n,String c){}}",
 "org/lwjgl/glfw/GLFW.java":"package org.lwjgl.glfw;public class GLFW{public static final int GLFW_KEY_K=75;}",
 "net/fabricmc/fabric/api/client/rendering/v1/HudRenderCallback.java":"package net.fabricmc.fabric.api.client.rendering.v1;public class HudRenderCallback{}",
 "net/minecraft/text/Text.java":"package net.minecraft.text;public class Text{public final String value;private Text(String s){value=s;}public static Text literal(String s){return new Text(s);}}",
 "net/minecraft/network/chat/Component.java":"package net.minecraft.network.chat;public class Component{public final String value;private Component(String s){value=s;}public static Component literal(String s){return new Component(s);}}",
 "net/fabricmc/fabric/api/client/event/lifecycle/v1/ClientTickEvents.java":"""package net.fabricmc.fabric.api.client.event.lifecycle.v1;
public final class ClientTickEvents {
 public static final Tick END_CLIENT_TICK=new Tick();
 public static final class Tick {private java.util.function.Consumer<Client> cb;public void register(java.util.function.Consumer<Client> c){cb=c;}public void fire(){cb.accept(new Client());}}
 public static final class Client{public final Player player=new Player();}
 public static final class Player {
 public void sendMessage(net.minecraft.text.Text t,boolean overlay){if(overlay)throw new AssertionError();System.out.println(t.value);}
 public void sendSystemMessage(net.minecraft.network.chat.Component c){System.out.println(c.value);}
 }
}""",
 "Probe.java":"import net.fabricmc.fabric.api.client.event.lifecycle.v1.ClientTickEvents;class Probe{public static void main(String[] a){new Deep().init();ClientTickEvents.END_CLIENT_TICK.fire();ClientTickEvents.END_CLIENT_TICK.fire();ClientTickEvents.END_CLIENT_TICK.fire();}}",
}
RUST_MODEL="""
struct Text(String);impl Text{fn literal(s:impl Into<String>)->Self{Self(s.into())}}
#[derive(Default)] struct Probe{trace:Vec<String>}
impl Probe{fn chat_line(&mut self,t:Text)->Result<(),()>{self.trace.push(t.0);Ok(())}}
"""
def write(folder,files):
 folder.mkdir(exist_ok=True)
 for f in files:
  p=folder/f["path"];p.parent.mkdir(parents=True,exist_ok=True);p.write_text(f["text"])
def java_trace(java,root,name,files):
 folder=root/("java-"+name);write(folder,files)
 for filename,source in JAVA.items():write(folder,[{"path":filename,"text":source}])
 dest=folder/"out";dest.mkdir()
 common.run([java,"-m","jdk.compiler/com.sun.tools.javac.Main","-d",dest,*sorted(folder.rglob("*.java"))])
 return common.run([java,"-cp",dest,"Probe"]).decode().splitlines()
def rust_state_source(cases,target,host):
 parts=["#![allow(dead_code,unused_variables,unused_imports,unused_mut)]"]
 if host:parts.append("use mod_api::Text;")
 else:parts.append(RUST_MODEL)
 for i,(lines,trace) in enumerate(cases):
  code="\n".join(lines)
  if host:parts.append(f"fn hook_{i}(host:&mut dyn mod_api::ClientHost){{\n{code}\n}}")
  else:
   parts.append(f"fn hook_{i}(host:&mut Probe){{\n{code}\n}}\n#[test]fn case_{i}(){{let mut p=Probe::default();for _ in 0..3{{hook_{i}(&mut p);}}assert_eq!(p.trace,vec!{json.dumps(trace)});}}")
 return "\n".join(parts)
def rust_runtime(rustc,root,target,cases):
 source=rust_state_source(cases,target,False)
 path=root/("recording-"+target+".rs");path.write_text(source)
 result={}
 for mode in ("debug","optimized"):
  exe=root/(target+"-"+mode);args=[rustc,"--test","--edition=2024","--crate-name","hygiene",path,"-o",exe]
  if mode=="optimized":args.append("-O")
  common.run(args);result[mode]=common.run([exe]).decode().strip()
 return {"cases":len(cases),"debug_runtime":"passed","optimized_runtime":"passed","model_source_sha256":hashlib.sha256(source.encode()).hexdigest(),"test_output":result}
def sdk_check(a,root,target,cases):
 sdk=getattr(a,target);lock=getattr(a,target+"_lock")
 folder=root/("sdk-"+target);folder.mkdir();(folder/"src").mkdir()
 (folder/"Cargo.toml").write_text('[package]\nname="hopper-hud-wave-proof"\nversion="0.0.0"\nedition="2024"\n[workspace]\n[dependencies]\nmod_api={package='+json.dumps(target+"-mod-api")+',path='+json.dumps(str(sdk.resolve()))+'}\n')
 shutil.copyfile(lock,folder/"Cargo.lock")
 source=rust_state_source(cases,target,True);(folder/"src/lib.rs").write_text(source)
 env=dict(os.environ);env["CARGO_TARGET_DIR"]=str(a.target.resolve());env["CARGO_BUILD_JOBS"]="1"
 p=subprocess.run([a.cargo,"check","--offline","--tests"],env=env,cwd=folder,capture_output=True,text=True,timeout=240)
 assert p.returncode==0,(target,p.stderr[-8000:],source)
 return {"cases":len(cases),"actual_sdk_host_typecheck":"passed","sdk_linked_runtime":"not-run","host_source_sha256":hashlib.sha256(source.encode()).hexdigest(),"sdk_manifest_sha256":hashlib.sha256((sdk/"Cargo.toml").read_bytes()).hexdigest()}

def main():
 p=argparse.ArgumentParser(description=__doc__)
 for role in ("baseline","baseline_backend","backend","reference","oracle","java","cargo","rustc","horizon","sunrise","horizon_lock","sunrise_lock","target"):
  p.add_argument("--"+role.replace("_","-"),type=pathlib.Path,required=True)
 p.add_argument("--front",type=pathlib.Path);a=p.parse_args()
 cases={name:(files,"positive") for name,files in POSITIVE.items()}
 cases.update({name:(files,"refuse") for name,files in GUARDS.items()})
 raw=json.loads((HERE/"local-hygiene-original.json").read_text());sha=hashlib.sha256(json.dumps(raw).encode()).hexdigest();assert sha.startswith("0f51368bc1")
 proper,added=repair(raw);cases["original-266-raw"]=(raw,"refuse");cases["original-266-proper"]=(proper,"positive")
 for row in json.loads((HERE/"local-hygiene-prior.json").read_text()):
  i=row["row"];files=row["files"];cases[f"prior-local-{i}-raw"]=(files,"prior")
  # These historical source requests can still contain their original
  # unresolved calls or game references; verify output parity without
  # fabricating missing definitions or executing invalid source.
  cases[f"prior-local-{i}-imports"]=(repair(files)[0],"prior")
 for name,files in rp.prior_fixtures().items():cases[name]=(files,"prior")
 rows=[];models={"horizon":[],"sunrise":[]};original_models={"horizon":[],"sunrise":[]}
 with tempfile.TemporaryDirectory(prefix="local-hygiene-") as td:
  root=pathlib.Path(td);lib=root/"library";lib.mkdir();env=dict(os.environ);env.pop("HOPPER_BLOOD_NATIVE_CONVERT",None);env["HOPPER_RUST_BIN"]=str(root/"no-fallback")
  for name,(files,mode) in cases.items():
   folder=root/name;write(folder,files);req=json.dumps(files).encode()
   old=common.front(a.baseline,folder,lib,env);stock_cli=common.front(a.reference,folder,lib,env)
   before=common.js([a.baseline_backend],input=req);before["classes"]=before["classes"]["files"]
   stock=common.js([a.oracle,lib],input=req)
   blood=common.js([a.backend],input=req);blood["classes"]=blood["classes"]["files"]
   projection={k:blood[k] for k in old};exact=projection==old;core_exact=all(before[k]==blood[k] for k in common.FIELDS)
   if a.front:assert common.front(a.front,folder,lib,env)==projection,(name,"default CLI mismatch")
   trace=None;old_trace=None;diff=[k for k in common.FIELDS if stock[k]!=blood[k]]
   if mode=="positive":
    assert not blood["complete"] and blood["converted"]==blood["statements"]>old["converted"],(name,blood)
    trace=java_trace(a.java,root,name,files)
    for target,key in (("horizon","hooks"),("sunrise","sunrise")):
     lines=blood[key].get("client_tick_post",blood["hooks"]["client_tick_post"])[0]["lines"]
     assert not any(l.strip().startswith("// TODO") for l in lines),name
     models[target].append((lines,trace))
    if name=="original-266-proper":
     assert old["converted"]==stock["converted"]==2 and blood["converted"]==blood["statements"]==5 and trace==["sum=30","3"]*3
     # Exact old source output preserves the independent observation but
     # leaves the distinct collision pair TODO. Execute the original
     # snippet separately instead of claiming it already matched Java.
     old_trace=["3"]*3
     for target,key in (("horizon","hooks"),("sunrise","sunrise")):
      lines=stock[key].get("client_tick_post",stock["hooks"]["client_tick_post"])[0]["lines"]
      assert any("// TODO (Java): int maxFPS" in l for l in lines) and any("// TODO (Java): int max_f_p_s" in l for l in lines)
      original_models[target].append((lines,old_trace))
   else:assert exact and core_exact,(name,projection,old,blood,before)
   rows.append({"case":name,"mode":mode,"source_sha256":hashlib.sha256(req).hexdigest(),"baseline":[old["converted"],old["statements"]],"native":[blood["converted"],blood["statements"]],"rust":[stock["converted"],stock["statements"]],"baseline_exact":exact,"core_exact":core_exact,"original_differences":diff,"original_cli_exact":stock_cli==projection,"jvm_trace":trace,"original_missing_observation_trace":old_trace})
  sdk={};runtime={};stale={}
  for target in ("horizon","sunrise"):
   sdk[target]=sdk_check(a,root,target,models[target]);runtime[target]=rust_runtime(a.rustc,root,target,models[target]);stale[target]=rust_runtime(a.rustc,root,"old-"+target,original_models[target])
  hashes={}
  for role in ("baseline","baseline_backend","backend","reference","oracle","front"):
   path=getattr(a,role)
   if path:
    with path.open("rb") as f:hashes[role]=hashlib.file_digest(f,"sha256").hexdigest()
  print(json.dumps({"cases":len(rows),"positive":sum(r["mode"]=="positive" for r in rows),"prior_unchanged":sum(r["mode"]=="prior" for r in rows),"negative_unchanged":sum(r["mode"]=="refuse" for r in rows),"default_cli_replays":len(rows) if a.front else 0,"original_capture_sha256":sha,"proper_import_sha256":hashlib.sha256(json.dumps(proper).encode()).hexdigest(),"genuine_imports_added":added,"sdk":sdk,"recording_runtime":runtime,"executed_original_incomplete_recording":stale,"binary_sha256":hashes,"rows":rows},indent=2))
if __name__=="__main__":main()
