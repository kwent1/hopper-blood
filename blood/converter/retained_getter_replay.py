#!/usr/bin/env python3
"""Original retained getter cluster, import-only repair, JVM/Rust state proof."""
import argparse
import hashlib
import json
import os
import pathlib
import subprocess
import tempfile
import bounded_collection_replay as common
import retained_primitive_replay as rp

HERE=pathlib.Path(__file__).resolve().parent
ORIGINAL_HASHES={157:'4bafb310',158:'d66f6dce',159:'2327b25e',160:'9aae775d',161:'b2e1c89a',162:'c4ebc1ee',163:'ad3e4717'}
ON=rp.field('on','boolean');TICKS=rp.field('ticks','int');LAST=rp.field('last','long')
BOOL_SEEDS=[(False,),(True,),(False,)]
SEEDS=[(0,0),(2147483647,9223372036854775807),(-2147483648,-9223372036854775808)]

def source(members,code):
    return [{"path":"Main.java","text":"package demo; import net.fabricmc.fabric.api.client.event.lifecycle.v1.ClientTickEvents; import net.minecraft.network.chat.Component; class Main {"+members+" void init(){ClientTickEvents.END_CLIENT_TICK.register(client->{"+code+"});}}"}]

def corrected(files):
    out=[dict(f) for f in files]
    old='package demo;\n';assert out[0]['text'].count(old)==1
    out[0]['text']=out[0]['text'].replace(old,old+'import net.minecraft.client.KeyMapping;\nimport org.lwjgl.glfw.GLFW;\n',1)
    return out

POSITIVE={
    "retained-widened-return-rhs":(source('static int ticks;static long last;static int get(){return ticks;}static long wide(){return get();}static int wrap(int n){return n+1;}','ticks++;last=wide();if(get()>wrap(2147483647)){last=wide();}client.player.sendSystemMessage(Component.literal(""+get()+"/"+last));'),[TICKS,LAST],SEEDS),
    "literal-long-argument-and-fresh-field-read":(source('static int ticks;static long last;static long add(long n){return n+ticks;}static boolean enough(){return ticks>0;}','last=add(3000000000L);if(enough())ticks++;last=add(2);client.player.sendSystemMessage(Component.literal(""+ticks+"/"+last));'),[TICKS,LAST],SEEDS),
    "literal-boolean-argument-and-zero-arg-return":(source('static boolean on;static boolean isOn(){return on;}static boolean invert(boolean b){return !b;}','if(isOn()){on=invert(true);}else{on=invert(false);}client.player.sendSystemMessage(Component.literal(""+isOn()));'),[ON],BOOL_SEEDS),
    "literal-overflow-and-read-after-store":(source('static int ticks;static int min(){return -2147483648;}static int neg(int n){return -n;}static int observed(){return ticks;}','ticks=neg(-2147483648);if(observed()==min())ticks++;client.player.sendSystemMessage(Component.literal(""+observed()));'),[TICKS],[(0,),(2147483647,),(-2147483648,)]),
}
GUARDS={
    "unbraced-else-owner-boundary":source('static boolean on;static boolean isOn(){return on;}static boolean invert(boolean b){return !b;}','if(isOn())on=invert(true);else on=invert(false);client.player.sendSystemMessage(Component.literal(""+isOn()));'),
    "effectful-getter":source('static boolean on;static boolean get(){on=true;return on;}','if(get())return;on=!on;'),
    "overloaded-name":source('static boolean on;static boolean get(){return on;}static boolean get(int n){return true;}','if(get())return;on=!on;'),
    "method-reference-escape":source('static boolean on;static boolean get(){return on;}void leak(){other.run(Main::get);}','if(get())return;on=!on;'),
    "unknown-receiver":source('static boolean on;boolean get(){return on;}','if(other.get())return;on=!on;'),
    "other-method-writes-owner":source('static boolean on;static boolean get(){return on;}void mutate(){on=true;}','if(get())return;on=!on;'),
    "mutual-recursion":source('static boolean on;static boolean a(){return b();}static boolean b(){return a();}','if(a())return;on=!on;'),
    "unknown-argument":source('static boolean on;static boolean get(boolean arg){return arg&&on;}','if(get(unknown()))return;on=!on;'),
    "nonliteral-local-argument":source('static boolean on;static boolean get(boolean arg){return arg&&on;}','boolean b=on;if(get(b))return;on=!on;'),
    "reflection-escape":source('static boolean on;static boolean get(){return on;}void reflect(){Main.class.getDeclaredMethod("get");}','if(get())return;on=!on;'),
    "private-mutable-kept-boundary":source('private static boolean on;static boolean get(){return on;}','if(get())return;on=!on;'),
    "public-getter-open":source('static boolean on;public static boolean get(){return on;}','if(get())return;on=!on;'),
    "external-caller":source('static boolean on;static boolean get(){return on;}','if(get())return;on=!on;')+[{"path":"Other.java","text":"package demo; class Other {boolean test(){return Main.get();}}"}],
    "subclass-dynamic-dispatch":source('static boolean on;boolean get(){return on;}','if(get())return;on=!on;')+[{"path":"Other.java","text":"package demo; class Other extends Main {boolean get(){return false;}}"}],
}

