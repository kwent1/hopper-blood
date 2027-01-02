#!/usr/bin/env python3
"""Actual official Java initializer-assigned key, original Rust oracle and
emitted Rust queue traces; authentic stock source-package proof is separate."""
import argparse,hashlib,json,os,pathlib,subprocess,zipfile
from autoport_stride_certified import PINS,ROOT,CLASS,SOURCE_PATH,MIT,archive,read_zip,sh,run,ok,replace_method
from autoport_ordered_certified import javac,verified_cp,write_sources,modern_stubs,stock as build_stock
from autoport_certified import replace_once
from autoport_key_certified import stackmap_mutated
from autoport_multi_certified import class_pool
URL='https://modrinth.com/mod/autoport-assigned-key';REPO='https://github.com/example/autoport-assigned-key';LABEL='strict_fabric_initializer_assigned_key_single_click_literal_chat_v1';DRAIN='strict_fabric_initializer_assigned_key_drain_literal_chat_v1';OLD='strict_fabric_guarded_key_literal_chat_v1';OLD_ONCE='strict_fabric_guarded_key_single_click_literal_chat_v1'
CASES={'assigned-a-drain':('A',['assigned drain'],False),'assigned-o-once':('O',['assigned first','assigned second',''],True),'assigned-z-drain-max':('Z',[f'assigned drain {i}' for i in range(15)]+['x'*256],False),'assigned-z-once-max':('Z',[f'assigned once {i}' for i in range(15)]+[''],True)}
RUNNER='''package probe;
import demo.Main;
import net.minecraft.client.Minecraft;
import net.minecraft.client.KeyMapping;
import net.minecraft.client.player.LocalPlayer;
import net.fabricmc.fabric.api.client.event.lifecycle.v1.ClientTickEvents;
import net.fabricmc.fabric.api.client.keymapping.v1.KeyMappingHelper;
public final class Runner {
    public static void main(String[] args) {
        new Main().onInitializeClient();
        System.out.println("registrations:"+ClientTickEvents.count());
        System.out.println("keys:"+KeyMappingHelper.REGISTERED.size());
        KeyMapping key=KeyMappingHelper.REGISTERED.getFirst();
        System.out.println("key:"+key.name+":"+key.key);
        Minecraft c=new Minecraft();
        int[] arrivals={3,0,0,0,0,2,0,1};boolean[] present={false,true,true,true,true,false,true,true};
        for(int i=0;i<arrivals.length;i++){
            c.player=present[i]?new LocalPlayer():null;key.queue(arrivals[i]);
            System.out.println("tick:"+i+":"+present[i]+":"+key.queued());
            ClientTickEvents.fire(c);
            System.out.println("queued:"+key.queued());
        }
    }
}'''
def source(letter,messages,once):
    flow='if' if once else 'while'
    return '''package demo;
import net.fabricmc.api.ClientModInitializer;
import net.fabricmc.fabric.api.client.event.lifecycle.v1.ClientTickEvents;
import net.fabricmc.fabric.api.client.keymapping.v1.KeyMappingHelper;
import net.minecraft.client.KeyMapping;
import com.mojang.blaze3d.platform.InputConstants;
import net.minecraft.network.chat.Component;
public final class Main implements ClientModInitializer {
    private static KeyMapping OPEN;
    @Override public void onInitializeClient() {
        OPEN = KeyMappingHelper.registerKeyMapping(new KeyMapping("key.autoport_assigned_key.open", InputConstants.Type.KEYBOARD, InputConstants.KEY_'''+letter+''', KeyMapping.Category.MISC));
        ClientTickEvents.END_CLIENT_TICK.register(client -> {
            if (client.player == null) return;
            '''+flow+''' (OPEN.consumeClick()) {
'''+''.join(f'                client.player.sendSystemMessage(Component.literal("{m}"));\n' for m in messages)+'''            }
        });
    }
}
'''
def fixture(a,target,case):
    letter,messages,once=CASES[case];game=PINS[target][0];d=a.work/(case+'-'+target+'-inputs');text=source(letter,messages,once);java=a.jdk/'bin/java'
    d.mkdir();files=write_sources(d,{SOURCE_PATH:text});classes=d/'official-classes';classes.mkdir();cp=verified_cp(a.api_root,game);warnings=javac(java,files,classes,cp);assert [p.relative_to(classes).as_posix() for p in classes.rglob('*.class')]==[CLASS];cb=(classes/CLASS).read_bytes();assert int.from_bytes(cb[6:8],'big')==69
    meta=json.dumps({'schemaVersion':1,'id':'autoport_assigned_key','version':'1.0.0','name':'Synthetic initializer-assigned key fixture','description':'Authored JDK25 fixture compiled against exact official API classpath; recording runtime doubles only.','authors':['Hopper QA'],'environment':'client','license':'MIT','entrypoints':{'client':['demo.Main']},'depends':{'fabricloader':'>=0.20.1','minecraft':'>=26.3','fabric-api':'*'}},separators=(',',':')).encode();jar=d/'original.jar';src=d/'source.zip'
    archive(jar,{'fabric.mod.json':meta,'LICENSE':MIT.encode(),CLASS:cb,'META-INF/MANIFEST.MF':b'Manifest-Version: 1.0\r\n\r\n'});archive(src,{ROOT+'/LICENSE':MIT.encode(),ROOT+'/'+SOURCE_PATH:text.encode(),ROOT+'/src/main/resources/fabric.mod.json':meta})
    stub_dir=d/'recording-classes';stub_dir.mkdir();sw=javac(java,write_sources(d/'recording-inputs',modern_stubs()|{'src/probe/Runner.java':RUNNER}),stub_dir,[jar]);assert not (stub_dir/'demo').exists()
    trace=ok([java,'-cp',os.pathsep.join(map(str,[jar,stub_dir])),'probe.Runner']).stdout.splitlines();assert trace[:3]==['registrations:1','keys:1',f'key:key.autoport_assigned_key.open:{ord(letter)-65+4}'];assert (classes/CLASS).read_bytes()==read_zip(jar)[CLASS]==cb
    m={'target':target,'game':game,'fixture':case,'single_click':once,'initializer_assigned_key':True,'letter':letter,'sdl_scancode':ord(letter)-65+4,'messages':messages,'official_classpath':[(p.name,sh(p,256)) for p in cp],'class_sha512':hashlib.sha512(cb).hexdigest(),'source_text_sha512':hashlib.sha512(text.encode()).hexdigest(),'jar_sha512':sh(jar),'source_sha512':sh(src),'class_major':69,'java_version':subprocess.check_output([java,'-version'],stderr=subprocess.STDOUT,text=True).strip(),'javac_warnings':warnings,'stub_warnings':sw,'runtime_recording_doubles_only':True}
    (d/'compile-receipt.json').write_text(json.dumps(m,indent=2)+'\n');(d/'recording-trace.json').write_text(json.dumps(trace,indent=2)+'\n')
    return jar,src,text,trace,m
