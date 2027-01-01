#!/usr/bin/env python3
"""Exact independent START/END source and JDK25 callback identity proof.
Separate pre/post recording phases, not gameplay. Actual stock proof separate.
"""
import argparse,hashlib,json,os,pathlib,subprocess,sys,zipfile
from autoport_stride_certified import PINS,ROOT,CLASS,SOURCE_PATH,MIT,archive,read_zip,sh,run,ok,replace_method
from autoport_ordered_certified import javac,verified_cp,write_sources,modern_stubs,stock as stock_build
from autoport_start_certified import EVENTS,RUNNER
from autoport_multi_certified import duplicate_indy_bootstrap,swapped_bootstrap_handle
from autoport_certified import replace_once
URL='https://modrinth.com/mod/autoport-mixed';REPO='https://github.com/example/autoport-mixed';LABEL='strict_fabric_mixed_start_end_guarded_literal_chat_v1'
CASES={
    'pre-then-post': [(True,['first early']),(False,['late one','late two'])],
    'post-then-pre': [(False,['first late']),(True,['early one','early two',''])],
    'mixed-max': [(True,[f'pre {i}' for i in range(15)]+['x'*256]),(False,[f'post {i}' for i in range(15)]+[''])],
    'mixed-duplicate': [(True,['same']),(False,['same'])]
}
def source(callbacks):
    text='''package demo;
import net.fabricmc.api.ClientModInitializer;
import net.fabricmc.fabric.api.client.event.lifecycle.v1.ClientTickEvents;
import net.minecraft.network.chat.Component;
public final class Main implements ClientModInitializer {
    @Override
    public void onInitializeClient() {
'''
    for i,(start,messages) in enumerate(callbacks):
        c=f'client{i}';event='START_CLIENT_TICK' if start else 'END_CLIENT_TICK'
        text+=f'        ClientTickEvents.{event}.register({c} -> {{\n            if ({c}.player == null) return;\n'+''.join(f'            {c}.player.sendSystemMessage(Component.literal("{m}"));\n' for m in messages)+'        });\n'
    return text+'    }\n}\n'
def fixture(a,target,case):
    callbacks=CASES[case];game=PINS[target][0];d=a.work/(case+'-'+target+'-inputs');d.mkdir();text=source(callbacks);java=a.jdk/'bin/java';files=write_sources(d,{SOURCE_PATH:text});classes=d/'official-classes';classes.mkdir();cp=verified_cp(a.api_root,game)
    warnings=javac(java,files,classes,cp);assert [p.relative_to(classes).as_posix() for p in classes.rglob('*.class')]==[CLASS];cb=(classes/CLASS).read_bytes();assert int.from_bytes(cb[6:8],'big')==69
    meta=json.dumps({'schemaVersion':1,'id':'autoport_mixed','version':'1.0.0','name':'Synthetic mixed phase fixture','description':'Authored JDK25 fixture compiled against exact official API classpath; recording runtime doubles only.','authors':['Hopper QA'],'environment':'client','license':'MIT','entrypoints':{'client':['demo.Main']},'depends':{'fabricloader':'>=0.20.1','minecraft':'>=26.3','fabric-api':'*'}},separators=(',',':')).encode();jar=d/'original.jar';src=d/'source.zip'
    archive(jar,{'fabric.mod.json':meta,'LICENSE':MIT.encode(),CLASS:cb,'META-INF/MANIFEST.MF':b'Manifest-Version: 1.0\r\n\r\n'});archive(src,{ROOT+'/LICENSE':MIT.encode(),ROOT+'/'+SOURCE_PATH:text.encode(),ROOT+'/src/main/resources/fabric.mod.json':meta})
    stub_dir=d/'recording-classes';stub_dir.mkdir();stubs=modern_stubs()|{'src/probe/Runner.java':RUNNER,'src/net/fabricmc/fabric/api/client/event/lifecycle/v1/ClientTickEvents.java':EVENTS};sw=javac(java,write_sources(d/'recording-inputs',stubs),stub_dir,[jar]);assert not (stub_dir/'demo').exists()
    trace=ok([java,'-cp',os.pathsep.join(map(str,[jar,stub_dir])),'probe.Runner']).stdout.splitlines();assert trace[0]=='registrations:1,1';assert (classes/CLASS).read_bytes()==read_zip(jar)[CLASS]==cb
    m={'target':target,'game':game,'fixture':case,'source_registration_order':['START' if start else 'END' for start,_ in callbacks],'messages':callbacks,'official_classpath':[(p.name,sh(p,256)) for p in cp],'class_sha512':hashlib.sha512(cb).hexdigest(),'source_text_sha512':hashlib.sha512(text.encode()).hexdigest(),'jar_sha512':sh(jar),'source_sha512':sh(src),'class_major':69,'java_version':subprocess.check_output([java,'-version'],stderr=subprocess.STDOUT,text=True).strip(),'javac_warnings':warnings,'stub_warnings':sw,'runtime_recording_doubles_only':True}
    return jar,src,text,trace,m
