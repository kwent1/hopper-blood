#!/usr/bin/env python3
"""Source-proved always-true Brigadier requirements with JDK/native/SDK proof."""
import argparse,hashlib,json,pathlib,re,tempfile
import command_typed_dispatch_proof as p
import command_delegation_proof as shared
import command_success_returns_proof as prior
ROOT=pathlib.Path(__file__).resolve().parents[2]
RAW=json.loads((ROOT/'blood/converter/command-requires-raw-173-175.json').read_text())
def source(tree,helpers=''):return prior.source(tree,helpers)
def raw_fixed(i,fields):
    text=RAW[str(i)]['text'].replace('class Asks {','class Demo {').replace('literal(','ClientCommands.literal(')
    imports='import net.fabricmc.fabric.api.client.command.v2.ClientCommands; import net.fabricmc.fabric.api.client.command.v2.FabricClientCommandSource;'
    return imports+text[:text.rfind('}')]+fields+'}'
CASES={
 'raw173':(raw_fixed(173,'static final boolean allowed=true;'),['a','a extra','A','no']),
 'raw174':(raw_fixed(174,'private boolean may(FabricClientCommandSource source){return true;}'),['a','a extra','A','no']),
 'raw175':(raw_fixed(175,'static final boolean one=true;static final boolean two=true;static final boolean three=true;'),['a','a b','a c','a b extra','A b']),
 'own_field':(source('ClientCommands.literal("allow").requires(s->Demo.ALLOWED).executes(c->{c.getSource().sendFeedback(Component.literal("ok"));return 1;})','private static final boolean ALLOWED=true;'),['allow','allow extra','Allow','no']),
 'pure_expr':(source('ClientCommands.literal("check").requires((final FabricClientCommandSource s)->{return (ALLOWED && !DENIED) || false;}).executes(c->{return 1;})','static final boolean ALLOWED=true;static final boolean DENIED=false;'),['check','Check','check extra','no']),
 'static_ref':(source('ClientCommands.literal("may").requires(Demo::may).executes(c->{return 1;})','private static boolean may(FabricClientCommandSource s){return ALLOWED && !false;} static final boolean ALLOWED=true;'),['may','May','may extra','no']),
 'forward':(source('ClientCommands.literal("forward").requires(s->{return this.may(s);}).then(ClientCommands.argument("n",IntegerArgumentType.integer()).executes(c->{c.getSource().sendFeedback(Component.literal("n="+IntegerArgumentType.getInteger(c,"n")));return 1;}))','private boolean may(final FabricClientCommandSource s){return true;}'),['forward -1','forward 0','forward 2147483647','forward -2147483648','forward 2147483648','forward extra','forward','forward +1','forward  1']),
 'nested':(source('ClientCommands.literal("parent").requires(s->true).then(ClientCommands.literal("a").requires(this::may).executes(c->{return 1;})).then(ClientCommands.literal("b").executes(c->{return 1;})).requires(s->true)','private boolean may(FabricClientCommandSource s){return true;}'),['parent a','parent b','parent','parent C','parent a extra','Parent b']),
 'literal_expr':(source('ClientCommands.literal("proof").requires(s->((true)) && !false).executes(c->{return 1;})'),['proof','Proof','proof extra','no'])
}
p.ORIGINAL_VALID.update({
 'raw173':{'a'},'raw174':{'a'},'raw175':{'a b'},'own_field':{'allow'},'pure_expr':{'check'},'static_ref':{'may'},'forward':{'forward -1','forward 0','forward 2147483647','forward -2147483648'},'nested':{'parent a','parent b'},'literal_expr':{'proof'}
})
TRUEFIELD='static final boolean ALLOWED=true;'
TREE='ClientCommands.literal("a").requires(s->ALLOWED).executes(c->{return 1;})'
GUARDS={
 'false':source(TREE,'static final boolean ALLOWED=false;'),
 'mutable':source(TREE,'static boolean ALLOWED=true;'),
 'instance_constant':source(TREE,'final boolean ALLOWED=true;'),
 'boxed':source(TREE,'static final Boolean ALLOWED=true;'),
 'dynamic_init':source(TREE,'static final boolean ALLOWED=unknown();'),
 'binding_shadow':source(TREE,TRUEFIELD).replace('void init(){','void init(){boolean ALLOWED=false;'),
 'lambda_binding_shadow':source(TREE,TRUEFIELD).replace('s->ALLOWED','ALLOWED->ALLOWED'),
 'generic_shadow':source(TREE,TRUEFIELD+' void other(java.util.function.Predicate<Object> ALLOWED){}'),
 'array_shadow':source(TREE,TRUEFIELD+' void other(boolean[] ALLOWED){}'),
 'nested_owner':source(TREE,TRUEFIELD+' class Nested {boolean ALLOWED=false;}'),
 'wrong_builder':source(TREE,TRUEFIELD).replace('net.fabricmc.fabric.api.client.command.v2.ClientCommands','other.ClientCommands'),
 'wrong_pred_type':source(TREE.replace('s->ALLOWED','(OtherSource s)->ALLOWED'),TRUEFIELD),
 'virtual':source(TREE.replace('s->ALLOWED','this::may'),'boolean may(FabricClientCommandSource s){return true;}'),
 'not_true_method':source(TREE.replace('s->ALLOWED','this::may'),'private boolean may(FabricClientCommandSource s){return false;}'),
 'effect':source(TREE.replace('s->ALLOWED','this::may'),'private boolean may(FabricClientCommandSource s){s.sendFeedback(Component.literal("effect"));return true;}'),
 'wrong_type':source(TREE.replace('s->ALLOWED','this::may'),'private boolean may(Object s){return true;}'),
 'overload':source(TREE.replace('s->ALLOWED','this::may'),'private boolean may(FabricClientCommandSource s){return true;} private boolean may(Object s){return false;}'),
 'false_later':source(TREE.replace('s->ALLOWED','s->ALLOWED).requires(s->false'),TRUEFIELD),
 'unknown_earlier':source(TREE.replace('s->ALLOWED','s->unknown(s)).requires(s->ALLOWED'),TRUEFIELD),
 'unknown_operand':source(TREE.replace('s->ALLOWED','s->ALLOWED || unknown(s)'),TRUEFIELD),
 'unknown_sibling':source('ClientCommands.literal("a").requires(s->ALLOWED).then(ClientCommands.literal("ok").executes(c->{return 1;})).then(ClientCommands.literal("bad").executes(c->{unknown(c);return 1;}))',TRUEFIELD),
 'unicode':source(TREE,TRUEFIELD).replace('void init(){','void init(){boolean \\u0041LLOWED=false;'),
 'hidden_literal':source('ClientCommands.literal("mix").then(ClientCommands.literal("hidden").requires(s->DENIED).executes(c->{return 1;})).then(ClientCommands.argument("word",StringArgumentType.word()).executes(c->{return 1;}))','static final boolean DENIED=false;'),
}
UPPER=source('ClientCommands.literal("Upper").requires(s->ALLOWED).executes(c->{return 1;})',TRUEFIELD)
def cli(exe,src,folder):
    folder.mkdir();(folder/'Demo.java').write_text(src)
    return json.loads(p.run([exe,'convert-native',folder,'--json']))
