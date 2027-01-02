#!/usr/bin/env python3
"""Closed direct write-return if: original capture, retained Java/Rust state proof."""
import argparse
import hashlib
import json
import os
import pathlib
import tempfile
import subprocess
import bounded_collection_replay as common
import retained_primitive_replay as rp
import retained_getter_replay as rg

HERE=pathlib.Path(__file__).resolve().parent
ON=rp.field('on','boolean');OFF=rp.field('off','boolean')
N=rp.field('n','int');TOTAL=rp.field('total','long');READY=rp.field('ready','boolean')
BOOL_SEEDS=[(True,True),(False,False),(True,False)]
WIDE_SEEDS=[(0,0,False),(2147483647,9223372036854775807,True),(-2147483648,-9223372036854775808,False)]
POSITIVE={
 "previous-effectful-getter-guard":(rg.GUARDS["effectful-getter"],[ON],rg.BOOL_SEEDS),
 "ordered-write-width-and-conditional-branches":(rg.source('static int n;static long total;static boolean ready;static boolean step(){n++;total+=n;ready=n>0;return ready&&total>0;}','if(!step()){n+=2;}else{total+=3L;}client.player.sendSystemMessage(Component.literal(""+n+"/"+total+"/"+ready));'),[N,TOTAL,READY],WIDE_SEEDS),
 "two-qualified-condition-calls":(rg.source('static int n;static boolean go(){n++;return n>0;}','if(Main.go()){n+=2;}if(!Main.go()){n+=4;}'),[N],[(0,),(2147483647,),(-2147483648,)]),
 "constant-false-after-write":(rg.source('static int n;static boolean skip(){n++;return false;}','if(skip()){n+=2;}n+=3;'),[N],[(0,),(2147483647,),(-2147483648,)]),
 "repeat-arm-ordered-condition":(rg.source('static int n;static boolean ready;static boolean step(){++n;ready=n>0;return ready;}','if(step()){n+=2;}else{if(step())n+=3;}client.player.sendSystemMessage(Component.literal(""+n+"/"+ready));'),[N,READY],[(1,False),(2147483647,True),(-2147483648,False)]),
}
GUARDS={
 "qualified-write-target-and-return-unproved":rg.source('static boolean on;static int n;static boolean step(){Main.n++;Main.on=Main.n>0;return Main.on;}','if(!Main.step())n+=2;on=!on;'),
 "effect-self-recursion":rg.source('static boolean on;static boolean f(){on=true;return f();}','if(f())return;on=!on;'),
 "effect-mutual-recursion":rg.source('static boolean on;static boolean f(){on=true;return g();}static boolean g(){return f();}','if(f())return;on=!on;'),
 "effect-unknown-prefix-call":rg.source('static boolean on;static boolean f(){on=true;unknown();return on;}','if(f())return;on=!on;'),
 "effect-short-circuit":rg.source('static boolean on;static boolean f(){on=true;return on;}','if(false&&f())return;on=!on;'),
 "effect-value-local":rg.source('static boolean on;static boolean f(){on=true;return on;}','boolean x=f();if(x)return;on=!on;'),
 "effect-loop-condition":rg.source('static boolean on;static boolean f(){on=true;return on;}','while(f()){on=!on;}'),
 "effect-reference-escape":rg.source('static boolean on;static boolean f(){on=true;return on;}void escape(){unknown(Main::f);}','if(f())return;on=!on;'),
 "effect-overload":rg.source('static boolean on;static boolean f(){on=true;return on;}static boolean f(int n){return false;}','if(f())return;on=!on;'),
 "effect-private-kept-owner":rg.source('private static boolean on;static boolean f(){on=true;return on;}','if(f())return;on=!on;'),
 "effect-other-method-owner":rg.source('static boolean on;static boolean f(){on=true;return on;}void leak(){on=false;}','if(f())return;on=!on;'),
 "effect-other-receiver":rg.source('static boolean on;static boolean f(){on=true;return on;}','if(other.f())return;on=!on;'),
 "effect-argument":rg.source('static boolean on;static boolean f(boolean x){on=x;return on;}','if(f(true))return;on=!on;'),
 "effect-partial-branch":rg.source('static boolean on;static boolean f(){on=true;return on;}','if(f()){unknown();}on=!on;'),
 "effect-captured-condition":rg.source('static boolean on;static boolean f(){on=true;return on;}','other.run(()->{if(f())return;});on=!on;'),
 "effect-unknown-prefix-rhs":rg.source('static boolean on;static boolean f(){on=unknown();return on;}','if(f())return;on=!on;'),
 "effect-reflective-owner":rg.source('static boolean on;static boolean f(){on=true;return on;}void reflect(){Main.class.getDeclaredMethod("f");}','if(f())return;on=!on;'),
}