def export(a,d,target,jar,src):
    game,date,_,_=PINS[target];d.mkdir(mode=0o700)
    cap={'schema':1,'modrinth_url':URL,'project':{'id':'MixedFixture1','project_type':'mod','slug':'autoport-mixed','title':'Synthetic mixed phase fixture','license':{'id':'MIT'},'source_url':REPO,'loaders':['fabric'],'game_versions':[game]},'version':{'id':'MixedRelease1','project_id':'MixedFixture1','version_number':'1.0.0','loaders':['fabric'],'game_versions':[game],'files':[{'filename':'mixed.jar','url':'https://cdn.modrinth.com/data/MixedFixture1/mixed.jar','size':jar.stat().st_size,'hashes':{'sha512':sh(jar)},'primary':True}]},'source':{'repo':REPO,'ref':{'name':'v1.0.0','tag':True},'license':'MIT'}}
    capture=d/'capture.json';capture.write_text(json.dumps(cap,separators=(',',':')));q=ok([a.exporter,'--export-local',d,'analysis.zip',a.library,jar,sh(jar),src,sh(src),capture,sh(capture),target,date,game]);summary=json.loads(q.stdout);assert summary['basis']=='trusted_local_static_check' and not summary['remote_lookup'] and summary['source_files']==1;return d/'analysis.zip',capture
def candidate(a,target,analysis,jar,src,base,front=False,producer=None):
    exe=a.cli if front else (producer or a.generator);return run([exe,'autoport-source',target,analysis,jar,sh(jar),URL,src,sh(src),REPO,base],os.environ|{'HOPPER_BLOOD_GENERATOR_BIN':str(a.generator.resolve())})
def get_bodies(code):
    return {'client_tick_pre':code.split('ClientTickPreEvent) {\n',1)[1].split('    }\n    fn client_tick_post',1)[0], 'client_tick_post':code.split('ClientTickPostEvent) {\n',1)[1].rsplit('    }\n}\n',1)[0]}
def rust_trace(a,d,bodies):
    shim='''struct Host{present:bool} struct Text;
impl Text{fn literal(s:&'static str)->&'static str{s}}
impl Host{fn local_player(&self)->Option<()> {self.present.then_some(())} fn chat_line(&mut self,s:&str)->Result<(),()> {println!("message:{s}");Ok(())}}
fn pre(host:&mut Host){
'''+bodies['client_tick_pre']+'}\nfn post(host:&mut Host){\n'+bodies['client_tick_post']+'}\nfn main(){let mut host=Host{present:false};println!("registrations:1,1");for i in 0..8 {host.present=i%3!=0;println!("pre:{i}");pre(&mut host);println!("body:{i}");host.present=i%2==0;println!("post:{i}");post(&mut host);println!("done:{i}");}}\n'
    r=d/'trace.rs';r.write_text(shim);bin=d/'trace';ok([a.rustc,'--edition=2024',r,'-o',bin]);return ok([bin]).stdout.splitlines()
