#!/usr/bin/env python3
"""Closed typed Brigadier command helper delegation.
Actual official JDK/Brigadier registration, parse and Java callbacks;
emitted original/native Rust on recording SDK doubles and actual pinned
SDK source checks. Raw malformed original captures remain inert.
"""
import argparse, hashlib, json, pathlib, tempfile
import command_typed_dispatch_proof as p

ROOT=pathlib.Path(__file__).resolve().parents[2]
TESTS=(ROOT/'blood/converter/command_delegation_tests.blood').read_text()
PREFIX=TESTS.split('priv fn cmd_delegate_fixture(tree:str,methods:str,prefix:str="")->str{\n    "')[1].split('"\n}')[0]
CHAIN=TESTS.split('priv fn cmd_delegate_chain()->str{\n    r#"')[1].split('"#\n}')[0]
def source(tree,helpers,prefix=''):
    return PREFIX.replace('$tree',tree).replace('$methods',helpers).replace('$prefix',prefix)
def chain(entry):
    return source('ClientCommands.literal("go").then(ClientCommands.argument("n",IntegerArgumentType.integer()).then(ClientCommands.argument("name",StringArgumentType.string()).executes('+entry+')))',CHAIN)
SIMPLE_METHODS='''private int first(CommandContext<FabricClientCommandSource> c){return second(c);}
 private int second(CommandContext<FabricClientCommandSource> c){c.getSource().sendFeedback(Component.literal("yes"));return 1;}'''
ARG_METHODS=SIMPLE_METHODS.replace('c.getSource().sendFeedback(Component.literal("yes"));','int n=IntegerArgumentType.getInteger(c,"n");c.getSource().sendFeedback(Component.literal("yes="+n));')
SIMPLE_TREE='ClientCommands.literal("simple").then(ClientCommands.argument("n",IntegerArgumentType.integer()).executes(ctx->first(ctx)))'
CONDITIONAL=r'''private int select(CommandContext<FabricClientCommandSource> c){
 int n=IntegerArgumentType.getInteger(c,"n");
 if(n>0){note(c);}else{c.getSource().sendFeedback(Component.literal("none"));}
 c.getSource().sendFeedback(Component.literal("n="+n));
 return 1;}
 private static int note(CommandContext<FabricClientCommandSource> d){
 int count=IntegerArgumentType.getInteger(d,"n");
 d.getSource().sendFeedback(Component.literal("note="+(count+1)));
 return 1;}'''
CONDITIONAL_TREE='''ClientCommands.literal("pick").then(ClientCommands.argument("n",IntegerArgumentType.integer()).executes(ctx->{int n=IntegerArgumentType.getInteger(ctx,"n");if(n>1)select(ctx);return select(ctx);}))'''
STATIC=r'''private static int first(CommandContext<FabricClientCommandSource> ctx){return Demo.last(ctx);}
 private static int last(CommandContext<FabricClientCommandSource> ctx){ctx.getSource().sendFeedback(Component.literal("ok"));return Command.SINGLE_SUCCESS;}'''
def mixed(name):
    return source(f'ClientCommands.literal("{name}").then(ClientCommands.literal("say").executes(Demo::first)).then(ClientCommands.argument("n",IntegerArgumentType.integer()).executes(ctx->Demo.first(ctx)))',STATIC).replace('import net.minecraft.network.chat.Component;','import net.minecraft.network.chat.Component; import com.mojang.brigadier.Command;')
CHAIN_INPUTS=['go 2 "hello world"','go -1 a','go 0 ""','go 2147483647 "😀x"','go -2147483648 "negative"','go 1 "a \\"quote\\""','go +1 a','go 2147483648 a','go -2147483649 a','go 1','go 1 "unterminated','go 1 a extra','go  1 a','go 1 "b" ']
SIMPLE_INPUTS=['simple 0','simple -1','simple 2147483647','simple -2147483648','simple 2147483648','simple +1','simple a','simple','simple  1','simple 1 extra']
CASES={
 'chain_expression':(chain('ctx->first(ctx)'),CHAIN_INPUTS),
 'chain_block':(chain('ctx->{return first(ctx);}'),CHAIN_INPUTS),
 'chain_alias':(chain('ctx->{final var alias=ctx;return this.first(alias);}'),CHAIN_INPUTS),
 'chain_reference':(chain('this::first'),CHAIN_INPUTS),
 'simple':(source(SIMPLE_TREE,SIMPLE_METHODS),SIMPLE_INPUTS),
 'simple_argument':(source(SIMPLE_TREE,ARG_METHODS),SIMPLE_INPUTS),
 'conditional':(source(CONDITIONAL_TREE,CONDITIONAL),['pick -3','pick 0','pick 1','pick 2','pick 2147483647','pick -2147483648','pick 2147483648','pick +1','pick  2','pick 2 extra']),
 'mixed':(mixed('mix'),['mix say','mix 1','mix -2147483648','mix 2147483647','mix','mix say extra','mix nope','mix +1','mix 2147483648'])
}
for tag in ('simple','simple_argument'):
    p.ORIGINAL_VALID[tag]={'simple 0','simple -1','simple 2147483647','simple -2147483648'}