def original_model(rustc,root,stock,trace,seeds):
    """Execute exact previous original classes/Kept output (recording ABI model)."""
    assert [x[0] for x in stock["classes"]]==["main"]
    class_source=stock["classes"][0][1]
    assert 'pub fn both() -> bool' in class_source and 'Self::off().set(false)' in class_source
    decls="\n".join(v[1] for v in stock["variables"])
    body="\n".join(stock["hooks"]["client_tick_post"][0]["lines"])
    blocks=[]
    for off,on in seeds:
        blocks.append(f'classes::main::Main::off().set({rp.rvalue(off,"boolean")});ON.store({rp.rvalue(on,"boolean")},Relaxed);for _ in 0..3{{hook();trace.push(format!("S:{{}}/{{}}",classes::main::Main::off().get(),ON.load(Relaxed)));}}')
    model=rp.ATOMIC+"""
    #[allow(dead_code)] mod classes {
        use std::sync::{Mutex,OnceLock};
        pub struct Kept<T:Copy>{init:fn()->T,slot:OnceLock<Mutex<T>>}
        impl<T:Copy> Kept<T>{
            pub const fn new(init:fn()->T)->Self{Self{init,slot:OnceLock::new()}}
            pub fn get(&self)->T{*self.slot.get_or_init(||Mutex::new((self.init)())).lock().unwrap()}
            pub fn set(&self,value:T){*self.slot.get_or_init(||Mutex::new((self.init)())).lock().unwrap()=value;}
        }
        pub mod main {
    """+class_source+"\n}\n}\n"+decls+"\nfn hook(){\n"+body+"\n}\n#[test] fn run(){let mut trace=Vec::new();"+"".join(blocks)+f"assert_eq!(trace,vec!{json.dumps(trace)});}}" 
    path=root/"original-model.rs";path.write_text(model)
    out={}
    for flag in ["debug","optimized"]:
        exe=root/("original-model-"+flag)
        args=[rustc,"--test","--edition=2024","--crate-name","original_effect"]
        if flag=="optimized":args+=["-O"]
        common.run([*args,path,"-o",exe])
        out[flag]=common.run([exe]).decode().strip()
    return {"source_sha256":hashlib.sha256(model.encode()).hexdigest(),"recording_trace":trace,"debug_passed":True,"optimized_passed":True,"output":out}

