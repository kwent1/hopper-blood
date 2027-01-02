#!/usr/bin/env python3
"""Flat typed config aliases exact-original; local holder alias extension separate."""
import argparse,concurrent.futures,json
from pathlib import Path
from stateful_class_hook_differential import report,digest
from config_alias_hook_differential import core,PROJ,cases as alias_cases
from config_persistence_replay import CASES as persistence_cases
from config_read_hook_differential import cases as read_cases
from config_screen_hook_differential import cases as screen_cases
from config_write_hook_differential import cases as write_cases
from config_flat_hook_differential import cases as flat_cases
from config_holder_hook_differential import fixture,jvm,rust_run,cases as holder_cases,FLAT,HOLDER,GET,SAVE,GETONLY
BOTH=GETONLY.replace("public boolean shown;","public boolean shown; public static void save(){AutoConfig.getConfigHolder(ModConfig.class).save();}")
def cases():
    for name,body,cfg in [
        ("flat_wrapper_alias","ModConfig c=ModConfig.get(); if(c.shown){c.shown=false;} c.shown=!c.shown; ModConfig.save();",BOTH),
        ("flat_direct_alias",f"ModConfig c={GET}; if(c.shown){{c.shown=false;}} c.shown=!c.shown; {SAVE}",FLAT),
        ("flat_direct_alias_literal",f"ModConfig c={GET}; c.shown=true; {SAVE}",FLAT),
        ("flat_alias_early_return",f"ModConfig c={GET}; if(c.shown)return; c.shown=false; {SAVE}",FLAT),
        ("flat_alias_branch_save",f"ModConfig c={GET}; if(!c.shown){{c.shown=true;{SAVE}}}",FLAT),
    ]:yield name,fixture(body,"",cfg),"exact"
    for name,body,count in [
        ("holder_local_alias",f"var h={HOLDER}; h.getConfig().shown=!h.getConfig().shown; h.save();",3),
        ("holder_plus_config_alias",f"var holder={HOLDER}; ModConfig c=holder.getConfig(); c.shown=!c.shown; holder.save();",4),
        ("holder_branch_alias",f"var h={HOLDER}; if(!h.getConfig().shown){{h.getConfig().shown=true;h.save();}}",4),
        ("holder_early_return",f"var h={HOLDER}; if(h.getConfig().shown)return; h.getConfig().shown=false; h.save();",5),
    ]:yield name,fixture(body),"extension"
    valid=f"var h={HOLDER}; h.getConfig().shown=true; h.save();"
    cases_neg=[
        ("alias_fresh_instance","ModConfig c=new ModConfig(); c.shown=true; "+SAVE),
        ("alias_null","ModConfig c=null; c.shown=true; "+SAVE),
        ("alias_rebound",f"ModConfig c={GET}; c=new ModConfig(); c.shown=true; {SAVE}"),
        ("alias_escape",f"ModConfig c={GET}; foreign(c); c.shown=true; {SAVE}"),
        ("alias_foreign_save",f"ModConfig c={GET}; c.shown=true; Other.save();"),
        ("alias_conditional_only",f"ModConfig c={GET}; if(c.shown){{c.shown=false;}} {SAVE}"),
        ("alias_return_after_write",f"ModConfig c={GET}; c.shown=true; if(c.shown)return; {SAVE}"),
        ("alias_missing_save",f"ModConfig c={GET}; c.shown=true;"),
        ("alias_duplicate_save",f"ModConfig c={GET}; c.shown=true; {SAVE} {SAVE}"),
        ("fake_holder_alias","var h=other.getConfigHolder(ModConfig.class); h.getConfig().shown=true; h.save();"),
        ("foreign_holder_alias","var h=AutoConfig.getConfigHolder(Other.class); h.getConfig().shown=true; h.save();"),
        ("wrong_holder_type",f"Object h={HOLDER}; h.getConfig().shown=true; h.save();"),
        ("holder_rebound",f"var h={HOLDER}; h=other(); h.getConfig().shown=true; h.save();"),
        ("holder_escape",f"var h={HOLDER}; foreign(h); h.getConfig().shown=true; h.save();"),
        ("holder_wrong_save",f"var h={HOLDER}; h.getConfig().shown=true; other.save();"),
        ("holder_different_save",f"var h={HOLDER}; h.getConfig().shown=true; {SAVE}"),
        ("unknown_rhs",f"var h={HOLDER}; h.getConfig().shown=unknown(); h.save();"),
        ("wrong_save_arity",f"var h={HOLDER}; h.getConfig().shown=true; h.save(1);"),
        ("after_save_effect",f"var h={HOLDER}; h.getConfig().shown=true; h.save(); foreign();"),
        ("different_holder_binding",f"var h={HOLDER}; var h2={HOLDER}; h.getConfig().shown=true; h2.save();"),
        ("wrong_second_config_alias",f"var h={HOLDER}; ModConfig c=new ModConfig(); c.shown=true; h.save();"),
        ("second_config_alias_rebound",f"var h={HOLDER}; ModConfig c=h.getConfig(); c=other(); c.shown=true; h.save();"),
        ("holder_conditional_only",f"var h={HOLDER}; if(h.getConfig().shown){{h.getConfig().shown=false;}} h.save();"),
        ("holder_return_after_write",f"var h={HOLDER}; h.getConfig().shown=true; if(h.getConfig().shown)return; h.save();"),
        ("unproved_var_config_alias",f"var c={GET}; c.shown=true; {SAVE}"),
        ("array_alias",f"ModConfig c[]={GET}; c.shown=true; {SAVE}"),
        ("invalid_generic_alias",f"ModConfig<String> c={GET}; c.shown=true; {SAVE}"),
    ]
    for name,body in cases_neg:yield name,fixture(body),"negative"
    for name,cfg in [
        ("unannotated_root",FLAT.replace('@Config(name="demo") ',"")),
        ("private_option",FLAT.replace("public boolean shown;","private boolean shown;")),
        ("static_option",FLAT.replace("public boolean shown;","public static boolean shown;")),
        ("fake_config_import",FLAT.replace("import me.shedaniel.autoconfig.annotation.Config;","import fake.Config;")),
        ("unknown_root_aggregate",FLAT.replace("public boolean shown;","public boolean shown; public Object unknown;")),
    ]:yield name,fixture(valid,"",cfg),"negative"
    m=fixture(valid)["Main.java"]
    for name,src in [
        ("missing_registration",m.replace("AutoConfig.register(ModConfig.class,GsonConfigSerializer::new);","")),
        ("wrong_registration",m.replace("AutoConfig.register(ModConfig.class","AutoConfig.register(Other.class")),
        ("wrong_serializer",m.replace("GsonConfigSerializer::new","CustomSerializer::new")),
        ("fake_holder_import",m.replace("import me.shedaniel.autoconfig.AutoConfig;","import fake.AutoConfig;")),
    ]:yield name,{"Main.java":src,"ModConfig.java":FLAT},"negative"