def stock_guards(a,target,d,raw):
    ext=PINS[target][3];m=read_zip(raw);c=json.loads(m['NOTICE-AUTOPORT.json']);code=m['src/lib.rs'];marker=d/'compiler-called';tool=d/('cargo-'+target+'-mod');tool.write_text('#!/usr/bin/env python3\nimport pathlib\npathlib.Path('+repr(str(marker))+').write_text("called")\nraise SystemExit(77)\n');tool.chmod(0o700)
    def changed(old,new):assert old in code;return m|{'src/lib.rs':code.replace(old,new)}
    muts=[('pre-only-label',m|{'NOTICE-AUTOPORT.json':json.dumps(c|{'certification':'strict_fabric_start_guarded_literal_chat_v1'}).encode()}),('same-post-hook',changed(b'client_tick_pre',b'client_tick_post')),('same-pre-event',changed(b'ClientTickPostEvent',b'ClientTickPreEvent')),('pre-inverted-guard',changed(b'is_none()',b'is_some()')),('missing-pre-effect',changed(b'let _ = host.chat_line(Text::literal("first early"));',b'')),('extra-post-effect',changed(b'let _ = host.chat_line(Text::literal("late one"));',b'host.local_player();')),('invalid-return',changed(b'return;',b"break 'listener0;")),('wrong-count',m|{'NOTICE-AUTOPORT.json':json.dumps(c|{'converter_statements':36,'converter_converted':36}).encode()}),('wrong-owner',m|{'NOTICE-AUTOPORT.json':json.dumps(c|{'source_class':'demo.Other'}).encode()}),('cargo-script',m|{'Cargo.toml':m['Cargo.toml'].replace(b'build = false',b'build = true')})];rows=[]
    for label,v in muts:
        bad=d/(label+ext);archive(bad,v);out=d/(label+'-result');r=run([a.cli,'autoport-build',target,bad,sh(bad,256),out,'--stock-tool',tool,sh(tool,256)]);assert r.returncode!=0 and not marker.exists() and not out.with_suffix(ext).exists(),(target,label,r.stdout,r.stderr);rows.append({'target':target,'case':label,'compiler_invoked':False,'no_output':True,'diagnostic':r.stderr.strip()})
    return rows
