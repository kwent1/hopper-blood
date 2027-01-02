#!/usr/bin/env python3
"""Actual guarded config screen source, original/native core/CLI, JVM and Rust."""
import argparse,json,tempfile,concurrent.futures
from pathlib import Path
from stateful_class_hook_differential import invoke,report,digest,summary
from config_alias_hook_differential import CONFIG,REG_AUTO,ENTRIES,core,PROJ
from config_read_hook_differential import main_source as common, cases as read_cases

ACTION="client.setScreen(AutoConfig.getConfigScreen(ModConfig.class,client.screen).get());"
NULL_ACTION=ACTION.replace("client.screen","null")
def main_source(body=None,init="config=ModConfig.get();"):
    if body is None:body="if(client.screen==null){"+ACTION+"}"
    return common(init=init).replace('if (client.player == null) return;\n   if (config.hideCrosshair) { client.player.sendSystemMessage(Component.literal("Hi")); }',body)
def files(m=None,c=CONFIG):return {"Main.java":m or main_source(),"ModConfig.java":c}
def cases():
    yield "guarded_current_screen",files(),True
    yield "guarded_null_parent",files(main_source("if(client.screen==null){"+NULL_ACTION+"}")),True
    yield "guarded_player_then_screen",files(main_source("if(client.player==null)return; if(client.screen==null){"+ACTION+"}")),True
    yield "early_screen_return",files(main_source("if(client.screen!=null)return; "+NULL_ACTION)),True
    yield "registered_without_config_slot_init",files(main_source(init="")),True
    m=main_source()
    for name,src in [
        ("unguarded",files(main_source(ACTION))),
        ("non_null_branch",files(main_source("if(client.screen!=null){"+ACTION+"}"))),
        ("wrong_early_return",files(main_source("if(client.screen==null)return; "+ACTION))),
        ("foreign_guard",files(main_source("if(other.screen==null){"+ACTION+"}"))),
        ("player_only",files(main_source("if(client.player!=null){"+ACTION+"}"))),
        ("foreign_parent",files(main_source("if(client.screen==null){"+ACTION.replace(",client.screen",",other.screen")+"}"))),
        ("evaluated_parent",files(main_source("if(client.screen==null){"+ACTION.replace(",client.screen",",foreign()")+"}"))),
        ("extra_callback_effect",files(main_source("if(client.screen==null){"+ACTION+" foreign();}"))),
        ("foreign_client",files(m.replace("client.setScreen(","other.setScreen("))),
        ("wrong_class",files(m.replace("getConfigScreen(ModConfig.class","getConfigScreen(Other.class"))),
        ("unknown_supplier",files(m.replace("getConfigScreen(ModConfig.class,client.screen).get()","getConfigScreen(ModConfig.class,client.screen).other()"))),
        ("fake_import",files(m.replace("import me.shedaniel.autoconfig.AutoConfig;","import fake.AutoConfig;"))),
        ("wrong_serializer",files(m.replace("GsonConfigSerializer::new","CustomSerializer::new"))),
        ("missing_registration",files(m.replace("AutoConfig.register(ModConfig.class,GsonConfigSerializer::new);",""))),
        ("wrong_slot",files(m.replace("config=ModConfig.get();","config=new ModConfig();"))),
        ("malformed_return_assignment",files(m.replace("config=ModConfig.get();","return config=ModConfig.get();"))),
        ("slot_reassignment",files(m.replace("config=ModConfig.get();","config=ModConfig.get();config=ModConfig.get();"))),
        ("shadowed_autoconfig",files(m.replace("private static ModConfig config;","private static ModConfig config;static AutoConfig AutoConfig;"))),
        ("nullable_nested",files(m,CONFIG.replace("public Hud hud=new Hud();","public Hud hud=null;"))),
        ("side_effect_getter",files(m,CONFIG.replace("return big;","foreign();return big;"))),
        ("wrong_client_import",files(m.replace("import net.fabricmc.fabric.api.client.event.lifecycle.v1.ClientTickEvents;","import fake.ClientTickEvents;"))),
    ]:yield name,src,False
    for key,src in RAW:yield "capture_"+key,src,False