def export(a,d,target,jar,src):
    game,date,_,_=PINS[target];d.mkdir(mode=0o700)
    cap={'schema':1,'modrinth_url':URL,'project':{'id':'AssignedKeyFixture1','project_type':'mod','slug':'autoport-assigned-key','title':'Synthetic initializer-assigned key fixture','license':{'id':'MIT'},'source_url':REPO,'loaders':['fabric'],'game_versions':[game]},'version':{'id':'AssignedKeyRelease1','project_id':'AssignedKeyFixture1','version_number':'1.0.0','loaders':['fabric'],'game_versions':[game],'files':[{'filename':'key.jar','url':'https://cdn.modrinth.com/data/AssignedKeyFixture1/key.jar','size':jar.stat().st_size,'hashes':{'sha512':sh(jar)},'primary':True}]},'source':{'repo':REPO,'ref':{'name':'v1.0.0','tag':True},'license':'MIT'}}
    capture=d/'capture.json';capture.write_text(json.dumps(cap,separators=(',',':')));q=ok([a.exporter,'--export-local',d,'analysis.zip',a.library,jar,sh(jar),src,sh(src),capture,sh(capture),target,date,game]);summary=json.loads(q.stdout);assert summary['basis']=='trusted_local_static_check' and not summary['remote_lookup'] and summary['source_files']==1;return d/'analysis.zip',capture