def proof(a):
    a.work.mkdir();report={'scope':'Authored actual JDK25 official Minecraft/Fabric classpaths. Whole source and original JVM independent pre/post registration identity; actual emitted Rust phase recording doubles, not game/publication claim. Stock fit separate.','positive':[],'negative':[],'stock_precompiler_refusals':[]}
    for target,(_,_,pin,ext) in PINS.items():
        for case,callbacks in CASES.items():
            jar,src,text,jvm,meta=fixture(a,target,case);d=a.work/(case+'-'+target);analysis,cap=export(a,d,target,jar,src);raw=d/'raw'
            if case=='mixed-duplicate':
                javap=ok([a.jdk/'bin/javap','-p','-c','-classpath',jar,'demo.Main']).stdout
                assert 'InvokeDynamic #0:onStartTick:' in javap and 'InvokeDynamic #0:onEndTick:' in javap and javap.count('private static void lambda$onInitializeClient$')==1
                r=candidate(a,target,analysis,jar,src,raw,True)
                assert r.returncode!=0 and 'Independent class inventory differs' in r.stderr and not raw.with_suffix(ext).exists(),(target,case,r.stderr)
                report['negative'].append(meta|{'case':'jdk25-cross-phase-identical-lambda-deduplication','diagnostic':r.stderr.strip(),'no_output':True,'original_jdk25_reused_bootstrap':True,'original_jdk25_executable_lambdas':1,'original_java_recording_trace':jvm})
                continue
            r=candidate(a,target,analysis,jar,src,raw);assert r.returncode==0,(target,case,r.stdout,r.stderr);front=d/'front';r=candidate(a,target,analysis,jar,src,front,True);assert r.returncode==0,(target,case,r.stdout,r.stderr);x=raw.with_suffix(ext);y=front.with_suffix(ext);assert x.read_bytes()==y.read_bytes()
            m=read_zip(x);c=json.loads(m['NOTICE-AUTOPORT.json']);code=m['src/lib.rs'].decode();count=sum(len(messages)+2 for _,messages in callbacks);assert c['certification']==LABEL and c['complete'] and c['source_bytecode_verified'] and not c['sdk_compilation_verified'] and c['sdk']==pin and c['converter_kept']==0 and not c['missing'] and c['converter_statements']==c['converter_converted']==count and c['source_files']==[SOURCE_PATH];assert c['original_jar_sha512']==sh(jar) and c['source_archive_sha512']==sh(src) and len(m)==9 and m['LICENSE']==m['NOTICE-Source-MIT.txt']==MIT.encode() and sh(cap) in m['NOTICE-Port.txt'].decode()
            ref=json.loads(subprocess.run([a.oracle],input=json.dumps([{'path':SOURCE_PATH,'text':text}]),text=True,capture_output=True,check=True).stdout);assert list(ref['hooks'])==['client_tick_post','client_tick_pre'] and ref['statements']==ref['converted']==count and ref['kept']==0
            bodies=get_bodies(code)
            for hook,body in bodies.items():assert len(ref['hooks'][hook])==1 and [z[8:] for z in body.splitlines()]==ref['hooks'][hook][0]['lines'],(target,case,hook)
            trace=rust_trace(a,d,bodies);assert trace==jvm,(target,case,trace,jvm);again=candidate(a,target,analysis,jar,src,front,True);assert again.returncode!=0 and x.read_bytes()==y.read_bytes();old=d/'old';rr=candidate(a,target,analysis,jar,src,old,producer=a.old_generator);assert rr.returncode!=0 and not old.with_suffix(ext).exists(),(case,target,rr.stdout,rr.stderr)
            with zipfile.ZipFile(analysis) as z:
                checked=json.loads(z.read('report.json'))['checked']['report'];scan=checked['scan'];mapped=scan['mapped'] if target=='horizon' else checked['sunrise']['mapped'];assert len(mapped)==8 and not any(scan[k] for k in ('unknown','unknown_mixins','bundled'))
                meta['exact_target_scan_rows']=[{'entry':m['entry'],'status':m['status']} for m in mapped];meta['static_scan_zero_unknown_or_bundled']=True
            report['positive'].append(meta|{'capture_sha512':sh(cap),'candidate_sha256':sh(x,256),'candidate_bytes':x.stat().st_size,'certificate':c['certification'],'original_rust_pre_and_post_exact':True,'native_frontend_and_generator_bytes_equal':True,'prior_producer_refused':True,'phase_trace':trace,'recording_trace_events':len(trace),'recording_double_runtime_match':True,'no_overwrite':True,'stock_verified':False})
            if case!='pre-then-post':continue
            guards=[
                ('source-phase-swapped',lambda b:b.replace(b'START_CLIENT_TICK',b'TEMP_EVENT').replace(b'END_CLIENT_TICK',b'START_CLIENT_TICK').replace(b'TEMP_EVENT',b'END_CLIENT_TICK'),None,'Unexpected JVM member owner/name/descriptor'),
                ('source-registration-order-reversed',lambda _:source(list(reversed(callbacks))).encode(),None,'Unexpected JVM member owner/name/descriptor'),
                ('source-end-only',lambda b:b.replace(b'START_CLIENT_TICK',b'END_CLIENT_TICK'),None,None),
                ('source-inverted-guard',lambda b:b.replace(b'client0.player == null',b'client0.player != null'),None,None),
                ('source-extra-effect',lambda b:b.replace(b'return;\n',b'return;\n            System.out.println("extra");\n',1),None,None),
                ('source-first-message',lambda b:b.replace(b'first early',b'wrong early'),None,'Original class message differs'),
                ('jvm-first-message',None,lambda b:replace_once(b,b'first early',b'wrong early'),'Original class message differs'),
                ('jvm-first-sam',None,lambda b:replace_once(b,b'onStartTick',b'onStarkTick'),'Unexpected multiple-END registration bootstrap order or identity'),
                ('jvm-first-guard',None,lambda b:replace_method(b,'lambda$onInitializeClient$0',b'\xc7\x00\x04\xb1',b'\xc6\x00\x04\xb1'),'Unexpected executable JVM instruction'),
                ('jvm-second-guard',None,lambda b:replace_method(b,'lambda$onInitializeClient$1',b'\xc7\x00\x04\xb1',b'\xc6\x00\x04\xb1'),'Unexpected executable JVM instruction'),
                ('jvm-duplicate-bootstrap',None,duplicate_indy_bootstrap,'Unexpected multiple-END registration bootstrap order or identity'),
                ('jvm-swapped-implementation',None,swapped_bootstrap_handle,'Unexpected JVM member owner/name/descriptor')]
            for label,smut,jmut,expect in guards:
                g=d/label;g.mkdir();j=jar;s=src
                if smut:v=read_zip(src);v[ROOT+'/'+SOURCE_PATH]=smut(v[ROOT+'/'+SOURCE_PATH]);s=g/'source.zip';archive(s,v)
                if jmut:v=read_zip(jar);v[CLASS]=jmut(v[CLASS]);j=g/'original.jar';archive(j,v)
                ex,_=export(a,g/'analysis',target,j,s);base=g/'refused';r=candidate(a,target,ex,j,s,base,True);assert r.returncode!=0 and not any(base.with_suffix(z).exists() for z in ('.hmod','.smod','.zip')),(label,target,r.stdout,r.stderr)
                if expect:assert expect in r.stderr,(label,target,r.stderr)
                report['negative'].append({'target':target,'case':label,'diagnostic':r.stderr[-600:].strip(),'no_output':True})
            g=d/'stock-guards';g.mkdir();report['stock_precompiler_refusals'].extend(stock_guards(a,target,g,x))
    report['summary']={'raw_candidates':len(report['positive']),'source_jvm_refusals':len(report['negative']),'stock_precompiler_refusals':len(report['stock_precompiler_refusals']),'prior_producer_refusals':len(report['positive']),'trace_events':sum(r['recording_trace_events'] for r in report['positive']),'stock_packages':0}
    if a.legacy_root:
        report['legacy_candidate_regression']=legacy_replay(a)
        report['summary']['legacy_candidate_exact']=len(report['legacy_candidate_regression'])
    a.report.write_text(json.dumps(report,indent=2)+'\n');print(report['summary'])