KEY="""package net.minecraft.client;
public final class KeyMapping {public KeyMapping(String name,int code,String group){}}"""
GLFW="""package org.lwjgl.glfw;
public final class GLFW {public static final int GLFW_KEY_G=71;}"""

def java_trace(java,files,folder,root,fields,seeds):
    runtime=root/('jvm-source-'+folder.name);runtime.mkdir()
    for src in files:
        path=runtime/src['path'];path.parent.mkdir(parents=True,exist_ok=True);path.write_text(src['text'])
    stubs=root/'stubs';stubs.mkdir(exist_ok=True)
    blocks=[]
    for seed in seeds:
        init=''.join('Main.'+f[0]+'='+rp.jvalue(v,f[2])+';' for f,v in zip(fields,seed))
        state='+"/"+'.join('Main.'+f[0] for f in fields)
        blocks.append(init+'for(int i=0;i<3;i++){ClientTickEvents.END_CLIENT_TICK.fire();System.out.println("S:"+'+state+');}')
    probe='package demo;import net.fabricmc.fabric.api.client.event.lifecycle.v1.ClientTickEvents; class Probe{public static void main(String[] a){new Main().init();'+''.join(blocks)+'}}'
    for name,data in [('ClientTickEvents.java',rp.EVENT),('Component.java',common.COMPONENT),('KeyMapping.java',KEY),('GLFW.java',GLFW),('Probe.java',probe)]: (stubs/name).write_text(data)
    dest=root/('jvm-'+folder.name);dest.mkdir()
    common.run([java,'-m','jdk.compiler/com.sun.tools.javac.Main','-d',dest,*sorted(runtime.rglob('*.java')),*sorted(stubs.glob('*.java'))])
    return common.run([java,'-cp',dest,'demo.Probe']).decode().splitlines()

def previous_cases():
    out={name:files for name,(files,_,_) in rp.POSITIVE.items()}
    for name,(filename,expected,_) in rp.CAPTURES.items():
        files=json.loads((HERE/filename).read_text());assert hashlib.sha256(json.dumps(files).encode()).hexdigest()==expected;out[name]=files
    out.update(rp.GUARDS);out.update(rp.prior_fixtures());assert len(out)==74
    return out