def candidate(a,target,analysis,jar,src,base,front=False,producer=None):
    exe=a.cli if front else (producer or a.generator);return run([exe,'autoport-source',target,analysis,jar,sh(jar),URL,src,sh(src),REPO,base],os.environ|{'HOPPER_BLOOD_GENERATOR_BIN':str(a.generator.resolve())})
def rust_trace(a,d,code):
    body=code.split('ClientTickPostEvent) {\n',1)[1].rsplit('    }\n}\n',1)[0]
    register=code.split('RegistrationContext) {\n',1)[1].split('    }\n',1)[0];idline=next(x for x in code.splitlines() if x.startswith('pub const ID:'))
    shim=idline+'''
struct Text; impl Text{fn literal(s:&'static str)->&'static str{s}}
#[derive(Debug)] struct KeyRegistration{id:&'static str,default:&'static str,label:&'static str,category:&'static str}
impl KeyRegistration{fn new(id:&'static str,default:&'static str)->Self{Self{id,default,label:"",category:""}} fn label(mut self,s:&'static str)->Self{self.label=s;self} fn category(mut self,s:&'static str)->Self{self.category=s;self}}
struct Registrar{keys:Vec<KeyRegistration>}
impl Registrar{fn register_key_mapping(&mut self,k:KeyRegistration){self.keys.push(k);}}
struct Host{present:bool,pending:usize,id:&'static str,owner:&'static str}
struct MappingRef;
impl MappingRef{fn consume_click(&self,h:&mut Host)->Option<bool>{Some(h.consume())}}
#[allow(dead_code)] impl Host{
  fn local_player(&self)->Option<()>{self.present.then_some(())}
  fn consume(&mut self)->bool {if self.pending==0{false}else{self.pending-=1;true}}
  fn consume_click(&mut self,owner:&str,id:&str)->bool{assert_eq!((owner,id),(self.owner,self.id));self.consume()}
  fn mod_key_mapping(&self,owner:&str,id:&str)->Option<MappingRef>{assert_eq!((owner,id),(self.owner,self.id));Some(MappingRef)}
  fn chat_line(&mut self,s:&str)->Result<(),()>{println!("message:{s}");Ok(())}
}
fn register(r:&mut Registrar){
'''+register+'}\nfn tick(host:&mut Host){\n'+body+'}\nfn main(){let mut r=Registrar{keys:Vec::new()};register(&mut r);println!("registrations:1");println!("keys:{}",r.keys.len());let key=&r.keys[0];assert_eq!(key.category,"key.category.minecraft.misc");let scancode=key.default.as_bytes().last().unwrap()-b\'a\'+4;println!("key:{}:{scancode}",key.label);let mut host=Host{present:false,pending:0,id:key.id,owner:ID};let arrivals=[3,0,0,0,0,2,0,1];let present=[false,true,true,true,true,false,true,true];for t in 0..8{host.present=present[t];host.pending+=arrivals[t];println!("tick:{t}:{}:{}",host.present,host.pending);tick(&mut host);println!("queued:{}",host.pending);}}\n'
    p=d/'trace.rs';p.write_text(shim);bin=d/'trace';ok([a.rustc,'--edition=2024',p,'-o',bin]);return body,ok([bin]).stdout.splitlines()