RAW=[('3f703692026d289af6b4f3ef99739cb6ed5df2a56f392756de8c978a832c6291', {'F0.java': 'package demo;\nimport net.fabricmc.fabric.api.client.event.lifecycle.v1.ClientTickEvents;\nclass Main {\n    static ModConfig config;\n    static final Logger LOG = null;\n    void init() { ClientTickEvents.END_CLIENT_TICK.register(client -> { client.setScreen(new ModConfigScreen(null)); }); }\n}', 'F1.java': 'package demo;\n\n@Config(name = "demo")\npublic class ModConfig implements ConfigData {\n    public boolean hideCrosshair = true;\n    @ConfigEntry.BoundedDiscrete(min = 1, max = 20) public int size = 5;\n    public int unbounded = 3;\n    public Mode mode = Mode.RIGHT;\n    @ConfigEntry.Gui.Excluded public boolean secret;\n    public transient boolean now;\n    public static boolean shared;\n    @ConfigEntry.Gui.CollapsibleObject public Hud hud = new Hud();\n    public enum Mode { LEFT, RIGHT, IN_THE_MIDDLE; }\n    public static class Hud { public boolean shown; private boolean big = false; public boolean isBig() { return big; } }\n    public static ModConfig get() { return AutoConfig.getConfigHolder(ModConfig.class).getConfig(); }\n    public static void save() { AutoConfig.getConfigHolder(ModConfig.class).save(); }\n}'}), ('7bd32abe6cff8cb31a7b1e6c687d2f70f846c08c0d52d4f3e885627f02542206', {'F0.java': 'package demo;\nimport net.fabricmc.fabric.api.client.event.lifecycle.v1.ClientTickEvents;\nclass Main {\n    static ModConfig config;\n    static final Logger LOG = null;\n    void init() { ClientTickEvents.END_CLIENT_TICK.register(client -> { client.setScreen(AutoConfig.getConfigScreen(ModConfig.class, client.screen).get()); }); }\n}', 'F1.java': 'package demo;\n\n@Config(name = "demo")\npublic class ModConfig implements ConfigData {\n    public boolean hideCrosshair = true;\n    @ConfigEntry.BoundedDiscrete(min = 1, max = 20) public int size = 5;\n    public int unbounded = 3;\n    public Mode mode = Mode.RIGHT;\n    @ConfigEntry.Gui.Excluded public boolean secret;\n    public transient boolean now;\n    public static boolean shared;\n    @ConfigEntry.Gui.CollapsibleObject public Hud hud = new Hud();\n    public enum Mode { LEFT, RIGHT, IN_THE_MIDDLE; }\n    public static class Hud { public boolean shown; private boolean big = false; public boolean isBig() { return big; } }\n    public static ModConfig get() { return AutoConfig.getConfigHolder(ModConfig.class).getConfig(); }\n    public static void save() { AutoConfig.getConfigHolder(ModConfig.class).save(); }\n}'})]
REG_SCREEN="""package net.fabricmc.fabric.api.client.event.lifecycle.v1;
import java.util.function.Consumer;
public final class ClientTickEvents {
 public static class Screen {public final String name; public final Screen parent;
  public Screen(String n,Screen p){name=n;parent=p;}
 }
 public static class Client {
  public final Object player; public Screen screen;public int opens;
  public Client(boolean present,boolean world){player=present?new Object():null;screen=world?null:new Screen("other",null);}
  public void setScreen(Screen s){if(s.parent!=null||!s.name.equals("demo"))throw new AssertionError("unexpected screen");opens++;screen=s;}
 }
 public static class Event {
  Consumer<Client> callback;
  public void register(Consumer<Client> c){if(callback!=null)throw new IllegalStateException("duplicate");callback=c;}
  public void fire(Client c){if(callback==null)throw new IllegalStateException("missing");callback.accept(c);}
 }
 public static final Event END_CLIENT_TICK=new Event();
}
"""
AUTO=REG_AUTO.replace(" public static class Holder<T>",''' public static <T extends ConfigData> java.util.function.Supplier<net.fabricmc.fabric.api.client.event.lifecycle.v1.ClientTickEvents.Screen> getConfigScreen(Class<T> cls,net.fabricmc.fabric.api.client.event.lifecycle.v1.ClientTickEvents.Screen parent){
    if(getConfigHolder(cls)==null)throw new IllegalStateException("unregistered");
    return () -> new net.fabricmc.fabric.api.client.event.lifecycle.v1.ClientTickEvents.Screen(cls.getSimpleName().equals("ModConfig")?"demo":"other",parent);
 }
 public static class Holder<T>''')
