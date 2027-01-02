#!/usr/bin/env python3
"""Exact duplicate Brigadier path last-executor behavior.
Real official Brigadier JDK parser/action execution, actual emitted Rust
recording checks, original Hopper comparison (including detected first-
executor mismatch), both pinned SDK source typechecks. Unknown large raw
original capture is not made runnable.
"""
import argparse,hashlib,json,pathlib,tempfile
import command_typed_dispatch_proof as p
import command_delegation_proof as shared
ROOT=pathlib.Path(__file__).resolve().parents[2]
TESTS=(ROOT/'blood/converter/command_duplicate_paths_tests.blood').read_text()
PREFIX=TESTS.split('priv fn cdp_source(reg:str,helpers:str="")->str{\n    "')[1].split('"\n}')[0]
def raw(name):return TESTS.split(f'priv fn cdp_{name}()->str{{\n    r#"')[1].split('"#\n}')[0]
def source(reg,helpers=''):return PREFIX.replace('$reg',reg).replace('$helpers',helpers)
def repeated(n,root='again'):
    return source(''.join(f'd.register(ClientCommands.literal("{root}").then(ClientCommands.argument("n",IntegerArgumentType.integer()).executes(c->{{c.getSource().sendFeedback(Component.literal("message{i}="+IntegerArgumentType.getInteger(c,"n")));return 1;}})));' for i in range(n)))