p.ORIGINAL_VALID.update({'conditional':{'pick -3','pick 0','pick 1','pick 2','pick -2147483648'},'mixed':{'mix say','mix 1','mix -2147483648','mix 2147483647'}})
BAD_METHODS={
 'recursive':CHAIN.replace('return Demo.last(alias);','return first(alias);'),
 'mutual_recursive':CHAIN.replace('return Demo.last(alias);','return notice(alias);').replace('return 1;','return first(original);',1),
 'other_context':CHAIN.replace('return Demo.last(alias);','return Demo.last(newContext);'),
 'extra_context_argument':CHAIN.replace('return Demo.last(alias);','return Demo.last(alias,5);'),
 'non_success':CHAIN.replace('return 1;','return 0;'),
 'unknown_effect':CHAIN.replace('notice(alias);','unknown(alias);'),
 'virtual_method':CHAIN.replace('private int notice','public int notice'),
 'foreign_receiver':CHAIN.replace('notice(alias);','other.notice(alias);'),
 'rebound_context':CHAIN.replace('final var alias=ctx;','var alias=ctx;alias=other;'),
 'wrong_static_receiver':CHAIN.replace('private static int last','private int last'),
 'overload':CHAIN+' private int last(int n){return 1;}',
 'synchronized':CHAIN.replace('private static int last','private synchronized static int last'),
 'raw_context':CHAIN.replace('CommandContext<FabricClientCommandSource>','CommandContext'),
 'unknown_divisor':CHAIN.replace('int doubled=n*2;','int doubled=n/n;'),
}
GUARDS={tag:source('ClientCommands.literal("go").then(ClientCommands.argument("n",IntegerArgumentType.integer()).then(ClientCommands.argument("name",StringArgumentType.string()).executes(ctx->first(ctx))))',body) for tag,body in BAD_METHODS.items()}
GUARDS['missing_constant_import']=mixed('mix').replace('import com.mojang.brigadier.Command;','')
GUARDS['owner_shadow']=mixed('mix').replace('return Demo.last(ctx);','Demo Demo=null;return Demo.last(ctx);')
GUARDS['array_owner_shadow']=mixed('mix').replace('return Demo.last(ctx);','Object[] Demo;return Demo.last(ctx);')
GUARDS['depth']=source('ClientCommands.literal("depth").executes(ctx->step0(ctx))',' '.join(f'private static int step{i}(CommandContext<FabricClientCommandSource> ctx){{return '+('1' if i==9 else f'step{i+1}(ctx)')+';}' for i in range(10)))
GUARDS['overlapping_unknown']=source('ClientCommands.literal("go").then(ClientCommands.argument("n",IntegerArgumentType.integer()).then(ClientCommands.argument("name",StringArgumentType.string()).executes(ctx -> first(ctx))).then(ClientCommands.argument("other",StringArgumentType.word()).executes(ctx->missing(ctx))))',CHAIN)
# Exact original captured source (no reconstructed source portions).
RAW_CASES={'169': '\nimport net.fabricmc.fabric.api.client.command.v2.ClientCommandRegistrationCallback;\nclass Calls {\n    void init() {\n        ClientCommandRegistrationCallback.EVENT.register((dispatcher, access) -> {\n            dispatcher.register(ClientCommands.literal("a").executes(context -> hello(context)));\n        });\n    }\n    int hello(CommandContext context) {\n        context.getSource().sendFeedback(Text.literal("Hi"));\n        return 1;\n    }\n}', '170': '\nimport net.fabricmc.fabric.api.client.command.v2.ClientCommandRegistrationCallback;\nclass Calls {\n    void init() {\n        ClientCommandRegistrationCallback.EVENT.register((dispatcher, access) -> {\n            dispatcher.register(ClientCommands.literal("a").executes(context -> { return hello(context); }));\n        });\n    }\n    int hello(CommandContext context) {\n        context.getSource().sendFeedback(Text.literal("Hi"));\n        return 1;\n    }\n}'}
def corrected(raw):
    imports='''import net.fabricmc.fabric.api.client.command.v2.ClientCommands;
import net.fabricmc.fabric.api.client.command.v2.FabricClientCommandSource;
import com.mojang.brigadier.context.CommandContext;
import net.minecraft.network.chat.Component;
'''
    return imports+raw.replace('class Calls','class Demo').replace('int hello(CommandContext context)','private int hello(CommandContext<FabricClientCommandSource> context)').replace('Text.literal','Component.literal')