def stock_guards(a,target,d,raw):
    ext=PINS[target][3];m=read_zip(raw);c=json.loads(m['NOTICE-AUTOPORT.json']);code=m['src/lib.rs'];marker=d/'compiler-called';tool=d/('cargo-'+target+'-mod');tool.write_text('#!/usr/bin/env python3\nimport pathlib\npathlib.Path('+repr(str(marker))+').write_text("called")\nraise SystemExit(77)\n');tool.chmod(0o700)
    def changed(old,new):assert old in code;return m|{'src/lib.rs':code.replace(old,new)}
    muts=[('old-static-key-label',m|{'NOTICE-AUTOPORT.json':json.dumps(c|{'certification':OLD_ONCE}).encode()}),('assigned-drain-label',m|{'NOTICE-AUTOPORT.json':json.dumps(c|{'certification':DRAIN}).encode()}),('old-static-source-header',changed(b'Java initializer-assigned key source',b'Java client-tick source')),('draining-while',changed(b'if host.consume_click' if target=='horizon' else b'if host.mod_key_mapping',b'while host.consume_click' if target=='horizon' else b'while host.mod_key_mapping')),('wrong-key-id',changed(b'ID, "open"',b'ID, "other"')),('wrong-owner',changed(b'key.autoport_assigned_key.open',b'key.other.open')),('unknown-key-default',changed(b'key.keyboard.o',b'key.keyboard.1')),('wrong-category',changed(b'key.category.minecraft.misc',b'key.category.minecraft.movement')),('wrong-count',m|{'NOTICE-AUTOPORT.json':json.dumps(c|{'converter_statements':19,'converter_converted':19}).encode()}),('wrong-source-owner',m|{'NOTICE-AUTOPORT.json':json.dumps(c|{'source_class':'demo.Other'}).encode()})];rows=[]
    for label,v in muts:
        bad=d/(label+ext);archive(bad,v);out=d/(label+'-result');r=run([a.cli,'autoport-build',target,bad,sh(bad,256),out,'--stock-tool',tool,sh(tool,256)]);assert r.returncode!=0 and not marker.exists() and not out.with_suffix(ext).exists(),(target,label,r.stdout,r.stderr);rows.append({'target':target,'case':label,'compiler_invoked':False,'no_output':True,'diagnostic':r.stderr.strip()})
    return rows
def finalize_field_flag(data):
    at,_,_=class_pool(data);at+=6
    n=int.from_bytes(data[at:at+2],'big');at+=2+2*n
    assert data[at:at+2]==b'\x00\x01';at+=2
    assert data[at:at+2]==b'\x00\x0a'
    return data[:at]+b'\x00\x1a'+data[at+2:]