def projection(report):return report['converted'],report['statements'],report['hooks']
def java_availability(java,jar,d,src,expected):
    # Real Brigadier tree nodes must all be available when the predicate is
    # removed. Completion suggestions are independently checked for the
    # root and children, not inferred from execution alone.
    code=p.JAVA.replace('for(String line:args){','''var queue=new ArrayDeque<CommandNode<FabricClientCommandSource>>();
    queue.add(dispatcher.getRoot());
    while(!queue.isEmpty()){var node=queue.remove();if(!node.canUse(source))throw new AssertionError("unavailable "+node.getName());queue.addAll(node.getChildren());}
    for(String line:args){
      var suggestion=dispatcher.getCompletionSuggestions(dispatcher.parse(line,source)).get();
      var names=new TreeSet<String>(); for(var value:suggestion.getList())names.add(value.getText());
      System.out.println(String.join(",",names));
    }
    if(true)return;
    for(String line:args){''')
    stripped=re.sub(r'\bimport\s+[\w.]+\s*;','',src)
    file=d/'Main.java';file.write_text(code[:code.index('record Component')]+code[code.index('class Main {'):]+code[code.index('record Component'):code.index('class Main {')]+stripped)
    actual=p.run([java,'-XX:-UsePerfData','--class-path',jar,file,*expected]).splitlines()
    assert actual==list(expected.values()),(actual,expected)
    return dict(zip(expected,actual))
