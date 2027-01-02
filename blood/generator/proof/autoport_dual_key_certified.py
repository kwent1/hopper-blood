#!/usr/bin/env python3
"""Actual official Java two independent registered keys, unchanged Rust oracle,
and emitted Rust ordered queue traces. Recording doubles, not gameplay."""
import argparse,hashlib,io,json,os,pathlib,subprocess,zipfile
from autoport_stride_certified import PINS,ROOT,CLASS,SOURCE_PATH,MIT,archive,read_zip,sh,run,ok,replace_method
from autoport_ordered_certified import javac,verified_cp,write_sources,modern_stubs,stock as build_stock
from autoport_certified import replace_once
URL='https://modrinth.com/mod/autoport-dual-key';REPO='https://github.com/example/autoport-dual-key'
def label(single):return 'strict_fabric_two_registered_keys_'+('single' if single[0] else 'drain')+'_then_'+('single' if single[1] else 'drain')+'_literal_chat_v1'
CASES={
 'drain-single': [('O','first',False,['first drain']),('Z','second',True,['second one','second two'])],
 'single-drain': [('Z','first',True,['first one','first two']),('A','second',False,['second drain'])],
 'single-single': [('A','zeta',True,['first zeta']),('B','alpha',True,['second alpha'])],
 'drain-drain-max': [('B','first',False,[f'first {i}' for i in range(15)]+['x'*256]),('O','second',False,[f'second {i}' for i in range(15)]+[''])]
}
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
        KeyMapping a=KeyMappingHelper.REGISTERED.get(0),b=KeyMappingHelper.REGISTERED.get(1);
        System.out.println("key:"+a.name+":"+a.key);System.out.println("key:"+b.name+":"+b.key);
        Minecraft c=new Minecraft();
        int[] arrivalsA={3,0,0,0,0,2,0,1},arrivalsB={1,2,0,0,0,1,3,0};
        boolean[] present={false,true,true,true,true,false,true,true};
        for(int i=0;i<arrivalsA.length;i++){
            c.player=present[i]?new LocalPlayer():null;a.queue(arrivalsA[i]);b.queue(arrivalsB[i]);
            System.out.println("tick:"+i+":"+present[i]+":"+a.queued()+","+b.queued());
            ClientTickEvents.fire(c);System.out.println("queued:"+a.queued()+","+b.queued());
        }
    }
}'''
def source(keys):
    head='''package demo;
