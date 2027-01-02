#!/usr/bin/env python3
"""Root-only optional schema, exact prior typed save projection, actual JVM and Rust."""
import argparse,concurrent.futures,json,tempfile
from pathlib import Path
from stateful_class_hook_differential import invoke,report,digest,summary
from config_alias_hook_differential import ENTRIES,core,PROJ,cases as alias_cases
from config_persistence_replay import CONFIG,CASES as persistence_cases
from config_screen_hook_differential import AUTO,main_source,cases as screen_cases
from config_read_hook_differential import cases as read_cases
from config_write_hook_differential import cases as write_cases
from config_screen_hook_differential import REG_SCREEN

RANGE_CONFIG=CONFIG.replace("import me.shedaniel.autoconfig.AutoConfig;","import me.shedaniel.autoconfig.AutoConfig; import me.shedaniel.autoconfig.annotation.ConfigEntry;").replace("public boolean shown;","public boolean shown; @ConfigEntry.BoundedDiscrete(min=1,max=20) public int size=5; public Mode mode=Mode.RIGHT; public enum Mode{LEFT,RIGHT,IN_THE_MIDDLE;}")
def source(body,init="config=ModConfig.get();",cfg=CONFIG):return {"Main.java":main_source(body,init),"ModConfig.java":cfg}
def cases():
    for name,body,init,cfg in [
        ("flat_retained_early_return","if(config.shown)return; config.shown=false; ModConfig.save();","config=ModConfig.get();",CONFIG),
        ("flat_retained_toggle","config.shown=!config.shown; ModConfig.save();","config=ModConfig.get();",CONFIG),
        ("flat_retained_branch_save","if(!config.shown){config.shown=true;ModConfig.save();}","config=ModConfig.get();",CONFIG),
        ("flat_player_guard_toggle","if(client.player==null)return; config.shown=!config.shown; ModConfig.save();","config=ModConfig.get();",CONFIG),
        ("flat_registered_getter_toggle","ModConfig.get().shown=!ModConfig.get().shown; ModConfig.save();","",CONFIG),
        ("flat_typed_getter_early_return","if(ModConfig.get().shown)return; ModConfig.get().shown=false; ModConfig.save();","",CONFIG),
        ("flat_typed_getter_branch_save","if(!ModConfig.get().shown){ModConfig.get().shown=true;ModConfig.save();}","",CONFIG),
        ("flat_registered_screen","if(client.screen==null){client.setScreen(AutoConfig.getConfigScreen(ModConfig.class,client.screen).get());}","",CONFIG),
        ("flat_retained_bool_read","if(client.player==null)return; if(config.shown){client.player.sendSystemMessage(Component.literal(\"Hi\"));}","config=ModConfig.get();",CONFIG),
        ("flat_retained_range_read","if(client.player==null)return; if(config.size>3){client.player.sendSystemMessage(Component.literal(\"Hi\"));}","config=ModConfig.get();",RANGE_CONFIG),
        ("flat_retained_enum_read","if(client.player==null)return; if(config.mode==ModConfig.Mode.LEFT){client.player.sendSystemMessage(Component.literal(\"Hi\"));}","config=ModConfig.get();",RANGE_CONFIG),
    ]:yield name,source(body,init,cfg),True
    body="if(config.shown)return; config.shown=false; ModConfig.save();"
    m=main_source(body)
    for name,fs in [
        ("previous_simple_getter_write",source("ModConfig.get().shown=true; ModConfig.save();","")),
        ("null_getter",source(body,cfg=CONFIG.replace("return AutoConfig.getConfigHolder(ModConfig.class).getConfig();","return null;"))),
        ("unknown_aggregate",source(body,cfg=CONFIG.replace("public boolean shown;","public boolean shown; public Object unknown;"))),
        ("unknown_array",source(body,cfg=CONFIG.replace("public boolean shown;","public boolean shown; public int[] unknown;"))),
        ("private_option",source(body,cfg=CONFIG.replace("public boolean shown;","private boolean shown;"))),
        ("uninitialized_slot",source(body,"")),
        ("wrong_instance",source(body,"config=new ModConfig();")),
        ("malformed_initializer",source(body,"return config=ModConfig.get();")),
        ("observable_save",source(body,cfg=CONFIG.replace("AutoConfig.getConfigHolder(ModConfig.class).save();","foreign();AutoConfig.getConfigHolder(ModConfig.class).save();"))),
        ("return_after_write",source("config.shown=false; if(config.shown)return; ModConfig.save();")),
        ("conditional_only_then_save",source("if(config.shown){config.shown=false;} ModConfig.save();")),
        ("foreign_save",source("config.shown=false; Other.save();")),
        ("missing_save",source("config.shown=false;")),
        ("wrong_serializer",{"Main.java":m.replace("GsonConfigSerializer::new","CustomSerializer::new"),"ModConfig.java":CONFIG}),
        ("fake_import",{"Main.java":m.replace("import me.shedaniel.autoconfig.AutoConfig;","import fake.AutoConfig;"),"ModConfig.java":CONFIG}),
        ("unproved_range_write",source("config.size=7; ModConfig.save();",cfg=RANGE_CONFIG)),
        ("unproved_enum_write",source("config.mode=ModConfig.Mode.LEFT; ModConfig.save();",cfg=RANGE_CONFIG)),
        ("wrong_explicit_getter_guard",source("if(Other.get().shown)return; ModConfig.get().shown=false; ModConfig.save();","")),
        ("arbitrary_partial_save",source("if(ModConfig.get().shown)return; ModConfig.get().shown=false; Other.save();","")),
        ("unguarded_screen",source("client.setScreen(AutoConfig.getConfigScreen(ModConfig.class,client.screen).get());","")),
        ("unowned_parent_screen",source("if(client.screen==null){client.setScreen(AutoConfig.getConfigScreen(ModConfig.class,foreign()).get());}","")),
        ("invalid_range_metadata",source("if(client.player==null)return; if(config.size>3){client.player.sendSystemMessage(Component.literal(\"Hi\"));}",cfg=RANGE_CONFIG.replace("min=1,max=20","min=1,max=2"))),
        ("null_getter_read",source("if(client.player==null)return; if(config.shown){client.player.sendSystemMessage(Component.literal(\"Hi\"));}",cfg=CONFIG.replace("return AutoConfig.getConfigHolder(ModConfig.class).getConfig();","return null;"))),
    ]:yield name,fs,False
    yield "raw_capture_52112dd_invalid_getter",RAW,False