CASES={
 'literal':(source(raw('literal')),['root','root child','root 2','root -2147483648','root 2147483647','root 2147483648','root child extra','root  2','root +1','root nope']),
 'arguments':(source(raw('arguments')),['set 1','set 5','set 9','set 01','set list','set 0','set 10','set -1','set +1','set','set  1','set 1 extra']),
 'reference':(source(raw('ref_registration'),raw('ref_helpers')),['ref 1','ref -1','ref -2147483648','ref 2147483647','ref 2147483648','ref +1','ref x','ref']),
 'repeated':(repeated(24),['again 0','again -1','again 123','again 2147483647','again -2147483648','again 2147483648','again +1','again x','again  2','again'])
}
KNOWN=raw('arguments')
GUARDS={
 'unknown_last':source(KNOWN.replace('ctx.getSource().sendFeedback(Component.literal("new="+IntegerArgumentType.getInteger(ctx,"value")));','unknown(ctx);')),
 'unknown_first':source(KNOWN.replace('ctx.getSource().sendFeedback(Component.literal("old="+IntegerArgumentType.getInteger(ctx,"value")));','unknown(ctx);')),
 'conflicting_bounds':source('d.register(ClientCommands.literal("set").then(ClientCommands.argument("value",IntegerArgumentType.integer(1,9)).executes(ctx->{return 1;})));d.register(ClientCommands.literal("set").then(ClientCommands.argument("value",IntegerArgumentType.integer(0,9)).executes(ctx->{return 1;})));'),
 'conflicting_parser':source('d.register(ClientCommands.literal("set").then(ClientCommands.argument("value",StringArgumentType.word()).executes(ctx->{return 1;})));d.register(ClientCommands.literal("set").then(ClientCommands.argument("value",IntegerArgumentType.integer()).executes(ctx->{return 1;})));'),
 'normalized_name_collision':source('d.register(ClientCommands.literal("set").then(ClientCommands.argument("camelCase",StringArgumentType.word()).executes(ctx->{return 1;})));d.register(ClientCommands.literal("set").then(ClientCommands.argument("camel_case",StringArgumentType.word()).executes(ctx->{return 1;})));'),
 'predicate':source('d.register(ClientCommands.literal("set").requires(s->s.getPlayer()!=null).executes(ctx->{return 1;}));d.register(ClientCommands.literal("set").executes(ctx->{return 1;}));'),
 'unknown_receiver':source('d.register(ClientCommands.literal("set").executes(ctx->{return 1;}));d.register(ClientCommands.literal("set").executes(other::unknown));'),
 'unknown_descendant':source('d.register(ClientCommands.literal("root").executes(c->{c.getSource().sendFeedback(Component.literal("first"));return 1;}).then(ClientCommands.literal("bad").executes(c->{unknown(c);return 1;})));d.register(ClientCommands.literal("root").executes(c->{c.getSource().sendFeedback(Component.literal("last"));return 1;}).then(ClientCommands.literal("safe").executes(c->{return 1;})));'),
 'same_builder_duplicate_executes':source('d.register(ClientCommands.literal("set").executes(ctx->{return 1;}).executes(ctx->{return 1;}));'),
}
# The original raw matcher is exercised only for valid Java source inputs;
# the deliberate detected first-vs-last mismatch is kept separate.
ORIGINAL_INPUTS={'literal':{'root','root child','root 2'},'arguments':{'set 1','set 5','set list'},'reference':{'ref 1','ref -1'},'repeated':{'again 0','again -1'}}
def old_probe(tag,r,rows):
    selected=[x for x in rows if x['input'] in ORIGINAL_INPUTS[tag]]
    hook=p.lines(r,'command')
    if not hook:return None
    checks=','.join(p.rs_string(x['input']) for x in selected)
    return f'''mod old_{tag}{{use super::*;
fn run(host:&mut Host,event:&mut Event)->Flow{{{hook}\nFlow::Continue}}
pub fn probe(){{for line in [{checks}]{{let mut h=Host{{input:None,messages:vec![],parses:std::cell::Cell::new(0)}};let result=run(&mut h,&mut Event{{command:line}});println!("OLD\\t{tag}\\t{{}}\\t{{}}\\t{{:?}}",line,result==Flow::Cancel,h.messages);}}}}}}'''
def main():
    ap=argparse.ArgumentParser(description=__doc__)
    for arg in ('blood','prior','rust-hopper','rustc','java','brigadier','cargo','sdk-horizon','sdk-sunrise'):
        ap.add_argument('--'+arg,required=True,type=pathlib.Path)
    a=ap.parse_args()
    with tempfile.TemporaryDirectory(prefix='hopper-duplicate-proof-') as td:
        d=pathlib.Path(td);results={};actual={};modules=[];calls=[];java_total=0;old_cases={}
        for tag,(src,queries) in CASES.items():
            n=p.native(a.blood,src);prev=p.native(a.prior,src);o=p.original(a.rust_hopper,src,d/f'old-{tag}')
            h=p.lines(n,'command');sun=p.lines(n,'register_client_commands','sunrise')
            assert n['converted']==n['statements']>0 and 'client_command_invocation(' in h and 'last executor wins' in h and 'overwritten' in sun and 'TODO' not in sun,(tag,n)
            assert 'last executor wins' not in p.lines(prev,'command') and 'first-root' not in h and 'old=' not in h and 'message0=' not in h,(tag,prev,n)
            rows=p.java_results(a.java,a.brigadier,d,src,queries);java_total+=len(rows);modules.append(p.fixture_module(tag,n,rows));calls.append(f'{tag}::probe();');actual[tag]=n
            old=old_probe(tag,o,rows)
            if old:modules.append(old);calls.append(f'old_{tag}::probe();');old_cases[tag]={x['input']:x for x in rows if x['input'] in ORIGINAL_INPUTS[tag]}
            results[tag]={'native':[n['converted'],n['statements']],'prior':[prev['converted'],prev['statements']],'original':[o['converted'],o['statements']],'horizon_registration':p.lines(n,'register_client_commands'),'java_queries':rows}
        assert results['repeated']['native']==[72,72]
        assert results['repeated']['horizon_registration'].count('Command::new(')==1
        assert results['repeated']['java_queries'][0]['messages']==['message23=0']
        assert results['literal']['java_queries'][0]['messages']==['last-root']
        assert results['arguments']['java_queries'][1]['messages']==['new=5']
        assert results['reference']['java_queries'][0]['messages']==['last=1']
        guards={}
        for tag,src in GUARDS.items():
            n=p.native(a.blood,src);before=p.native(a.prior,src)
            assert 'last executor wins' not in p.lines(n,'command') and 'overwritten' not in p.lines(n,'register_client_commands','sunrise'),(tag,n)
            assert n['converted']==before['converted'],(tag,n,before)
            guards[tag]={'duplicate_merge_refused':True,'legacy_converted':n['converted'],'prior_legacy_converted':before['converted'],'typed_route':False}
        upper_src=repeated(3,'Again');q=['Again 1','Again -1','again 1','Again nope']
        upper=p.native(a.blood,upper_src);u=p.lines(upper,'register_client_commands','sunrise')
        assert upper['converted']==upper['statements']==9 and 'uppercase literals' in u and 'executes_client(' not in u
        rows=p.java_results(a.java,a.brigadier,d,upper_src,q);java_total+=len(rows);modules.append(shared.special_module('upper',upper,rows,False));calls.append('upper::probe();');actual['upper']=upper
        raw_case=json.loads((ROOT/'blood/converter/command-duplicate-raw-227.json').read_text())
        rn=p.native(a.blood,raw_case['text']);rp=p.native(a.prior,raw_case['text']);ro=p.original(a.rust_hopper,raw_case['text'],d/'raw-227')
        assert rn['converted']==rp['converted']==0 and not p.lines(rn,'command')
        raw_receipt={'source_sha256':hashlib.sha256(raw_case['text'].encode()).hexdigest(),'native_converted':rn['converted'],'prior_converted':rp['converted'],'original':[ro['converted'],ro['statements']],'status':'raw missing-import/unknown-body stress fixture remains inert'}
        rs=d/'native.rs';exe=d/'native';rs.write_text(p.MOCK+'\n'+'\n'.join(modules)+'\nfn main(){'+''.join(calls)+'}')
        p.run([a.rustc,'--edition=2024','-C','overflow-checks=yes',rs,'-o',exe])
        counts=[];old_rows=[]
        for line in p.run([exe]).splitlines():
            if not line.startswith('OLD\t'):counts.append(int(line));continue
            _,tag,query,ok,feedback=line.split('\t',4);actual_feedback=json.loads(feedback);expected=old_cases[tag][query]
            old_rows.append({'fixture':tag,'query':query,'java_messages':expected['messages'],'original_messages':actual_feedback,'original_executed':ok=='true','matched':actual_feedback==expected['messages'] and (ok=='true')==expected['ok']})
        assert counts==[len(v[1])+2 for v in CASES.values()],counts
        assert any(r['fixture']=='literal' and r['query']=='root' and r['original_messages']==['first-root'] and r['java_messages']==['last-root'] and not r['matched'] for r in old_rows),old_rows
        assert any(r['fixture']=='arguments' and r['query']=='set 5' and r['original_messages']==['old=5'] and r['java_messages']==['new=5'] and not r['matched'] for r in old_rows),old_rows
        sdk={}
        for target in ('horizon','sunrise'):
            crate=d/f'sdk-{target}';(crate/'src').mkdir(parents=True);path=getattr(a,'sdk_'+target).resolve()/'crates'/f'{target}-mod-api'
            (crate/'Cargo.toml').write_text(f'[package]\nname="hopper-duplicate-path-check"\nversion="0.0.0"\nedition="2024"\n[workspace]\n[dependencies]\nmod_api={{package="{target}-mod-api",path="{path}"}}\n')
            sources=[]
            for tag,n in actual.items():
                if tag=='upper' and target=='sunrise':sources.append("mod upper {use mod_api::RegisterClientCommandsEvent; pub fn register(event:&mut RegisterClientCommandsEvent<'_>){\n"+p.lines(n,'register_client_commands','sunrise')+"\n}\n}")
                else:sources.append(p.sdk_module(tag,n,target))
            (crate/'src/lib.rs').write_text('#![allow(unused,dead_code)]\n'+'\n'.join(sources))
            p.run([a.cargo,'check','--offline','--manifest-path',crate/'Cargo.toml'],cwd=crate,timeout=450)
            sdk[target]={'source_typecheck':'passed','fixture_modules':len(actual),'pinned_commit':{'horizon':'b7fad5b4222906033b3a3621924169e9256b1eee','sunrise':'814d486a73389a36d02a4e5b1e04e43edd13a439'}[target]}
        print(json.dumps({'base':'wave15','converter_sha256':hashlib.sha256(a.blood.read_bytes()).hexdigest(),'prior_sha256':hashlib.sha256(a.prior.read_bytes()).hexdigest(),'original_sha256':hashlib.sha256(a.rust_hopper.read_bytes()).hexdigest(),'actual_brigadier_queries':java_total,'horizon_native_runtime_checks':sum(counts)+len(q),'sunrise_native_runtime_checks':sum(counts),'sunrise_uppercase_omission_checks':len(q),'original_valid_projection_results':old_rows,'original_matched':sum(r['matched'] for r in old_rows),'original_diverged':sum(not r['matched'] for r in old_rows),'fixtures':results,'uppercase':{'native':[upper['converted'],upper['statements']],'java_queries':rows,'sunrise':'whole root omitted'},'guards':guards,'raw_original_capture_227':raw_receipt,'sdk':sdk,'scope':'Real Brigadier JDK proves late exact duplicate executor overrides earlier callback; actual emitted native Rust matches recorded typed invocation. Original valid source projection is run explicitly, detected early-vs-late executor divergence is reported, not counted equivalent. SDK host tree source identity and source typechecks, not live game dispatcher or stock packaging. Actual Wave15 parser build is independent and not claimed.'},ensure_ascii=False,indent=2))
if __name__=='__main__':main()