def jvm(java,sources):
    runner="""package demo;
import net.fabricmc.fabric.api.client.event.lifecycle.v1.ClientTickEvents;
import me.shedaniel.autoconfig.AutoConfig;
class Runner {
 public static void main(String[] args){
  new Main().onInitializeClient();
  for(int n=0;n<5001;n++){
   boolean present=n%7!=0,world=n%5<2;
   var c=new ClientTickEvents.Client(present,world);
   ClientTickEvents.END_CLIENT_TICK.fire(c);
   ClientTickEvents.END_CLIENT_TICK.fire(c);
   System.out.println(n+"|"+present+"|"+world+"|"+c.opens+"|"+(c.screen==null?"world":c.screen.name));
  }
  if(AutoConfig.getConfigHolder(ModConfig.class).saves!=0)throw new AssertionError("unexpected save");
 }
}
"""
    with tempfile.TemporaryDirectory() as d:
        root=Path(d);entries={**sources,"Runner.java":runner,
            "net/fabricmc/api/ClientModInitializer.java":"package net.fabricmc.api;public interface ClientModInitializer{void onInitializeClient();}",
            "net/fabricmc/fabric/api/client/event/lifecycle/v1/ClientTickEvents.java":REG_SCREEN,
            "net/minecraft/network/chat/Component.java":"package net.minecraft.network.chat;public final class Component{}",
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
        return summary(c if c.returncode else invoke([java,"-cp",root,"demo.Runner"],root,90))
def rust_run(rustc,raw):
    blocks=raw.get("hooks",{}).get("client_tick_post",[])
    if len(blocks)!=1 or raw["converted"]!=raw["statements"] or any("TODO" in l for l in blocks[0]["lines"]):return {"ok":False}
    hook="\n".join(blocks[0]["lines"])
    with tempfile.TemporaryDirectory() as d:
        root=Path(d);p=root/"main.rs";binary=root/"run"
        p.write_text(f"""const ID:&str="demo";
struct Host{{present:bool,screen:&'static str,opens:u32}}
impl Host{{
 fn local_player(&self)->Option<()>{{self.present.then_some(())}}
 fn playing(&self)->bool{{self.screen=="world"}}
 fn open_mod_settings(&mut self,id:&str)->bool{{assert_eq!(id,ID);assert!(self.playing());self.opens+=1;self.screen="demo";true}}
}}
fn tick(host:&mut Host){{
{hook}
}}
fn main(){{
 for n in 0..5001{{
  let present=n%7!=0;let world=n%5<2;
  let mut host=Host{{present,screen:if world{{"world"}}else{{"other"}},opens:0}};
  tick(&mut host);tick(&mut host);
  println!("{{n}}|{{present}}|{{world}}|{{}}|{{}}",host.opens,host.screen);
 }}
}}
""")
        c=invoke([rustc,p,"--edition=2021","-o",binary],root,90)
        return summary(c if c.returncode else invoke([binary],root,90))
def main():
    p=argparse.ArgumentParser(description=__doc__)
    for k in ("native","backend","prior","prior-backend","rust","oracle","rustc","out"):p.add_argument("--"+k,required=True,type=Path)
    p.add_argument("--java",default="/usr/bin/java");p.add_argument("--root",type=Path,default=Path(__file__).resolve().parents[2]);a=p.parse_args();rows=[]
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
    def earlier(case):
        name,src,pos,event=case
        fs=[{"path":k,"text":v} for k,v in sorted(src.items())]
        return {"case":name,"unchanged":report(a.native,a.root,fs)==report(a.prior,a.root,fs) and core(a.backend,a.root,fs)==core(a.prior_backend,a.root,fs)}
    with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:reg=list(pool.map(earlier,read_cases()))
    assert (native_sha,backend_sha)==(digest(a.native),digest(a.backend)), "binary replaced during replay"
    proof={"scope":"Actual guarded registered AutoConfig screen; original/default native folder and core, JVM with minimal API doubles and independently generated Rust runtime. World-playing adapter scope, no gameplay claim.",
           "native_sha256":native_sha,"backend_sha256":backend_sha,"prior_sha256":digest(a.prior),"oracle_sha256":digest(a.oracle),"rows":rows,"previous_config_reads":reg}
    a.out.write_text(json.dumps(proof,indent=2)+"\n")
    assert all(r["exact_cli"] and r["exact_original_core_projection"] and r["native_jvm_equal"] and r["original_jvm_equal"] and not r["native_core"]["complete"] for r in rows if r["positive"])
    assert all(r["unchanged_prior"] for r in rows if not r["positive"])
    assert all(r["unchanged"] for r in reg)
if __name__=="__main__":main()