# One set of independent recording API doubles exercises the actual source
# unchanged. Optional scalar configuration values use reflection only in
# the external test runner, never in the admitted callback.
REG_FLAT=REG_SCREEN.replace("import java.util.function.Consumer;","import java.util.function.Consumer; import java.util.*; import net.minecraft.network.chat.Component;").replace(" public static class Client {"," public static class Player{public final List<String> messages=new ArrayList<>();public void sendSystemMessage(Component c){messages.add(c.text);}}\n public static class Client {").replace("public final Object player;","public final Player player;").replace("new Object():null","new Player():null")
def trace_summary(p):
    s=summary(p)
    if p.returncode==0:
        rows=[line.split("|") for line in p.stdout.splitlines()]
        s["saved_paths"]=sum(r[6]=="true" for r in rows)
        s["chat_observations"]=sum(int(r[7]) for r in rows)
        s["screen_opens"]=sum(int(r[9]) for r in rows)
    return s
def jvm(java,sources):
    runner="""package demo;
import net.fabricmc.fabric.api.client.event.lifecycle.v1.ClientTickEvents;
import me.shedaniel.autoconfig.AutoConfig;
import java.lang.reflect.Field;
class Runner {
 public static void main(String[] args)throws Exception{
  new Main().onInitializeClient();
  var holder=AutoConfig.getConfigHolder(ModConfig.class);var c=holder.getConfig();
  Field size=null,mode=null;
  try{size=c.getClass().getField("size");mode=c.getClass().getField("mode");}catch(NoSuchFieldException ignored){}
  for(int n=0;n<5001;n++){
   if(n%7==0)c.shown=true;else if(n%7==1)c.shown=false;
   int sz=-1,md=-1;
   if(size!=null){sz=n%20+1;size.setInt(c,sz);}
   if(mode!=null){md=n%3;mode.set(c,mode.getType().getEnumConstants()[md]);}
   boolean present=n%5!=0,world=n%3!=0;
   int old=holder.saves;var client=new ClientTickEvents.Client(present,world);
   ClientTickEvents.END_CLIENT_TICK.fire(client);
   if(holder.saves-old>1)throw new AssertionError("duplicate save");
   int chat=present?client.player.messages.size():0;
   String text=present?String.join(",",client.player.messages):"";
   System.out.println(n+"|"+present+"|"+world+"|"+c.shown+"|"+sz+"|"+md+"|"+(holder.saves>old)+"|"+chat+"|"+text+"|"+client.opens+"|"+(client.screen==null?"world":client.screen.name));
  }
 }
}
"""
    with tempfile.TemporaryDirectory() as d:
        root=Path(d);entries={**sources,"Runner.java":runner,
            "net/fabricmc/api/ClientModInitializer.java":"package net.fabricmc.api;public interface ClientModInitializer{void onInitializeClient();}",
            "net/fabricmc/fabric/api/client/event/lifecycle/v1/ClientTickEvents.java":REG_FLAT,
            "net/minecraft/network/chat/Component.java":"package net.minecraft.network.chat;public final class Component{public final String text;private Component(String t){text=t;}public static Component literal(String t){return new Component(t);}}",
            "org/slf4j/Logger.java":"package org.slf4j;public interface Logger{}",
            "me/shedaniel/autoconfig/ConfigData.java":"package me.shedaniel.autoconfig;public interface ConfigData{}",
            "me/shedaniel/autoconfig/AutoConfig.java":AUTO,
            "me/shedaniel/autoconfig/serializer/GsonConfigSerializer.java":"package me.shedaniel.autoconfig.serializer;public class GsonConfigSerializer<T>{public GsonConfigSerializer(Class<T> cls){}}",
            "me/shedaniel/autoconfig/annotation/Config.java":"package me.shedaniel.autoconfig.annotation;public @interface Config{String name();}",
            "me/shedaniel/autoconfig/annotation/ConfigEntry.java":ENTRIES}
        paths=[]
        for name,text in entries.items():
            f=root/name;f.parent.mkdir(parents=True,exist_ok=True);f.write_text(text);paths.append(f)
        c=invoke([java,"-m","jdk.compiler/com.sun.tools.javac.Main","-d",root,*paths],root,90)
        return trace_summary(c if c.returncode else invoke([java,"-cp",root,"demo.Runner"],root,90))