def main():
    p=argparse.ArgumentParser(description=__doc__)
    for k in ("native","backend","prior","prior-backend","rust","oracle","rustc","out","extension-out"):p.add_argument("--"+k,required=True,type=Path)
    p.add_argument("--java",default="/usr/bin/java");p.add_argument("--root",type=Path,default=Path(__file__).resolve().parents[2]);a=p.parse_args()
    native_sha=digest(a.native);backend_sha=digest(a.backend)
    def one(case):
        name,sources,kind=case
        fs=[{"path":k,"text":v} for k,v in sorted(sources.items())]
        n=report(a.native,a.root,fs);o=report(a.prior,a.root,fs);r=report(a.rust,a.root,fs)
        nc=core(a.backend,a.root,fs);oc=core(a.prior_backend,a.root,fs);rc=core(a.oracle,a.root,fs,True)
        row={"case":name,"kind":kind,"positive":kind!="negative","source":sources,"native_cli":n,"original_cli":r,"prior_cli":o,
             "native_core":nc,"original_core":rc,"prior_core":oc,"exact_cli":n==r,
             "exact_original_core_projection":all(nc[k]==rc[k] for k in PROJ),"unchanged_prior":n==o and nc==oc}
        if kind!="negative":
            j=jvm(a.java,sources);nn=rust_run(a.rustc,nc)
            row.update(jvm=j,native_runtime=nn,native_jvm_equal=j.get("ok") and nn.get("ok") and j.get("stdout_sha256")==nn.get("stdout_sha256"))
            if kind=="exact":
                rr=rust_run(a.rustc,rc)
                row.update(original_runtime=rr,original_jvm_equal=j.get("ok") and rr.get("ok") and j.get("stdout_sha256")==rr.get("stdout_sha256"))
            else:
                row.update(original_explicit_todo=rc["converted"]==0 and rc["statements"]>0 and all("TODO" in l for b in rc["hooks"]["client_tick_post"] for l in b["lines"]),
                           preserves_original_sunrise_source=nc["sunrise"]==rc["hooks"],
                           other_original_projection_equal=all(nc[k]==rc[k] for k in ("settings","classes","variables","kept","key_defaults")))
        print(name,kind,n["converted"],row["exact_cli"],row["exact_original_core_projection"],row["unchanged_prior"],row.get("native_jvm_equal"),flush=True)
        return row
    with concurrent.futures.ThreadPoolExecutor(max_workers=3) as pool:rows=list(pool.map(one,cases()))
    old_cases=([("read",name,src) for name,src,pos,event in read_cases()]+
               [("screen",name,src) for name,src,pos in screen_cases()]+
               [("alias",name,src) for name,src,pos in alias_cases()]+
               [("persistence",name,src) for name,(src,pos) in persistence_cases.items()]+
               [("write",name,src) for name,src,pos in write_cases()]+
               [("flat",name,src) for name,src,pos in flat_cases()]+
               [("holder",name,src) for name,src,pos in holder_cases()])
    def older(case):
        family,name,src=case
        fs=[{"path":k,"text":v} for k,v in sorted(src.items())]
        return {"family":family,"case":name,"unchanged":report(a.native,a.root,fs)==report(a.prior,a.root,fs) and core(a.backend,a.root,fs)==core(a.prior_backend,a.root,fs)}
    with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:reg=list(pool.map(older,old_cases))
    assert (native_sha,backend_sha)==(digest(a.native),digest(a.backend)),"binary replaced during replay"
    meta={"native_sha256":native_sha,"backend_sha256":backend_sha,"prior_sha256":digest(a.prior),"oracle_sha256":digest(a.oracle)}
    exact=[r for r in rows if r["kind"]=="exact"];extension=[r for r in rows if r["kind"]=="extension"];negative=[r for r in rows if r["kind"]=="negative"]
    proof={**meta,"scope":"Original-exact named flat typed-local AutoConfig alias write and save; full original/native CLI/core and actual JVM/original+native generated Rust; previous report regression and negative rollback controls. Local holder extension is separate receipt.",
           "rows":exact+negative,"previous_config_reports":reg}
    ext={**meta,"scope":"Beyond-original local standard holder alias extension. Original Hopper remains explicit TODO on each source. Actual JVM vs emitted native Rust state/save paths and explicit unchanged original Sunrise source projection; NOT original-exact conversion parity.",
         "rows":extension}
    a.out.write_text(json.dumps(proof,indent=2)+"\n");a.extension_out.write_text(json.dumps(ext,indent=2)+"\n")
    assert all(r["exact_cli"] and r["exact_original_core_projection"] and r["native_jvm_equal"] and r["original_jvm_equal"] and not r["native_core"]["complete"] for r in exact)
    assert all(r["native_jvm_equal"] and r["original_explicit_todo"] and r["preserves_original_sunrise_source"] and r["other_original_projection_equal"] and r["native_core"]["converted"]==r["native_core"]["statements"] and not r["native_core"]["complete"] for r in extension)
    assert all(r["unchanged_prior"] for r in negative)
    assert all(r["unchanged"] for r in reg)
    assert all(0<r["jvm"]["saved_paths"]<5001 for r in exact+extension if "early_return" in r["case"] or "branch" in r["case"])
if __name__=="__main__":main()