def main():
 p=argparse.ArgumentParser(description=__doc__)
 for role in ('baseline','baseline_backend','backend','reference','oracle','java','cargo','rustc','horizon','sunrise','horizon_lock','sunrise_lock','target'):
  p.add_argument('--'+role.replace('_','-'),type=pathlib.Path,required=True)
 p.add_argument('--front',type=pathlib.Path)
 p.add_argument('--reuse-sdk',type=pathlib.Path)
 a=p.parse_args()
 raw=json.loads((HERE/'retained-effect-original.json').read_text());sha=hashlib.sha256(json.dumps(raw).encode()).hexdigest()
 assert sha.startswith('b2e1c89a');repair=rg.corrected(raw)
 fixtures={name:(files,'positive',fields,seeds,files,None) for name,(files,fields,seeds) in POSITIVE.items()}
 fixtures['actual-161-raw']=(raw,'positive',[OFF,ON],BOOL_SEEDS,repair,161)
 fixtures['actual-161-proper-import']=(repair,'positive',[OFF,ON],BOOL_SEEDS,repair,161)
 fixtures.update({name:(files,'refuse',[],[],None,None) for name,files in GUARDS.items()})
 prior=rg.previous_cases()
 prior.update({'getter-positive-'+name:files for name,(files,_,_) in rg.POSITIVE.items()})
 prior.update({'getter-guard-'+name:files for name,files in rg.GUARDS.items() if name!='effectful-getter'})
 for row in json.loads((HERE/'retained-getter-original.json').read_text()):
  i=row['row']
  if i==161:continue
  prior['getter-original-'+str(i)+'-raw']=row['files']
  prior['getter-original-'+str(i)+'-proper']=rg.corrected(row['files'])
 assert len(prior)==103
 fixtures.update({'previous-'+name:(files,'prior',[],[],None,None) for name,files in prior.items()})
 rows=[];cases={'horizon':[],'sunrise':[]};old_model=None
 hashes={}
 for role in ('baseline','baseline_backend','backend','reference','oracle','front'):
  path=getattr(a,role)
  if path:
   with path.open('rb') as f:hashes[role]=hashlib.file_digest(f,'sha256').hexdigest()
 reuse=json.loads(a.reuse_sdk.read_text()) if a.reuse_sdk else None
 if reuse:
  for role in ('baseline','baseline_backend','backend','reference','oracle'):assert hashes[role]==reuse['binary_sha256'][role],role
 with tempfile.TemporaryDirectory(prefix='hopper-retained-effect-') as td:
  root=pathlib.Path(td);lib=root/'library';lib.mkdir();env=dict(os.environ);env.pop('HOPPER_BLOOD_NATIVE_CONVERT',None);env['HOPPER_RUST_BIN']=str(root/'no-fallback')
  for name,(files,mode,fields,seeds,runtime_files,index) in fixtures.items():
   folder=root/name;folder.mkdir()
   for src in files:
    path=folder/src['path'];path.parent.mkdir(parents=True,exist_ok=True);path.write_text(src['text'])
   req=json.dumps(files).encode();old=common.front(a.baseline,folder,lib,env);stock_cli=common.front(a.reference,folder,lib,env)
   old_core=common.js([a.baseline_backend],input=req);old_core['classes']=old_core['classes']['files']
   stock=common.js([a.oracle,lib],input=req);blood=common.js([a.backend],input=req);new_classes=blood['classes'];blood['classes']=blood['classes']['files']
   projection={k:blood[k] for k in old};exact=projection==old;core_exact=all(old_core[k]==blood[k] for k in common.FIELDS)
   if a.front:assert common.front(a.front,folder,lib,env)==projection,(name,projection)
   trace=None;diff=[k for k in common.FIELDS if stock[k]!=blood[k]]
   if mode=='positive':
    assert not blood['complete'] and blood['converted']==blood['statements']>old['converted'],(name,blood)
    assert sorted(v[0] for v in blood['variables'])==sorted(f[1] for f in fields),(name,blood['variables'])
    trace=rg.java_trace(a.java,runtime_files,folder,root,fields,seeds)
    if index==161:
     assert stock['converted']==stock['statements']==blood['converted']==blood['statements']==3
     assert blood['classes']==old_core['classes'] and not new_classes['keeps']
     assert [x[0] for x in stock['variables']]==['ON']
     if name.endswith('proper-import'):old_model=original_model(a.rustc,root,stock,trace,seeds)
    for target,key in [('horizon','hooks'),('sunrise','sunrise')]:
     lines=blood[key].get('client_tick_post',blood['hooks']['client_tick_post'])[0]['lines']
     assert not any(l.strip().startswith('// TODO') for l in lines),name
     cases[target].append((lines,blood['variables'],trace,fields,seeds))
   else:
    assert exact and core_exact,(name,projection,old,blood,old_core)
   rows.append({'case':name,'mode':mode,'original_capture_row':index,'baseline_exact':exact,'baseline_core_exact':core_exact,'source_sha256':hashlib.sha256(req).hexdigest(),'baseline':[old['converted'],old['statements']],'blood':[blood['converted'],blood['statements']],'rust':[stock['converted'],stock['statements']],'original_core_differences':diff,'original_cli_exact':stock_cli==projection,'java_rust_expected_trace':trace})
  sdk={}
  if reuse:
   assert rows==reuse['rows']
   assert old_model['source_sha256']==reuse['original_kept_recording_model']['source_sha256'] and old_model['recording_trace']==reuse['original_kept_recording_model']['recording_trace']
  for target,path,lock in [('horizon',a.horizon,a.horizon_lock),('sunrise',a.sunrise,a.sunrise_lock)]:
   if reuse:
    host_parts=[common.RUST_PREFIX]
    for i,(lines,decls,trace,fields,seeds) in enumerate(cases[target]):
     code="\n".join(lines);vars_code="\n".join(v[1] for v in decls)
     host_parts.append(f"mod case_{i}{{\n{rp.ATOMIC}use mod_api::Text;\n{vars_code}\nfn hook(host:&mut dyn mod_api::ClientHost){{\n{code}\n}}\n}}")
    previous=reuse["sdk"][target]
    assert previous["host_source_sha256"]==hashlib.sha256("\n".join(host_parts).encode()).hexdigest()
    assert previous["sdk_manifest_sha256"]==hashlib.sha256((path/"Cargo.toml").read_bytes()).hexdigest()
    assert previous["cases"]==len(cases[target]) and previous["actual_sdk_host_typecheck"]=="passed" and previous["recording_rust_runtime"]=="passed" and previous["optimized_rust_runtime"]=="passed"
    sdk[target]=previous
   else:sdk[target]=rp.sdk_checks(a,target,path,lock,root,cases[target])
  print(json.dumps({'cases':len(rows),'positive':sum(r['mode']=='positive' for r in rows),'prior_unchanged':sum(r['mode']=='prior' and r['baseline_exact'] and r['baseline_core_exact'] for r in rows),'refusal_guards':sum(r['mode']=='refuse' for r in rows),'default_cli_replays':len(rows) if a.front else 0,'original_capture_sha256':sha,'original_proper_import_sha256':hashlib.sha256(json.dumps(repair).encode()).hexdigest(),'original_kept_recording_model':old_model,'sdk':sdk,'reused_sdk_verified_source_hashes':bool(reuse),'binary_sha256':hashes,'rows':rows},indent=2))
if __name__=='__main__':main()