def rust_run(rustc,raw):
    blocks=raw.get("hooks",{}).get("client_tick_post",[])
    if len(blocks)!=1 or raw["converted"]!=raw["statements"] or any("TODO" in line for line in blocks[0]["lines"]):return {"ok":False}
    hook="\n".join(blocks[0]["lines"])
    rich="true" if len(raw["settings"])==3 else "false"
    with tempfile.TemporaryDirectory() as d:
        root=Path(d);p=root/"main.rs";binary=root/"run"
        p.write_text(f"""const ID:&str="demo";const RICH:bool={rich};
struct Text(String);impl Text{{fn literal(s:&str)->Self{{Self(s.to_string())}}}}
struct Host{{present:bool,shown:bool,size:i32,mode:u32,writes:u32,screen:&'static str,opens:u32,chat:Vec<String>}}
impl Host{{
 fn local_player(&self)->Option<()>{{self.present.then_some(())}}
 fn setting_bool(&self,key:&str)->Option<bool>{{assert_eq!(key,"shown");Some(self.shown)}}
 fn setting_f64(&self,key:&str)->Option<f64>{{assert!(RICH);assert_eq!(key,"size");Some(self.size as f64)}}
 fn setting_choice(&self,key:&str)->Option<u32>{{assert!(RICH);assert_eq!(key,"mode");Some(self.mode)}}
 fn set_setting(&mut self,id:&str,key:&str,v:&str){{assert_eq!(id,ID);assert_eq!(key,"shown");self.shown=match v{{"true"=>true,"false"=>false,_=>panic!()}};self.writes+=1;}}
 fn playing(&self)->bool{{self.screen=="world"}}
 fn open_mod_settings(&mut self,id:&str)->bool{{assert_eq!(id,ID);assert!(self.playing());self.opens+=1;self.screen="demo";true}}
 fn chat_line(&mut self,t:Text)->bool{{assert!(self.present);self.chat.push(t.0);true}}
}}
fn tick(host:&mut Host){{
{hook}
}}
fn main(){{
 let mut h=Host{{present:true,shown:false,size:5,mode:1,writes:0,screen:"world",opens:0,chat:vec![]}};
 for n in 0..5001{{
  if n%7==0{{h.shown=true}}else if n%7==1{{h.shown=false}};
  h.size=n%20+1;h.mode=(n%3) as u32;
  h.present=n%5!=0;let world=n%3!=0;h.screen=if world{{"world"}}else{{"other"}};h.opens=0;h.chat.clear();
  let old=h.writes;tick(&mut h);
  let sz=if RICH{{h.size}}else{{-1}};let md=if RICH{{h.mode as i32}}else{{-1}};
  println!("{{n}}|{{}}|{{world}}|{{}}|{{sz}}|{{md}}|{{}}|{{}}|{{}}|{{}}|{{}}",h.present,h.shown,h.writes>old,h.chat.len(),h.chat.join(","),h.opens,h.screen);
 }}
}}
""")
        c=invoke([rustc,p,"--edition=2021","-o",binary],root,90)
        return trace_summary(c if c.returncode else invoke([binary],root,90))
