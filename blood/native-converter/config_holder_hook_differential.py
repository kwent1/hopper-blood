#!/usr/bin/env python3
"""Registered wrapperless direct AutoConfig holder: actual Rust/Blood and JVM state."""
import argparse,concurrent.futures,json
from pathlib import Path
from stateful_class_hook_differential import report,digest
from config_alias_hook_differential import core,PROJ,cases as alias_cases
from config_persistence_replay import CASES as persistence_cases
from config_read_hook_differential import cases as read_cases
from config_screen_hook_differential import cases as screen_cases
from config_write_hook_differential import cases as write_cases
from config_flat_hook_differential import source,jvm,rust_run,cases as flat_cases
from config_persistence_replay import CONFIG as OLD_UNANNOTATED

HOLDER="AutoConfig.getConfigHolder(ModConfig.class)"
GET=HOLDER+".getConfig()"
SAVE=HOLDER+".save();"
FLAT='package demo; import me.shedaniel.autoconfig.ConfigData; import me.shedaniel.autoconfig.annotation.Config; @Config(name="demo") public class ModConfig implements ConfigData { public boolean shown; }'
RICH=FLAT.replace("import me.shedaniel.autoconfig.ConfigData;","import me.shedaniel.autoconfig.ConfigData; import me.shedaniel.autoconfig.annotation.ConfigEntry;").replace("public boolean shown;","public boolean shown; @ConfigEntry.BoundedDiscrete(min=1,max=20) public int size=5; public Mode mode=Mode.RIGHT; public enum Mode {LEFT,RIGHT,IN_THE_MIDDLE;}")
WRAPPERS=FLAT.replace("import me.shedaniel.autoconfig.ConfigData;","import me.shedaniel.autoconfig.ConfigData; import me.shedaniel.autoconfig.AutoConfig;")
GETONLY=WRAPPERS.replace("public boolean shown;","public boolean shown; public static ModConfig get(){return AutoConfig.getConfigHolder(ModConfig.class).getConfig();}")
SAVEONLY=WRAPPERS.replace("public boolean shown;","public boolean shown; public static void save(){AutoConfig.getConfigHolder(ModConfig.class).save();}")
DEFAULT=GET+".shown=true; "+SAVE
def fixture(body=DEFAULT,init="",cfg=FLAT):return source(body,init,cfg)
def cases():
    for name,body,init,cfg in [
        ("literal_direct_holder",DEFAULT,"",FLAT),
        ("toggle_direct_holder",f"{GET}.shown=!{GET}.shown; {SAVE}","",FLAT),
        ("guarded_direct_holder",f"if({GET}.shown)return; {GET}.shown=false; {SAVE}","",FLAT),
        ("branch_direct_holder",f"if(!{GET}.shown){{{GET}.shown=true;{SAVE}}}","",FLAT),
        ("retained_direct_holder_init",f"config.shown=!config.shown; {SAVE}",f"config={GET};",FLAT),
        ("direct_holder_read",f'if(client.player==null)return; if({GET}.shown){{client.player.sendSystemMessage(Component.literal("Hi"));}}',"",FLAT),
        ("retained_direct_holder_read",'if(client.player==null)return; if(config.shown){client.player.sendSystemMessage(Component.literal("Hi"));}',f"config={GET};",FLAT),
        ("direct_holder_screen",'if(client.screen==null){client.setScreen(AutoConfig.getConfigScreen(ModConfig.class,client.screen).get());}',"",FLAT),
        ("direct_holder_range_read",f'if(client.player==null)return; if({GET}.size>3){{client.player.sendSystemMessage(Component.literal("Hi"));}}',"",RICH),
        ("direct_holder_enum_read",f'if(client.player==null)return; if({GET}.mode==ModConfig.Mode.LEFT){{client.player.sendSystemMessage(Component.literal("Hi"));}}',"",RICH),
        ("one_get_wrapper",f"ModConfig.get().shown=!ModConfig.get().shown; {SAVE}","",GETONLY),
        ("one_save_wrapper",f"{GET}.shown=!{GET}.shown; ModConfig.save();","",SAVEONLY),
    ]:yield name,fixture(body,init,cfg),True
    m=fixture()["Main.java"]
    for name,fs in [
        ("missing_config_annotation",fixture(cfg=FLAT.replace('@Config(name="demo") ',""))),
        ("unannotated_two_wrappers_direct",fixture(f"{GET}.shown=!{GET}.shown; {SAVE}",cfg=OLD_UNANNOTATED)),
        ("fake_config_data_import",fixture(cfg=FLAT.replace("import me.shedaniel.autoconfig.ConfigData;","import fake.ConfigData;"))),
        ("path_like_annotation",fixture(cfg=FLAT.replace('name="demo"','name="../demo"'))),
        ("empty_annotation",fixture(cfg=FLAT.replace('name="demo"','name=""'))),
        ("nonliteral_annotation",fixture(cfg=FLAT.replace('name="demo"','name=foreign()'))),
        ("fake_annotation_import",fixture(cfg=FLAT.replace("import me.shedaniel.autoconfig.annotation.Config;","import fake.Config;"))),
        ("private_field",fixture(cfg=FLAT.replace("public boolean shown;","private boolean shown;"))),
        ("static_field",fixture(cfg=FLAT.replace("public boolean shown;","public static boolean shown;"))),
        ("false_wrapper",fixture(cfg=FLAT.replace("public boolean shown;","public boolean shown; public static ModConfig get(){return null;}"))),
        ("observable_wrapper",fixture(cfg=FLAT.replace("public boolean shown;","public boolean shown; public static void save(){foreign();}"))),
        ("unknown_aggregate",fixture(cfg=FLAT.replace("public boolean shown;","public boolean shown; public Object unknown;"))),
        ("wrong_holder_save",fixture(GET+".shown=true; AutoConfig.getConfigHolder(Other.class).save();")),
        ("wrong_holder_write",fixture("AutoConfig.getConfigHolder(Other.class).getConfig().shown=true; "+SAVE)),
        ("fake_holder_write",fixture("other.getConfigHolder(ModConfig.class).getConfig().shown=true; "+SAVE)),
        ("fake_holder_save",fixture(GET+".shown=true; other.getConfigHolder(ModConfig.class).save();")),
        ("wrong_save_arity",fixture(GET+".shown=true; "+HOLDER+".save(1);")),
        ("missing_save",fixture(GET+".shown=true;")),
        ("return_after_write",fixture(f"{GET}.shown=true; if({GET}.shown)return; {SAVE}")),
        ("conditional_only_then_save",fixture(f"if({GET}.shown){{{GET}.shown=false;}} {SAVE}")),
        ("side_effect_after_save",fixture(DEFAULT+" foreign();")),
        ("double_save",fixture(DEFAULT+" "+SAVE)),
        ("uninitialized_slot",fixture("config.shown=true; "+SAVE)),
        ("fresh_wrong_instance",fixture("config.shown=true; "+SAVE,"config=new ModConfig();")),
        ("malformed_installer",fixture("config.shown=true; "+SAVE,f"return config={GET};")),
        ("unknown_rhs",fixture(GET+".shown=foreign(); "+SAVE)),
        ("fake_autoconfig_import",{"Main.java":m.replace("import me.shedaniel.autoconfig.AutoConfig;","import fake.AutoConfig;"),"ModConfig.java":FLAT}),
        ("missing_registration",{"Main.java":m.replace("AutoConfig.register(ModConfig.class,GsonConfigSerializer::new);",""),"ModConfig.java":FLAT}),
        ("wrong_serializer",{"Main.java":m.replace("GsonConfigSerializer::new","CustomSerializer::new"),"ModConfig.java":FLAT}),
        ("wrong_registration_class",{"Main.java":m.replace("AutoConfig.register(ModConfig.class","AutoConfig.register(Other.class"),"ModConfig.java":FLAT}),
        ("unproved_range_write",fixture(GET+".size=7; "+SAVE,"",RICH)),
        ("unproved_enum_write",fixture(GET+".mode=ModConfig.Mode.LEFT; "+SAVE,"",RICH)),
        ("unguarded_screen",fixture("client.setScreen(AutoConfig.getConfigScreen(ModConfig.class,client.screen).get());")),
        ("wrong_parent_screen",fixture("if(client.screen==null){client.setScreen(AutoConfig.getConfigScreen(ModConfig.class,foreign()).get());}")),
        ("missing_registration_read",{"Main.java":fixture(f'if(client.player==null)return; if({GET}.shown){{client.player.sendSystemMessage(Component.literal("Hi"));}}')["Main.java"].replace("AutoConfig.register(ModConfig.class,GsonConfigSerializer::new);",""),"ModConfig.java":FLAT}),
    ]:yield name,fs,False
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
               [("write",name,src) for name,src,pos in write_cases()]+
               [("flat",name,src) for name,src,pos in flat_cases()])
    def older(case):
        family,name,src=case
        fs=[{"path":k,"text":v} for k,v in sorted(src.items())]
        return {"family":family,"case":name,"unchanged":report(a.native,a.root,fs)==report(a.prior,a.root,fs) and core(a.backend,a.root,fs)==core(a.prior_backend,a.root,fs)}
    with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:reg=list(pool.map(older,old_cases))
    assert (native_sha,backend_sha)==(digest(a.native),digest(a.backend)),"binary replaced during replay"
    proof={"scope":"Actual original/native wrapperless or one exact wrapper named AutoConfig root; registered source holder chain, exact resolved field or standard external generic receiver+field identity; actual JVM and independently emitted Rust state/write path/read/screen recording; no arbitrary storage/game or identical I/O claim.",
           "native_sha256":native_sha,"backend_sha256":backend_sha,"prior_sha256":digest(a.prior),"oracle_sha256":digest(a.oracle),"rows":rows,"previous_config_reports":reg}
    a.out.write_text(json.dumps(proof,indent=2)+"\n")
    assert all(r["exact_cli"] and r["exact_original_core_projection"] and r["native_jvm_equal"] and r["original_jvm_equal"] and not r["native_core"]["complete"] for r in rows if r["positive"])
    assert all(r["unchanged_prior"] for r in rows if not r["positive"])
    assert all(r["unchanged"] for r in reg)
    assert all(r["jvm"]["chat_observations"]>0 for r in rows if r["positive"] and r["case"].endswith("_read"))
    assert all(0<r["jvm"]["saved_paths"]<5001 for r in rows if r["case"] in ("guarded_direct_holder","branch_direct_holder"))
    assert all(r["jvm"]["screen_opens"]>0 for r in rows if r["case"]=="direct_holder_screen")
if __name__=="__main__":main()