def special_module(tag,r,rows,both=True):
    h=p.lines(r,'command');reg=p.lines(r,'register_client_commands');s=p.lines(r,'register_client_commands','sunrise')
    checks=','.join(f'({p.rs_string(row["input"])},{p.rs_invocation(row)},{str(row["ok"]).lower()},{p.rs_vec(row["messages"])})' for row in rows)
    sunchecks='''host.messages.clear();let mut n=0;if let Some(inv)=input.as_ref(){for cmd in &sr.commands{if (cmd.exec.as_ref().unwrap())(&mut host,inv)==Some(1){n+=1}}}assert_eq!(n,usize::from(ok));assert_eq!(host.messages,messages);''' if both else 'assert!(sr.commands.is_empty());'
    return f'''mod {tag}{{use super::*;
fn horizon(host:&mut Host,event:&mut Event)->Flow{{{h}\nFlow::Continue}}
fn reg(event:&mut Registration){{
{reg}
}}
fn sunrise(event:&mut Registration){{
{s}
}}
pub fn probe(){{let mut hr=Registration{{commands:vec![]}};let mut sr=Registration{{commands:vec![]}};reg(&mut hr);sunrise(&mut sr);
for (line,input,ok,messages) in [{checks}]{{let mut host=Host{{input:input.clone(),messages:vec![],parses:std::cell::Cell::new(0)}};assert_eq!(horizon(&mut host,&mut Event{{command:line}}),if ok{{Flow::Cancel}}else{{Flow::Continue}});assert_eq!(host.messages,messages);{sunchecks}}}}}}}'''
def main():
    pa=argparse.ArgumentParser(description=__doc__)
    for arg in ('blood','prior','rust-hopper','rustc','java','brigadier','cargo','sdk-horizon','sdk-sunrise'):
        pa.add_argument('--'+arg,required=True,type=pathlib.Path)
    a=pa.parse_args()
    with tempfile.TemporaryDirectory(prefix='hopper-command-delegation-') as td:
        d=pathlib.Path(td);results={};guards={};modules=[];calls=[];sdk_reports={};old_count=0;java_count=0
        for tag,(src,queries) in CASES.items():
            r=p.native(a.blood,src);prev=p.native(a.prior,src);old=p.original(a.rust_hopper,src,d/f'old-{tag}')
            assert r['converted']==r['statements']>0 and 'TODO' not in p.lines(r,'register_client_commands') and 'TODO' not in p.lines(r,'register_client_commands','sunrise'),(tag,r)
            assert prev['converted']==0,(tag,prev)
            rows=p.java_results(a.java,a.brigadier,d,src,queries);java_count+=len(rows)
            modules.append(p.fixture_module(tag,r,rows));calls.append(tag+'::probe();');sdk_reports[tag]=r
            om,count=p.old_module(tag,old,rows)
            if om:modules.append(om);calls.append(f'old_{tag}::probe();');old_count+=count
            results[tag]={'native':[r['converted'],r['statements']],'prior':[prev['converted'],prev['statements']],'original':[old['converted'],old['statements']],'original_valid_runtime_checks':count,'java_queries':rows}
        for tag in ('chain_expression','chain_block','chain_alias','chain_reference'):
            rows={q['input']:q for q in results[tag]['java_queries']}
            assert rows['go 2147483647 "😀x"']['messages']==['start','name=😀x','double=-2']
            assert rows['go -2147483648 "negative"']['messages']==['start','name=negative','double=0']
        cond={q['input']:q for q in results['conditional']['java_queries']}
        assert cond['pick 2']['messages']==['note=3','n=2','note=3','n=2']
        assert cond['pick 2147483647']['messages']==['note=-2147483648','n=2147483647','note=-2147483648','n=2147483647']
        assert cond['pick -3']['messages']==['none','n=-3']
        for tag,src in GUARDS.items():
            r=p.native(a.blood,src);assert r['converted']==0 and not p.lines(r,'command'),(tag,r)
            guards[tag]='no active command registration'
        # A distinct known legacy literal may survive an unknown sibling,
        # but the new delegated arm cannot downgrade to raw parsing.
        separate=source('ClientCommands.literal("go").then(ClientCommands.literal("known").executes(ctx->first(ctx))).then(ClientCommands.literal("safe").executes(ctx->{return 1;})).then(ClientCommands.literal("missing").executes(ctx->unknown(ctx)))',SIMPLE_METHODS)
        r=p.native(a.blood,separate);h=p.lines(r,'command');assert r['converted']==2 and '/go safe' in h and '/go known' not in h and '/go missing' not in h
        guards['disjoint_unknown']='only separately proved legacy safe literal emitted'
        upper=mixed('Go');uq=['Go say','Go 1','go say','Go','Go nope','Go +1']
        up=p.native(a.blood,upper);us=p.lines(up,'register_client_commands','sunrise')
        assert up['converted']==up['statements']>0 and 'uppercase literals' in us and 'executes_client(' not in us
        rows=p.java_results(a.java,a.brigadier,d,upper,uq);java_count+=len(rows)
        modules.append(special_module('upper',up,rows,False));calls.append('upper::probe();');sdk_reports['upper']=up
        results['upper']={'native':[up['converted'],up['statements']],'java_queries':rows,'sunrise':'entire affected root inert; lowercase-only SDK'}
        raw={}
        for idx,src in RAW_CASES.items():
            a_raw=p.native(a.blood,src);old_raw=p.original(a.rust_hopper,src,d/f'raw-{idx}')
            assert a_raw['converted']==0 and not p.lines(a_raw,'command')
            src2=corrected(src);r=p.native(a.blood,src2);prev=p.native(a.prior,src2);old=p.original(a.rust_hopper,src2,d/f'corrected-{idx}')
            assert r==prev and r['converted']==r['statements']==old['converted']==old['statements']==4
            assert p.lines(r,'command')==p.lines(old,'command')
            rows=p.java_results(a.java,a.brigadier,d,src2,['a','a extra','A','no']);java_count+=len(rows)
            tag='raw_corrected_'+idx;modules.append(special_module(tag,r,rows));calls.append(tag+'::probe();');sdk_reports[tag]=r
            p.ORIGINAL_VALID[tag]={'a'}
            om,count=p.old_module(tag,old,rows);modules.append(om);calls.append(f'old_{tag}::probe();');old_count+=count
            raw[idx]={'source_sha256':hashlib.sha256(src.encode()).hexdigest(),'raw_native':a_raw['converted'],'raw_original':old_raw['converted'],'corrected_exact_prior_and_original_projection':True,'corrected_java_queries':rows}
        rs=d/'proof.rs';exe=d/'proof';rs.write_text(p.MOCK+'\n'+'\n'.join(modules)+'\nfn main(){'+''.join(calls)+'}')
        p.run([a.rustc,'--edition=2024','-C','overflow-checks=yes',rs,'-o',exe])
        counts=[int(x) for x in p.run([exe]).splitlines()];assert counts==[len(v[1])+2 for v in CASES.values()],counts
        sdk={}
        for target in ('horizon','sunrise'):
            crate=d/f'sdk-{target}';(crate/'src').mkdir(parents=True);api=getattr(a,'sdk_'+target).resolve()/'crates'/f'{target}-mod-api'
            (crate/'Cargo.toml').write_text(f'[package]\nname="hopper-command-delegation-check"\nversion="0.0.0"\nedition="2024"\n[workspace]\n[dependencies]\nmod_api={{package="{target}-mod-api",path="{api}"}}\n')
            (crate/'src/lib.rs').write_text('#![allow(unused,dead_code)]\n'+'\n'.join((p.sdk_module(tag,r,target) if tag!='upper' or target!='sunrise' else 'mod upper { use mod_api::{RegisterClientCommandsEvent}; pub fn register(event:&mut RegisterClientCommandsEvent<\'_>){\n'+p.lines(r,'register_client_commands','sunrise')+'\n}\n}') for tag,r in sdk_reports.items()))
            p.run([a.cargo,'check','--offline','--manifest-path',crate/'Cargo.toml'],cwd=crate,timeout=450)
            sdk[target]={'pinned_source_typecheck':'passed','fixture_modules':len(sdk_reports),'pinned_commit':{'horizon':'b7fad5b4222906033b3a3621924169e9256b1eee','sunrise':'814d486a73389a36d02a4e5b1e04e43edd13a439'}[target],'api_manifest_sha256':hashlib.sha256((api/'Cargo.toml').read_bytes()).hexdigest()}
        print(json.dumps({'base':'wave13','brigadier_sha256':hashlib.sha256(a.brigadier.read_bytes()).hexdigest(),'real_brigadier_queries':java_count,'horizon_native_runtime_checks':sum(counts)+6+8,'sunrise_native_runtime_checks':sum(counts)+8,'sunrise_uppercase_negative_checks':6,'original_valid_runtime_checks':old_count,'fixtures':results,'raw_original_captures':raw,'guards':guards,'sdk':sdk,'scope':'Actual official Brigadier JVM registers/parses and executes Java callbacks, with Fabric feedback and Text recording doubles. Emitted native Rust receives actual recorded typed invocation (not live target dispatcher) and compares selected handler, feedback and SINGLE_SUCCESS; direct corrected legacy wrappers use original matching. Original executed on valid source-supported inputs only. SDK typechecks both pinned APIs, not gameplay/package admission. Uppercase Sunrise whole-root omission remains explicit.'},ensure_ascii=False,indent=2))
if __name__=='__main__':main()