def main():
    p=argparse.ArgumentParser(description=__doc__)
    for k in ("native","backend","prior","prior-backend","rust","oracle","rustc","out"):p.add_argument("--"+k,required=True,type=Path)
    p.add_argument("--java",default="/usr/bin/java");p.add_argument("--root",type=Path,default=Path(__file__).resolve().parents[2]);a=p.parse_args()
    native_sha=digest(a.native);backend_sha=digest(a.backend)
    def one(case):
        name,sources,positive=case
        fs=[{"path":k,"text":v} for k,v in sorted(sources.items())]
        n=report(a.native,a.root,fs);o=report(a.prior,a.root,fs);r=report(a.rust,a.root,fs)
        nc=core(a.backend,a.root,fs);oc=core(a.prior_backend,a.root,fs);rc=core(a.oracle,a.root,fs,True)
        row={"case":name,"positive":positive,"source":sources,"native_cli":n,"original_cli":r,"prior_cli":o,
             "native_core":nc,"original_core":rc,"prior_core":oc,"exact_cli":n==r,
             "exact_original_core_projection":all(nc[k]==rc[k] for k in PROJ),"unchanged_prior":n==o and nc==oc}
        if positive:
            j=jvm(a.java,sources);nn=rust_run(a.rustc,nc);rr=rust_run(a.rustc,rc)
            row.update(jvm=j,native_runtime=nn,original_runtime=rr,native_jvm_equal=j.get("ok") and nn.get("ok") and j.get("stdout_sha256")==nn.get("stdout_sha256"),
                       original_jvm_equal=j.get("ok") and rr.get("ok") and j.get("stdout_sha256")==rr.get("stdout_sha256"))
        print(name,n["converted"],row["exact_cli"],row["exact_original_core_projection"],row["unchanged_prior"],row.get("native_jvm_equal"),flush=True)
        return row
    with concurrent.futures.ThreadPoolExecutor(max_workers=3) as pool:rows=list(pool.map(one,cases()))
    old_cases=([("read",name,src) for name,src,pos,event in read_cases()]+
               [("screen",name,src) for name,src,pos in screen_cases()]+
               [("alias",name,src) for name,src,pos in alias_cases()]+
               [("persistence",name,src) for name,(src,pos) in persistence_cases.items()]+
               [("write",name,src) for name,src,pos in write_cases()])
    def older(case):
        family,name,src=case
        fs=[{"path":k,"text":v} for k,v in sorted(src.items())]
        return {"family":family,"case":name,"unchanged":report(a.native,a.root,fs)==report(a.prior,a.root,fs) and core(a.backend,a.root,fs)==core(a.prior_backend,a.root,fs)}
    with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:reg=list(pool.map(older,old_cases))
    assert (native_sha,backend_sha)==(digest(a.native),digest(a.backend)),"binary replaced during replay"
    proof={"scope":"Actual original/native fully imported root-only AutoConfig schema, typed before-save projection, known Boolean/range/enum reads and guarded screen. Actual JVM and independently emitted Rust state/write path/read/screen recording; no game/storage-failure/identical disk I/O claim.",
           "native_sha256":native_sha,"backend_sha256":backend_sha,"prior_sha256":digest(a.prior),"oracle_sha256":digest(a.oracle),"rows":rows,"previous_config_reports":reg}
    a.out.write_text(json.dumps(proof,indent=2)+"\n")
    assert all(r["exact_cli"] and r["exact_original_core_projection"] and r["native_jvm_equal"] and r["original_jvm_equal"] and not r["native_core"]["complete"] for r in rows if r["positive"])
    assert all(r["unchanged_prior"] for r in rows if not r["positive"])
    assert all(r["unchanged"] for r in reg)
    assert all(r["jvm"]["chat_observations"]>0 for r in rows if r["positive"] and r["case"].endswith("_read"))
    assert all(0<r["jvm"]["saved_paths"]<5001 for r in rows if r["positive"] and ("early_return" in r["case"] or "branch_save" in r["case"] or "player_guard" in r["case"]))
    assert all(r["jvm"]["screen_opens"]>0 for r in rows if r["case"]=="flat_registered_screen")
RAW = {'demo/Main.java': 'package demo;\nimport net.fabricmc.fabric.api.client.event.lifecycle.v1.ClientTickEvents;\npublic class Main {\n\n    public void onInitializeClient() {\n        ClientTickEvents.END_CLIENT_TICK.register(client -> {\nif (DemoConfig.get().shown) return;\nDemoConfig.get().shown = false;\n        });\n    }\n}\n', 'demo/DemoConfig.java': 'package demo;\npublic class DemoConfig implements ConfigData {\n    public static DemoConfig get() { return null; }\n    public boolean shown = true;\n}\n'}
if __name__=="__main__":main()