def proof(a):
    a.work.mkdir();report={'scope':'Official JDK25 source/JVM initializer-assigned key registration return and if versus while queue recording traces, exact original Rust hook body and actual emitted native Rust. Recording doubles only, stock fit separately.','positive':[],'negative':[],'stock_precompiler_refusals':[]}
    for target,(_,_,pin,ext) in PINS.items():
        for case,(letter,messages,once) in CASES.items():
            jar,src,text,jvm,meta=fixture(a,target,case);d=a.work/(case+'-'+target);analysis,cap=export(a,d,target,jar,src);raw=d/'raw';r=candidate(a,target,analysis,jar,src,raw);assert r.returncode==0,(target,case,r.stdout,r.stderr);front=d/'front';r=candidate(a,target,analysis,jar,src,front,True);assert r.returncode==0,(target,case,r.stdout,r.stderr);x=raw.with_suffix(ext);y=front.with_suffix(ext);assert x.read_bytes()==y.read_bytes()
            m=read_zip(x);c=json.loads(m['NOTICE-AUTOPORT.json']);code=m['src/lib.rs'].decode();count=len(messages)+3;assert c['certification']==(LABEL if once else DRAIN) and c['complete'] and c['source_bytecode_verified'] and not c['sdk_compilation_verified'] and c['sdk']==pin and c['converter_kept']==0 and not c['missing'] and c['converter_statements']==c['converter_converted']==count and c['source_files']==[SOURCE_PATH];assert c['original_jar_sha512']==sh(jar) and c['source_archive_sha512']==sh(src) and len(m)==9 and m['LICENSE']==m['NOTICE-Source-MIT.txt']==MIT.encode() and sh(cap) in m['NOTICE-Port.txt'].decode()
            ref=json.loads(subprocess.run([a.oracle],input=json.dumps([{'path':SOURCE_PATH,'text':text}]),text=True,capture_output=True,check=True).stdout);assert ref['converted']==ref['statements']==count and ref['kept']==0 and ref['key_defaults']=={'key.autoport_assigned_key.open':'key.keyboard.'+letter.lower()}
            body,trace=rust_trace(a,d,code);expected=ref['hooks']['client_tick_post'][0]['lines']
            if target=='sunrise':expected=[line.replace('host.consume_click(ID, "open")','host.mod_key_mapping(ID, "open").and_then(|k| k.consume_click(host)).unwrap_or(false)') for line in expected]
            assert [line[8:] for line in body.splitlines()]==expected and trace==jvm,(target,case,trace,jvm,expected)
            queued=[int(i.split(':')[1]) for i in trace if i.startswith('queued:')];assert queued==([3,2,1,0,0,2,1,1] if once else [3,0,0,0,0,2,0,0])
            again=candidate(a,target,analysis,jar,src,front,True);assert again.returncode!=0 and x.read_bytes()==y.read_bytes()
            old=d/'old';rr=candidate(a,target,analysis,jar,src,old,producer=a.old_generator)
            assert rr.returncode!=0 and not old.with_suffix(ext).exists(),(case,target,rr.stdout,rr.stderr)
            with zipfile.ZipFile(analysis) as z:
                checked=json.loads(z.read('report.json'))['checked']['report'];scan=checked['scan'];mapped=scan['mapped'] if target=='horizon' else checked['sunrise']['mapped'];assert len(mapped)==12 and not any(scan[k] for k in ('unknown','unknown_mixins','bundled'));meta['exact_target_scan_rows']=[{'entry':m['entry'],'status':m['status']} for m in mapped]
            report['positive'].append(meta|{'capture_sha512':sh(cap),'candidate_sha256':sh(x,256),'candidate_bytes':x.stat().st_size,'certificate':c['certification'],'original_rust_target_adapted_exact':True,'native_frontend_and_generator_bytes_equal':True,'prior_producer_refused':True,'trace':trace,'queue_after_each_tick':queued,'recording_trace_events':len(trace),'no_overwrite':True,'stock_verified':False})
            if case!='assigned-o-once':continue
            guards=[
                ('source-drain-loop',lambda b:b.replace(b'if (OPEN.consumeClick())',b'while (OPEN.consumeClick())'),None,None),
                ('source-other-default',lambda b:b.replace(b'KEY_O',b'KEY_P'),None,'Original JVM key default differs'),
                ('source-public-field',lambda b:b.replace(b'private static KeyMapping OPEN;',b'public static KeyMapping OPEN;'),None,None),
                ('source-extra-field-write',lambda b:b.replace(b'ClientTickEvents.END_CLIENT_TICK.register',b'OPEN = null; ClientTickEvents.END_CLIENT_TICK.register'),None,None),
                ('source-ignored-registration-result',lambda b:b.replace(b'OPEN = KeyMappingHelper.registerKeyMapping',b'KeyMappingHelper.registerKeyMapping'),None,None),
                ('source-wrong-field',lambda b:b.replace(b'OPEN = KeyMappingHelper',b'OTHER = KeyMappingHelper'),None,None),
                ('source-inverted-guard',lambda b:b.replace(b'== null',b'!= null'),None,None),
                ('source-extra-effect',lambda b:b.replace(b'if (OPEN.consumeClick()) {',b'if (OPEN.consumeClick()) { System.out.println("extra");'),None,None),
                ('jvm-first-message',None,lambda b:replace_once(b,b'assigned first',b'changed    one'),'Original class message differs'),
                ('jvm-key-default',None,lambda b:replace_once(b,b'\x10\x12',b'\x10\x13'),'Original JVM key default differs'),
                ('jvm-field-flags',None,finalize_field_flag,'Unexpected key field count'),
                ('jvm-store-replaced',None,lambda b:replace_method(b,'onInitializeClient',b'\xb3',b'\xb2'),'Unexpected executable JVM instruction'),
                ('jvm-guard',None,lambda b:replace_method(b,'lambda$onInitializeClient$0',b'\xc7\x00\x04\xb1',b'\xc6\x00\x04\xb1'),'Unexpected executable JVM instruction'),
                ('jvm-stack-frame',None,stackmap_mutated,'Unexpected verifier stack map')]
            for label,smut,jmut,expect in guards:
                g=d/label;g.mkdir();j=jar;s=src
                if smut:v=read_zip(src);v[ROOT+'/'+SOURCE_PATH]=smut(v[ROOT+'/'+SOURCE_PATH]);s=g/'source.zip';archive(s,v)
                if jmut:v=read_zip(jar);v[CLASS]=jmut(v[CLASS]);j=g/'original.jar';archive(j,v)
                ex,_=export(a,g/'analysis',target,j,s);base=g/'refused';r=candidate(a,target,ex,j,s,base,True);assert r.returncode!=0 and not base.with_suffix(ext).exists(),(label,target,r.stdout,r.stderr)
                if expect:assert expect in r.stderr,(label,target,r.stderr)
                report['negative'].append({'target':target,'case':label,'diagnostic':r.stderr[-600:].strip(),'no_output':True})
            g=d/'stock-guards';g.mkdir();report['stock_precompiler_refusals'].extend(stock_guards(a,target,g,x))
    report['summary']={'raw_candidates':len(report['positive']),'assigned_single_click':sum(r['single_click'] for r in report['positive']),'assigned_drain':sum(not r['single_click'] for r in report['positive']),'prior_producer_refusals':len(report['positive']),'source_jvm_refusals':len(report['negative']),'stock_precompiler_refusals':len(report['stock_precompiler_refusals']),'trace_events':sum(r['recording_trace_events'] for r in report['positive']),'stock_packages':0}
    if a.legacy_root:
        report['legacy_candidate_regression']=legacy_replay(a)
        report['summary']['legacy_candidate_exact']=len(report['legacy_candidate_regression'])
    a.report.write_text(json.dumps(report,indent=2)+'\n');print(report['summary'])