def main():
    p=argparse.ArgumentParser(description=__doc__)
    for role in ('baseline','baseline_backend','backend','reference','oracle','java','cargo','rustc','horizon','sunrise','horizon_lock','sunrise_lock','target'):
        p.add_argument('--'+role.replace('_','-'),type=pathlib.Path,required=True)
    p.add_argument('--front',type=pathlib.Path);a=p.parse_args()
    original=HERE.parents[1]/'core/src/convert/own.rs';source_text=original.read_text();assert all(pattern in source_text for pattern in ['Main.isOn()', 'isOff()', 'twice(2) + 1 > LIMIT', 'half() > 0'])
    captures=json.loads((HERE/'retained-getter-original.json').read_text());assert len(captures)==7
    sources={};fixtures={name:(files,'positive',fields,seeds,files,None) for name,(files,fields,seeds) in POSITIVE.items()}
    for row in captures:
        index=row['row'];files=row['files'];sha=hashlib.sha256(json.dumps(files).encode()).hexdigest();assert sha==row['normalized_request_sha256'] and sha.startswith(ORIGINAL_HASHES[index]);repair=corrected(files)
        sources[str(index)]={'normalized_request_sha256':sha,'import_only_repaired_sha256':hashlib.sha256(json.dumps(repair).encode()).hexdigest(),'added_imports':['net.minecraft.client.KeyMapping','org.lwjgl.glfw.GLFW']}
        for variant,data in [('raw',files),('proper-import',repair)]:
            name=f'original-{index}-{variant}';fixtures[name]=(data,'positive' if index<=160 else 'refuse',[ON],BOOL_SEEDS,repair,index)
    fixtures.update({name:(files,'refuse',[],[],None,None) for name,files in GUARDS.items()})
    fixtures.update({'prior-'+name:(files,'prior',[],[],None,None) for name,files in previous_cases().items()})
    rows=[];cases={'horizon':[],'sunrise':[]}
    with tempfile.TemporaryDirectory(prefix='hopper-retained-getter-') as td:
        root=pathlib.Path(td);lib=root/'library';lib.mkdir();env=dict(os.environ);env.pop('HOPPER_BLOOD_NATIVE_CONVERT',None);env['HOPPER_RUST_BIN']=str(root/'no-fallback')
        for name,(files,mode,fields,seeds,runtime_files,index) in fixtures.items():
            folder=root/name;folder.mkdir()
            for src in files:
                path=folder/src['path'];path.parent.mkdir(parents=True,exist_ok=True);path.write_text(src['text'])
            req=json.dumps(files).encode();old=common.front(a.baseline,folder,lib,env);stock_cli=common.front(a.reference,folder,lib,env)
            old_core=common.js([a.baseline_backend],input=req);old_core['classes']=old_core['classes']['files']
            stock=common.js([a.oracle,lib],input=req);blood=common.js([a.backend],input=req);blood['classes']=blood['classes']['files']
            projection={k:blood[k] for k in old};exact=projection==old;core_exact=all(old_core[k]==blood[k] for k in common.FIELDS)
            if a.front:assert common.front(a.front,folder,lib,env)==projection,(name,projection)
            trace=None;diff=[k for k in common.FIELDS if stock[k]!=blood[k]]
            if mode=='positive':
                assert not blood['complete'] and blood['converted']==blood['statements']>old['converted'],(name,blood)
                assert sorted(v[0] for v in blood['variables'])==sorted(f[1] for f in fields),(name,blood['variables'])
                if index is not None:
                    assert all(k=='classes' for k in diff),(name,diff,stock,blood)
                    # Prior class projection remains unchanged, no new Kept
                    # backing field or recursive/effectful class rewrite.
                    assert blood['classes']==old_core['classes'],(name,blood['classes'],old_core['classes'])
                trace=java_trace(a.java,runtime_files,folder,root,fields,seeds)
                for target,key in [('horizon','hooks'),('sunrise','sunrise')]:
                    lines=blood[key].get('client_tick_post',blood['hooks']['client_tick_post'])[0]['lines']
                    assert not any(l.strip().startswith('// TODO') for l in lines),name
                    cases[target].append((lines,blood['variables'],trace,fields,seeds))
            else:
                assert exact and core_exact,(name,projection,old,blood,old_core)
            rows.append({'case':name,'mode':mode,'original_capture_row':index,'baseline_exact':exact,'baseline_core_exact':core_exact,'source_sha256':hashlib.sha256(req).hexdigest(),'baseline':[old['converted'],old['statements']],'blood':[blood['converted'],blood['statements']],'rust':[stock['converted'],stock['statements']],'original_core_differences':diff,'original_cli_exact':stock_cli==projection,'java_rust_expected_trace':trace})
        sdk={target:rp.sdk_checks(a,target,path,lock,root,cases[target]) for target,path,lock in [('horizon',a.horizon,a.horizon_lock),('sunrise',a.sunrise,a.sunrise_lock)]}
        hashes={}
        for role in ('baseline','baseline_backend','backend','reference','oracle','front'):
            path=getattr(a,role)
            if path:
                with path.open('rb') as f:hashes[role]=hashlib.file_digest(f,'sha256').hexdigest()
        print(json.dumps({'cases':len(rows),'positive':sum(r['mode']=='positive' for r in rows),'original_hook_core_exact':sum(r['mode']=='positive' and r['original_capture_row'] is not None and all(k=='classes' for k in r['original_core_differences']) for r in rows),'prior_unchanged':sum(r['mode']=='prior' and r['baseline_exact'] and r['baseline_core_exact'] for r in rows),'refusal_guards':sum(r['mode']=='refuse' for r in rows),'default_cli_replays':len(rows) if a.front else 0,'original_captures':sources,'original_test_source_sha256':hashlib.sha256(original.read_bytes()).hexdigest(),'sdk':sdk,'binary_sha256':hashes,'rows':rows},indent=2))
if __name__=='__main__':main()