def legacy_replay(a):
    from autoport_multi_certified import legacy_replay as previous,candidate as multi_candidate
    rows=previous(a);out=a.work/'legacy-replay';root=a.legacy_root/'hopper-wave13-multi-fixtures-final'
    for case in ('multi-two','multi-three','multi-four'):
        for target,(_,_,_,ext) in PINS.items():
            d=root/(case+'-'+target);sd=root/(case+'-'+target+'-inputs');base=out/(f'13-{case}-{target}')
            r=multi_candidate(a,target,d/'analysis.zip',sd/'original.jar',sd/'source.zip',base,True);assert r.returncode==0,(case,target,r.stderr)
            current=base.with_suffix(ext);prior=d/('raw'+ext);assert current.read_bytes()==prior.read_bytes(),(case,target)
            rows.append({'fixture':case,'target':target,'prior_wave':13,'candidate_sha256':sh(current,256),'bytes':current.stat().st_size,'exact_bytes':True})
    return rows
def stock(a):
    stock_build(a)
    report=json.loads(a.report.read_text())
    for c in report['cases']:
        if c['stock_package_verified']:
            assert set(x for x in c['actual_uses_ids'] if x.startswith('hook:'))=={'hook:client_tick_pre','hook:client_tick_post'}
            c['exact_pre_and_post_only_uses_verified']=True
    a.report.write_text(json.dumps(report,indent=2)+'\n')
def main():
    p=argparse.ArgumentParser();p.add_argument('--generator',required=True,type=pathlib.Path);p.add_argument('--cli',required=True,type=pathlib.Path);p.add_argument('--library',required=True,type=pathlib.Path);p.add_argument('--work',required=True,type=pathlib.Path);p.add_argument('--report',required=True,type=pathlib.Path);p.add_argument('--exporter',type=pathlib.Path);p.add_argument('--oracle',type=pathlib.Path);p.add_argument('--old-generator',type=pathlib.Path);p.add_argument('--jdk',type=pathlib.Path);p.add_argument('--api-root',type=pathlib.Path);p.add_argument('--rustc',default='rustc');p.add_argument('--target',choices=PINS);p.add_argument('--stock-tool',type=pathlib.Path);p.add_argument('--case',action='append',choices=CASES,default=[]);p.add_argument('--legacy-root',type=pathlib.Path);a=p.parse_args()
    if a.stock_tool:stock(a)
    else:proof(a)
if __name__=='__main__':main()