def legacy_replay(a):
    from autoport_mixed_certified import legacy_replay as previous,candidate as mixed_candidate
    from autoport_key_once_certified import candidate as key_candidate,CASES as KEY_CASES
    rows=previous(a);root=a.legacy_root;out=a.work/'legacy-replay'
    for wave,folder,cases,fn in [(14,'hopper-wave14-mixed-fixtures',('pre-then-post','post-then-pre','mixed-max'),mixed_candidate),(15,'hopper-wave15-key-fixtures',KEY_CASES,key_candidate)]:
        w=root/folder
        for case in cases:
            for target,(_,_,_,ext) in PINS.items():
                d=w/(case+'-'+target);sd=w/(case+'-'+target+'-inputs');base=out/(f'{wave}-{case}-{target}')
                r=fn(a,target,d/'analysis.zip',sd/'original.jar',sd/'source.zip',base,True);assert r.returncode==0,(wave,case,target,r.stderr)
                current=base.with_suffix(ext);prior=d/('raw'+ext);assert current.read_bytes()==prior.read_bytes(),(wave,case,target)
                rows.append({'fixture':case,'target':target,'prior_wave':wave,'candidate_sha256':sh(current,256),'bytes':current.stat().st_size,'exact_bytes':True})
    return rows
def stock(a):
    build_stock(a);report=json.loads(a.report.read_text())
    for c in report['cases']:
        if c['stock_package_verified']:
            assert [i for i in c['actual_uses_ids'] if i.startswith('hook:')]==['hook:client_tick_post']
            assert 'method:KeyMappingsRegistrar::register_key_mapping' in c['actual_uses_ids']
            c['exact_key_and_post_only_uses_verified']=True
    a.report.write_text(json.dumps(report,indent=2)+'\n')
def main():
    p=argparse.ArgumentParser();p.add_argument('--generator',required=True,type=pathlib.Path);p.add_argument('--cli',required=True,type=pathlib.Path);p.add_argument('--library',required=True,type=pathlib.Path);p.add_argument('--work',required=True,type=pathlib.Path);p.add_argument('--report',required=True,type=pathlib.Path);p.add_argument('--exporter',type=pathlib.Path);p.add_argument('--oracle',type=pathlib.Path);p.add_argument('--old-generator',type=pathlib.Path);p.add_argument('--jdk',type=pathlib.Path);p.add_argument('--api-root',type=pathlib.Path);p.add_argument('--rustc',default='rustc');p.add_argument('--target',choices=PINS);p.add_argument('--stock-tool',type=pathlib.Path);p.add_argument('--case',action='append',choices=CASES,default=[]);p.add_argument('--legacy-root',type=pathlib.Path);a=p.parse_args()
    if a.stock_tool:stock(a)
    else:proof(a)
if __name__=='__main__':main()