def main():
    ap=argparse.ArgumentParser(description=__doc__)
    for arg in ('blood','prior','cli','prior-cli','rust-hopper','rustc','java','brigadier','cargo','sdk-horizon','sdk-sunrise'):ap.add_argument('--'+arg,required=True,type=pathlib.Path)
    a=ap.parse_args()
    with tempfile.TemporaryDirectory(prefix='hopper-command-constant-requires-') as td:
        d=pathlib.Path(td);results={};mods=[];calls=[];reports={};java_count=0;native_count=0;old_count=0;cli_count=0
        for tag,(src,queries) in CASES.items():
            n=p.native(a.blood,src);old=p.native(a.prior,src);o=p.original(a.rust_hopper,src,d/f'orig-{tag}')
            assert n['converted']==n['statements']>0 and old['converted']==0,(tag,n,old)
            h=p.lines(n,'command');s=p.lines(n,'register_client_commands','sunrise')
            assert 'client_command_invocation(event.command)' in h and 'executes_client(' in s and 'TODO' not in h and 'TODO' not in s,(tag,n)
            assert projection(cli(a.cli,src,d/f'cli-{tag}'))==projection(n)
            assert projection(cli(a.prior_cli,src,d/f'prior-cli-{tag}'))==projection(old)
            cli_count+=2
            rows=p.java_results(a.java,a.brigadier,d,src,queries);java_count+=len(rows)
            if any(r['args'] for r in rows):
                mods.append(p.fixture_module(tag,n,rows));native_count+=len(rows)+2
            else:
                mods.append(shared.special_module(tag,n,rows));native_count+=len(rows)
            calls.append(tag+'::probe();')
            om,count=p.old_module(tag,o,rows)
            if om:mods.append(om);calls.append(f'old_{tag}::probe();');old_count+=count
            reports[tag]=n;results[tag]={'native':[n['converted'],n['statements']],'prior':[old['converted'],old['statements']],'original':[o['converted'],o['statements']],'original_valid_runtime_checks':count,'java_queries':rows}
        assert results['forward']['java_queries'][0]['messages']==['n=-1']
        assert results['own_field']['java_queries'][0]['messages']==['ok']
        av=java_availability(a.java,a.brigadier,d,CASES['nested'][0],{'':'parent','p':'parent','parent ':'a,b','parent a':'','parent z':''})
        guards={}
        for tag,src in GUARDS.items():
            n=p.native(a.blood,src);assert n['converted']==0 and not p.lines(n,'command'),(tag,n)
            guards[tag]='complete registration inert'
        # Actual Java negative controls. In particular, a denied literal
        # reserves the literal choice and must not expose the word fallback.
        gactual={}
        for tag,queries,expected in [
            ('false',['a','A'],[False,False]),
            ('binding_shadow',['a'],[False]),
            ('not_true_method',['a'],[False]),
            ('false_later',['a'],[False]),
            ('hidden_literal',['mix hidden','mix other'],[False,True]),
        ]:
            rows=p.java_results(a.java,a.brigadier,d,GUARDS[tag],queries)
            assert [r['ok'] for r in rows]==expected,(tag,rows)
            gactual[tag]=rows
        raw={}
        for index,item in RAW.items():
            src=item['text'];n=p.native(a.blood,src);prev=p.native(a.prior,src);o=p.original(a.rust_hopper,src,d/f'raw-{index}')
            assert n==prev and n['converted']==0,(index,n,prev)
            raw[index]={'raw_report_exact':True,'native':[n['converted'],n['statements']],'original':[o['converted'],o['statements']],'source_sha256':hashlib.sha256(src.encode()).hexdigest(),'valid_source_corrected_separately':True}
        up=p.native(a.blood,UPPER);assert up['converted']==up['statements']>0 and 'uppercase literals' in p.lines(up,'register_client_commands','sunrise') and 'executes_client(' not in p.lines(up,'register_client_commands','sunrise')
        uq=p.java_results(a.java,a.brigadier,d,UPPER,['Upper','upper','Upper extra','no']);mods.append(shared.special_module('upper',up,uq,False));calls.append('upper::probe();');reports['upper']=up
        rs=d/'native.rs';exe=d/'native';rs.write_text(p.MOCK+'\n'+'\n'.join(mods)+'\nfn main(){'+''.join(calls)+'}')
        p.run([a.rustc,'--edition=2024','-C','overflow-checks=yes',rs,'-o',exe]);p.run([exe])
        sdk={}
        for target in ('horizon','sunrise'):
            crate=d/f'sdk-{target}';(crate/'src').mkdir(parents=True);path=getattr(a,'sdk_'+target).resolve()/'crates'/f'{target}-mod-api'
            (crate/'Cargo.toml').write_text(f'[package]\nname="hopper-constant-requires-check"\nversion="0.0.0"\nedition="2024"\n[workspace]\n[dependencies]\nmod_api={{package="{target}-mod-api",path="{path}"}}\n')
            modules=[p.sdk_module(tag,n,target) for tag,n in reports.items() if tag!='upper' or target=='horizon']
            if target=='sunrise':modules.append("mod upper {use mod_api::RegisterClientCommandsEvent; pub fn register(event:&mut RegisterClientCommandsEvent<'_>){\n"+p.lines(up,'register_client_commands','sunrise')+"\n}\n}")
            (crate/'src/lib.rs').write_text('#![allow(unused,dead_code)]\n'+'\n'.join(modules))
            p.run([a.cargo,'check','--offline','--manifest-path',crate/'Cargo.toml'],cwd=crate,timeout=450)
            sdk[target]={'source_typecheck':'passed','fixture_modules':len(reports)}
        print(json.dumps({'base':'wave17','converter_sha256':hashlib.sha256(a.blood.read_bytes()).hexdigest(),'cli_sha256':hashlib.sha256(a.cli.read_bytes()).hexdigest(),'prior_sha256':hashlib.sha256(a.prior.read_bytes()).hexdigest(),'prior_cli_sha256':hashlib.sha256(a.prior_cli.read_bytes()).hexdigest(),'official_brigadier_positive_fixture_queries':java_count+len(uq),'official_brigadier_negative_guard_queries':sum(len(x) for x in gactual.values()),'official_brigadier_completion_queries':av,'horizon_native_runtime_checks':native_count+len(uq),'sunrise_native_runtime_checks':native_count,'sunrise_uppercase_absence_checks':len(uq),'prior_final_cli_backend_projection_checks':cli_count,'original_valid_runtime_checks':old_count,'fixtures':results,'guards':guards,'actual_java_guard_queries':gactual,'raw_original_captures':raw,'sdk':sdk,'scope':'Actual official Brigadier JDK parse, completion and callback execution; source doubles for Fabric/Text. Generated Rust receives typed invocation and matches resolved Java availability/effects; both pinned SDKs typechecked. No actual SDK parser or game execution claim. Arbitrary unavailable or dynamic predicates remain whole-registration TODO.'},indent=2,ensure_ascii=False))
if __name__=='__main__':main()