import net.fabricmc.api.ClientModInitializer;
import net.fabricmc.fabric.api.client.event.lifecycle.v1.ClientTickEvents;
import net.fabricmc.fabric.api.client.keymapping.v1.KeyMappingHelper;
import net.minecraft.client.KeyMapping;
import com.mojang.blaze3d.platform.InputConstants;
import net.minecraft.network.chat.Component;
public final class Main implements ClientModInitializer {
'''
    for name,(letter,action,_,_) in zip(('FIRST','SECOND'),keys):
        head+=f'    private static final KeyMapping {name} = new KeyMapping("key.autoport_dual_key.{action}", InputConstants.Type.KEYBOARD, InputConstants.KEY_{letter}, KeyMapping.Category.MISC);\n'
    head+='''    @Override public void onInitializeClient() {
        KeyMappingHelper.registerKeyMapping(FIRST);
        KeyMappingHelper.registerKeyMapping(SECOND);
        ClientTickEvents.END_CLIENT_TICK.register(client -> {
            if (client.player == null) return;
'''
    for name,(_,_,single,messages) in zip(('FIRST','SECOND'),keys):
        flow='if' if single else 'while';head+=f'            {flow} ({name}.consumeClick()) {{\n'+''.join(f'                client.player.sendSystemMessage(Component.literal("{m}"));\n' for m in messages)+'            }\n'
    return head+'        });\n    }\n}\n'
def fixture(a,target,case):
    keys=CASES[case];game=PINS[target][0];d=a.work/(case+'-'+target+'-inputs');d.mkdir();text=source(keys);java=a.jdk/'bin/java';files=write_sources(d,{SOURCE_PATH:text});classes=d/'official-classes';classes.mkdir();cp=verified_cp(a.api_root,game)
    warnings=javac(java,files,classes,cp);assert [p.relative_to(classes).as_posix() for p in classes.rglob('*.class')]==[CLASS];cb=(classes/CLASS).read_bytes();assert int.from_bytes(cb[6:8],'big')==69
    meta=json.dumps({'schemaVersion':1,'id':'autoport_dual_key','version':'1.0.0','name':'Synthetic two-key fixture','description':'Authored JDK25 fixture compiled against exact official API classpath; recording runtime doubles only.','authors':['Hopper QA'],'environment':'client','license':'MIT','entrypoints':{'client':['demo.Main']},'depends':{'fabricloader':'>=0.20.1','minecraft':'>=26.3','fabric-api':'*'}},separators=(',',':')).encode();jar=d/'original.jar';src=d/'source.zip'
    archive(jar,{'fabric.mod.json':meta,'LICENSE':MIT.encode(),CLASS:cb,'META-INF/MANIFEST.MF':b'Manifest-Version: 1.0\r\n\r\n'});archive(src,{ROOT+'/LICENSE':MIT.encode(),ROOT+'/'+SOURCE_PATH:text.encode(),ROOT+'/src/main/resources/fabric.mod.json':meta})
    stub_dir=d/'recording-classes';stub_dir.mkdir();sw=javac(java,write_sources(d/'recording-inputs',modern_stubs()|{'src/probe/Runner.java':RUNNER}),stub_dir,[jar]);assert not (stub_dir/'demo').exists()
    trace=ok([java,'-cp',os.pathsep.join(map(str,[jar,stub_dir])),'probe.Runner']).stdout.splitlines()
    assert trace[:4]==['registrations:1','keys:2']+[f'key:key.autoport_dual_key.{action}:{ord(letter)-65+4}' for letter,action,_,_ in keys]
    assert (classes/CLASS).read_bytes()==read_zip(jar)[CLASS]==cb
    m={'target':target,'game':game,'fixture':case,'keys':[{'letter':letter,'action':action,'single_click':single,'messages':messages,'sdl_scancode':ord(letter)-65+4} for letter,action,single,messages in keys],'official_classpath':[(p.name,sh(p,256)) for p in cp],'class_sha512':hashlib.sha512(cb).hexdigest(),'source_text_sha512':hashlib.sha512(text.encode()).hexdigest(),'jar_sha512':sh(jar),'source_sha512':sh(src),'class_major':69,'java_version':subprocess.check_output([java,'-version'],stderr=subprocess.STDOUT,text=True).strip(),'javac_warnings':warnings,'stub_warnings':sw,'runtime_recording_doubles_only':True}
    return jar,src,text,trace,m
def export(a,d,target,jar,src):
    game,date,_,_=PINS[target];d.mkdir(mode=0o700)
    cap={'schema':1,'modrinth_url':URL,'project':{'id':'DualKeyFixture1','project_type':'mod','slug':'autoport-dual-key','title':'Synthetic two-key fixture','license':{'id':'MIT'},'source_url':REPO,'loaders':['fabric'],'game_versions':[game]},'version':{'id':'DualKeyRelease1','project_id':'DualKeyFixture1','version_number':'1.0.0','loaders':['fabric'],'game_versions':[game],'files':[{'filename':'dual.jar','url':'https://cdn.modrinth.com/data/DualKeyFixture1/dual.jar','size':jar.stat().st_size,'hashes':{'sha512':sh(jar)},'primary':True}]},'source':{'repo':REPO,'ref':{'name':'v1.0.0','tag':True},'license':'MIT'}}
    capture=d/'capture.json';capture.write_text(json.dumps(cap,separators=(',',':')));q=ok([a.exporter,'--export-local',d,'analysis.zip',a.library,jar,sh(jar),src,sh(src),capture,sh(capture),target,date,game]);summary=json.loads(q.stdout);assert summary['basis']=='trusted_local_static_check' and not summary['remote_lookup'] and summary['source_files']==1;return d/'analysis.zip',capture
def candidate(a,target,analysis,jar,src,base,front=False,producer=None):
    exe=a.cli if front else (producer or a.generator);return run([exe,'autoport-source',target,analysis,jar,sh(jar),URL,src,sh(src),REPO,base],os.environ|{'HOPPER_BLOOD_GENERATOR_BIN':str(a.generator.resolve())})
def rust_trace(a,d,code):
    body=code.split('ClientTickPostEvent) {\n',1)[1].rsplit('    }\n}\n',1)[0];register=code.split('RegistrationContext) {\n',1)[1].split('    }\n',1)[0];idline=next(x for x in code.splitlines() if x.startswith('pub const ID:'))
    shim=idline+'''
struct Text; impl Text { fn literal(s:&'static str)->&'static str{s} }
struct KeyRegistration {id:&'static str,default:&'static str,label:&'static str,category:&'static str}
impl KeyRegistration {fn new(id:&'static str,default:&'static str)->Self {Self{id,default,label:"",category:""}} fn label(mut self,s:&'static str)->Self{self.label=s;self} fn category(mut self,s:&'static str)->Self{self.category=s;self}}
struct Registrar{keys:Vec<KeyRegistration>}
impl Registrar {fn register_key_mapping(&mut self,k:KeyRegistration){self.keys.push(k);}}
struct Host {present:bool,pending:[usize;2],ids:[&'static str;2],owner:&'static str}
struct MappingRef(usize);
impl MappingRef{fn consume_click(&self,h:&mut Host)->Option<bool>{Some(h.consume(self.0))}}
#[allow(dead_code)]impl Host {
  fn local_player(&self)->Option<()> {self.present.then_some(())}
  fn key_index(&self,owner:&str,id:&str)->usize{assert_eq!(owner,self.owner);self.ids.iter().position(|v|*v==id).unwrap()}
  fn consume(&mut self,key:usize)->bool{if self.pending[key]==0{false}else{self.pending[key]-=1;true}}
  fn consume_click(&mut self,owner:&str,id:&str)->bool{let k=self.key_index(owner,id);self.consume(k)}
  fn mod_key_mapping(&self,owner:&str,id:&str)->Option<MappingRef>{Some(MappingRef(self.key_index(owner,id)))}
  fn chat_line(&mut self,s:&str)->Result<(),()>{println!("message:{s}");Ok(())}
}
fn register(r:&mut Registrar){
'''+register+'}\nfn tick(host:&mut Host){\n'+body+'}\nfn main(){let mut r=Registrar{keys:Vec::new()};register(&mut r);println!("registrations:1");println!("keys:{}",r.keys.len());assert_eq!(r.keys.len(),2);for k in &r.keys{assert_eq!(k.category,"key.category.minecraft.misc");let code=k.default.as_bytes().last().unwrap()-b\'a\'+4;println!("key:{}:{code}",k.label);}let mut host=Host{present:false,pending:[0,0],ids:[r.keys[0].id,r.keys[1].id],owner:ID};let a=[3,0,0,0,0,2,0,1];let b=[1,2,0,0,0,1,3,0];let present=[false,true,true,true,true,false,true,true];for t in 0..8{host.present=present[t];host.pending[0]+=a[t];host.pending[1]+=b[t];println!("tick:{t}:{}:{},{}",host.present,host.pending[0],host.pending[1]);tick(&mut host);println!("queued:{},{}",host.pending[0],host.pending[1]);}}\n'
    p=d/'trace.rs';p.write_text(shim);bin=d/'trace';ok([a.rustc,'--edition=2024',p,'-o',bin]);return body,ok([bin]).stdout.splitlines()
def expected_queues(keys):
    a=[3,0,0,0,0,2,0,1];b=[1,2,0,0,0,1,3,0];present=[False,True,True,True,True,False,True,True];state=[0,0];rows=[]
    for t in range(8):
        state[0]+=a[t];state[1]+=b[t]
        if present[t]:
            for i,k in enumerate(keys):state[i]=max(0,state[i]-1) if k[2] else 0
        rows.append(state.copy())
    return rows
def cp_fields(data):
    s=io.BytesIO(data)
    def n(k):return int.from_bytes(s.read(k),'big')
    assert n(4)==0xcafebabe;n(4);count=n(2);cp={};i=1
    while i<count:
        tag=n(1)
        if tag==1:cp[i]=(tag,s.read(n(2)).decode())
        elif tag in (7,8,16,19,20):cp[i]=(tag,n(2))
        elif tag in (9,10,11,12,17,18):cp[i]=(tag,n(2),n(2))
        elif tag==15:cp[i]=(tag,n(1),n(2))
        elif tag in (3,4):n(4)
        elif tag in (5,6):n(8);i+=1
        else:raise AssertionError(tag)
        i+=1
    result={}
    for j,v in cp.items():
        if v[0]!=9:continue
        owner=cp[cp[v[1]][1]][1];nat=cp[v[2]];name=cp[nat[1]][1];desc=cp[nat[2]][1]
        if owner=='demo/Main' and name in ('FIRST','SECOND') and desc=='Lnet/minecraft/client/KeyMapping;':result[name]=j.to_bytes(2,'big')
    assert set(result)=={'FIRST','SECOND'};return result
def cross_key(data,method):
    fields=cp_fields(data)
    return replace_method(data,method,b'\xb2'+fields['FIRST'],b'\xb2'+fields['SECOND'])
def stock_guards(a,target,d,raw):
    ext=PINS[target][3];m=read_zip(raw);c=json.loads(m['NOTICE-AUTOPORT.json']);code=m['src/lib.rs'];marker=d/'compiler-called';tool=d/('cargo-'+target+'-mod');tool.write_text('#!/usr/bin/env python3\nimport pathlib\npathlib.Path('+repr(str(marker))+').write_text("called")\nraise SystemExit(77)\n');tool.chmod(0o700)
    def changed(old,new):assert old in code;return m|{'src/lib.rs':code.replace(old,new)}
    muts=[('wrong-flow-label',m|{'NOTICE-AUTOPORT.json':json.dumps(c|{'certification':label([True,True])}).encode()}),('old-key-label',m|{'NOTICE-AUTOPORT.json':json.dumps(c|{'certification':'strict_fabric_guarded_key_literal_chat_v1'}).encode()}),('wrong-first-flow',changed(b'while host.',b'if host.')),('cross-key-handler',changed(b'ID, "second"',b'ID, "first"')),('duplicate-key-default',changed(b'key.keyboard.z',b'key.keyboard.o')),('wrong-label-owner',changed(b'key.autoport_dual_key.second',b'key.other.second')),('duplicate-register-label',changed(b'key.autoport_dual_key.second',b'key.autoport_dual_key.first')),('wrong-category',changed(b'key.category.minecraft.misc',b'key.category.minecraft.movement')),('wrong-count',m|{'NOTICE-AUTOPORT.json':json.dumps(c|{'converter_statements':36,'converter_converted':36}).encode()}),('wrong-source-owner',m|{'NOTICE-AUTOPORT.json':json.dumps(c|{'source_class':'demo.Other'}).encode()})];rows=[]
    for title,v in muts:
        bad=d/(title+ext);archive(bad,v);out=d/(title+'-result');r=run([a.cli,'autoport-build',target,bad,sh(bad,256),out,'--stock-tool',tool,sh(tool,256)]);assert r.returncode!=0 and not marker.exists() and not out.with_suffix(ext).exists(),(target,title,r.stdout,r.stderr);rows.append({'target':target,'case':title,'compiler_invoked':False,'no_output':True,'diagnostic':r.stderr.strip()})
    return rows
def proof(a):
    a.work.mkdir();report={'scope':'Official JDK25 two distinct key declarations/registrations and ordered independent queues, exact original Rust and emitted Rust traces. Recording doubles only; authentic stock fit separate.','positive':[],'negative':[],'stock_precompiler_refusals':[]}
    for target,(_,_,pin,ext) in PINS.items():
        for case,keys in CASES.items():
            jar,src,text,jvm,meta=fixture(a,target,case);d=a.work/(case+'-'+target);analysis,cap=export(a,d,target,jar,src);raw=d/'raw';r=candidate(a,target,analysis,jar,src,raw);assert r.returncode==0,(target,case,r.stdout,r.stderr);front=d/'front';r=candidate(a,target,analysis,jar,src,front,True);assert r.returncode==0,(target,case,r.stdout,r.stderr);x=raw.with_suffix(ext);y=front.with_suffix(ext);assert x.read_bytes()==y.read_bytes()
            m=read_zip(x);cert=json.loads(m['NOTICE-AUTOPORT.json']);code=m['src/lib.rs'].decode();count=sum(len(k[3]) for k in keys)+4;assert cert['certification']==label([k[2] for k in keys]) and cert['complete'] and cert['source_bytecode_verified'] and not cert['sdk_compilation_verified'] and cert['sdk']==pin and cert['converter_kept']==0 and not cert['missing'] and cert['converter_statements']==cert['converter_converted']==count and cert['source_files']==[SOURCE_PATH];assert cert['original_jar_sha512']==sh(jar) and cert['source_archive_sha512']==sh(src) and len(m)==9 and m['LICENSE']==m['NOTICE-Source-MIT.txt']==MIT.encode() and sh(cap) in m['NOTICE-Port.txt'].decode()
            ref=json.loads(subprocess.run([a.oracle],input=json.dumps([{'path':SOURCE_PATH,'text':text}]),text=True,capture_output=True,check=True).stdout);assert ref['converted']==ref['statements']==count and ref['kept']==0 and ref['key_defaults']=={'key.autoport_dual_key.'+k[1]:'key.keyboard.'+k[0].lower() for k in keys}
            body,trace=rust_trace(a,d,code);expected=ref['hooks']['client_tick_post'][0]['lines']
            if target=='sunrise':
                for k in keys:expected=[line.replace(f'host.consume_click(ID, "{k[1]}")',f'host.mod_key_mapping(ID, "{k[1]}").and_then(|k| k.consume_click(host)).unwrap_or(false)') for line in expected]
            assert [line[8:] for line in body.splitlines()]==expected and trace==jvm,(target,case,trace,jvm,expected)
            queued=[list(map(int,i.split(':')[1].split(','))) for i in trace if i.startswith('queued:')];assert queued==expected_queues(keys)
            again=candidate(a,target,analysis,jar,src,front,True);assert again.returncode!=0 and x.read_bytes()==y.read_bytes()
            old=d/'old';rr=candidate(a,target,analysis,jar,src,old,producer=a.old_generator);assert rr.returncode!=0 and not old.with_suffix(ext).exists(),(case,target,rr.stdout,rr.stderr)
            with zipfile.ZipFile(analysis) as z:
                checked=json.loads(z.read('report.json'))['checked']['report'];scan=checked['scan'];mapped=scan['mapped'] if target=='horizon' else checked['sunrise']['mapped'];assert len(mapped)==12 and not any(scan[k] for k in ('unknown','unknown_mixins','bundled'));meta['exact_target_scan_rows']=[{'entry':m['entry'],'status':m['status']} for m in mapped]
            report['positive'].append(meta|{'capture_sha512':sh(cap),'candidate_sha256':sh(x,256),'candidate_bytes':x.stat().st_size,'certificate':cert['certification'],'original_rust_target_adapted_exact':True,'native_frontend_and_generator_bytes_equal':True,'prior_producer_refused':True,'trace':trace,'independent_queues_after_each_tick':queued,'recording_trace_events':len(trace),'no_overwrite':True,'stock_verified':False})
            if case!='drain-single':continue
            guards=[
              ('source-duplicate-default',lambda b:b.replace(b'KEY_Z',b'KEY_O'),None),
              ('source-duplicate-id',lambda b:b.replace(b'autoport_dual_key.second',b'autoport_dual_key.first'),None),
              ('source-duplicate-registration',lambda b:b.replace(b'registerKeyMapping(SECOND)',b'registerKeyMapping(FIRST)'),None),
              ('source-cross-key-handler',lambda b:b.replace(b'if (SECOND.consumeClick())',b'if (FIRST.consumeClick())'),None),
              ('source-click-mode',lambda b:b.replace(b'while (FIRST.consumeClick())',b'if (FIRST.consumeClick())'),None),
              ('source-reordered-callback',lambda b:b.replace(b'FIRST.consumeClick()',b'TEMP.consumeClick()').replace(b'SECOND.consumeClick()',b'FIRST.consumeClick()').replace(b'TEMP.consumeClick()',b'SECOND.consumeClick()'),None),
              ('source-guard',lambda b:b.replace(b'== null',b'!= null'),None),
              ('source-extra-effect',lambda b:b.replace(b'if (SECOND.consumeClick()) {',b'if (SECOND.consumeClick()) { System.out.println("extra");'),None),
              ('jvm-cross-key-receiver',None,lambda b:cross_key(b,'lambda$onInitializeClient$0')),
              ('jvm-duplicate-registration',None,lambda b:cross_key(b,'onInitializeClient')),
              ('jvm-first-message',None,lambda b:replace_once(b,b'first drain',b'wrong drain')),
              ('jvm-key-default',None,lambda b:replace_once(b,b'\x10\x12',b'\x10\x13')),
              ('jvm-guard',None,lambda b:replace_method(b,'lambda$onInitializeClient$0',b'\xc7\x00\x04\xb1',b'\xc6\x00\x04\xb1'))]
            for name,smut,jmut in guards:
                g=d/name;g.mkdir();j=jar;s=src
                if smut:v=read_zip(src);v[ROOT+'/'+SOURCE_PATH]=smut(v[ROOT+'/'+SOURCE_PATH]);s=g/'source.zip';archive(s,v)
                if jmut:v=read_zip(jar);v[CLASS]=jmut(v[CLASS]);j=g/'original.jar';archive(j,v)
                ex,_=export(a,g/'analysis',target,j,s);base=g/'refused';r=candidate(a,target,ex,j,s,base,True);assert r.returncode!=0 and not base.with_suffix(ext).exists(),(name,target,r.stdout,r.stderr)
                report['negative'].append({'target':target,'case':name,'diagnostic':r.stderr[-600:].strip(),'no_output':True})
            g=d/'stock-guards';g.mkdir();report['stock_precompiler_refusals'].extend(stock_guards(a,target,g,x))
    report['summary']={'raw_candidates':len(report['positive']),'prior_producer_refusals':len(report['positive']),'source_jvm_refusals':len(report['negative']),'stock_precompiler_refusals':len(report['stock_precompiler_refusals']),'trace_events':sum(r['recording_trace_events'] for r in report['positive']),'stock_packages':0}
    if a.legacy_root:
        report['legacy_candidate_regression']=legacy_replay(a)
        report['summary']['legacy_candidate_exact']=len(report['legacy_candidate_regression'])
    a.report.write_text(json.dumps(report,indent=2)+'\n');print(report['summary'])
def legacy_replay(a):
    from autoport_assigned_key_certified import legacy_replay as previous,candidate as assigned_candidate,CASES as ASSIGNED_CASES
    rows=previous(a);out=a.work/'legacy-replay';w=a.legacy_root/'hopper-wave16-assigned-fixtures'
    for case in ASSIGNED_CASES:
        for target,(_,_,_,ext) in PINS.items():
            d=w/(case+'-'+target);sd=w/(case+'-'+target+'-inputs');base=out/(f'16-{case}-{target}')
            r=assigned_candidate(a,target,d/'analysis.zip',sd/'original.jar',sd/'source.zip',base,True);assert r.returncode==0,(case,target,r.stderr)
            current=base.with_suffix(ext);prior=d/('raw'+ext);assert current.read_bytes()==prior.read_bytes(),(case,target)
            rows.append({'fixture':case,'target':target,'prior_wave':16,'candidate_sha256':sh(current,256),'bytes':current.stat().st_size,'exact_bytes':True})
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
