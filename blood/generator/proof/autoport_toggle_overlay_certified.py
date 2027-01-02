#!/usr/bin/env python3
"""Actual official JDK25 registered single-key Boolean toggle and local
nonanimated action-bar source, original Rust differential, exact Blood
source packages and stock SDK admission. Recording doubles, not gameplay."""
import argparse,hashlib,json,os,pathlib,re,subprocess,zipfile
from autoport_stride_certified import PINS,ROOT,CLASS,SOURCE_PATH,MIT,archive,read_zip,sh,run,ok,replace_method
from autoport_ordered_certified import javac,verified_cp,write_sources,stock as build_stock
from autoport_overlay_certified import stubs as overlay_stubs
from autoport_certified import replace_once
from autoport_counter_certified import layout
URL='https://modrinth.com/mod/autoport-toggle-overlay';REPO='https://github.com/example/autoport-toggle-overlay'
# Explicit initial false/true, independent field/default/action identities,
# ordinary and boundary literal lengths. Every click toggles exactly once.
CASES={
 'toggle-off-o':(False,'O','toggle','enabled','ON','OFF'),
 'toggle-on-a':(True,'A','invert','featureOn','enabled','disabled'),
 'toggle-max-z':(False,'Z','mode','activeFlag','x'*256,''),
}
PRESENT=[False,True,True,True,False,True,True,True,False,True]
ARRIVALS=[3,0,0,1,2,0,0,1,1,0]
LAMBDA='lambda$onInitializeClient$0'
def label(initial):return 'strict_fabric_single_registered_key_toggle_'+str(initial).lower()+'_nonanimated_overlay_v1'
def source(case):
    initial,letter,action,field,on,off=CASES[case]
    return f'''package demo;
import net.fabricmc.api.ClientModInitializer;
import net.fabricmc.fabric.api.client.event.lifecycle.v1.ClientTickEvents;
import net.fabricmc.fabric.api.client.keymapping.v1.KeyMappingHelper;
import net.minecraft.client.KeyMapping;
import com.mojang.blaze3d.platform.InputConstants;
import net.minecraft.network.chat.Component;
public final class Main implements ClientModInitializer {{
    private static final KeyMapping KEY = new KeyMapping("key.autoport_toggle.{action}", InputConstants.Type.KEYBOARD, InputConstants.KEY_{letter}, KeyMapping.Category.MISC);
    private static boolean {field} = {str(initial).lower()};
    @Override public void onInitializeClient() {{
        KeyMappingHelper.registerKeyMapping(KEY);
        ClientTickEvents.END_CLIENT_TICK.register(client -> {{
            if (client.player == null) return;
            if (KEY.consumeClick()) {{
                {field} = !{field};
                if ({field}) {{
                    client.gui.hud.setOverlayMessage(Component.literal("{on}"), false);
                }} else {{
                    client.gui.hud.setOverlayMessage(Component.literal("{off}"), false);
                }}
            }}
        }});
    }}
}}
'''
RUNNER='''package probe;
import demo.Main;
import net.minecraft.client.Minecraft;
import net.minecraft.client.KeyMapping;
import net.minecraft.client.player.LocalPlayer;
import net.fabricmc.fabric.api.client.event.lifecycle.v1.ClientTickEvents;
import net.fabricmc.fabric.api.client.keymapping.v1.KeyMappingHelper;
public final class Runner {
    public static void main(String[] args) throws Exception {
        new Main().onInitializeClient();
        System.out.println("registrations:"+ClientTickEvents.count());
        System.out.println("keys:"+KeyMappingHelper.REGISTERED.size());
        KeyMapping key=KeyMappingHelper.REGISTERED.get(0);
        System.out.println("key:"+key.name+":"+key.key);
        // Test-only observation of the exact original private static JVM
        // field, never a modification or a part of the original mod JAR.
        var state=Main.class.getDeclaredField(args[0]);state.setAccessible(true);
        System.out.println("initial:"+state.getBoolean(null));
        Minecraft c=new Minecraft();
        boolean[] present={false,true,true,true,false,true,true,true,false,true};
        int[] arrivals={3,0,0,1,2,0,0,1,1,0};
        for(int i=0;i<present.length;i++){
            c.player=present[i]?new LocalPlayer():null;key.queue(arrivals[i]);
            System.out.println("tick:"+i+":"+present[i]+":"+key.queued()+":"+state.getBoolean(null));
            ClientTickEvents.fire(c);
            System.out.println("after:"+key.queued()+":"+state.getBoolean(null)+":"+c.gui.hud.slot);
        }
    }
}'''
def stubs():
    # Official class uses the identical JVM SDL values; these recording
    # doubles implement no game behavior beyond access/queue/effect.
    return overlay_stubs()|{'src/probe/Runner.java':RUNNER}
def expected_trace(case):
    initial,letter,action,field,on,off=CASES[case];state=initial;pending=0;slot='<none>'
    b=lambda x:str(x).lower()
    trace=['registrations:1','keys:1',f'key:key.autoport_toggle.{action}:{ord(letter)-65+4}','initial:'+b(initial)]
    for i,(present,arrival) in enumerate(zip(PRESENT,ARRIVALS)):
        pending+=arrival;trace.append(f'tick:{i}:{b(present)}:{pending}:{b(state)}')
        if present and pending:
            pending-=1;state=not state;slot=on if state else off;trace.append('overlay:'+slot+':false')
        trace.append(f'after:{pending}:{b(state)}:{slot}')
    return trace
def fixture(a,target,case):
    initial,letter,action,field,on,off=CASES[case];game=PINS[target][0];d=a.work/(case+'-'+target+'-inputs');d.mkdir();text=source(case);java=a.jdk/'bin/java';files=write_sources(d,{SOURCE_PATH:text});classes=d/'official-classes';classes.mkdir();cp=verified_cp(a.api_root,game)
    warnings=javac(java,files,classes,cp);assert [p.relative_to(classes).as_posix() for p in classes.rglob('*.class')]==[CLASS];cb=(classes/CLASS).read_bytes();assert int.from_bytes(cb[6:8],'big')==69
    meta=json.dumps({'schemaVersion':1,'id':'autoport_toggle','version':'1.0.0','name':'Synthetic registered Boolean toggle overlay fixture','description':'Authored JDK25 fixture compiled against exact official API classpath; recording runtime doubles only.','authors':['Hopper QA'],'environment':'client','license':'MIT','entrypoints':{'client':['demo.Main']},'depends':{'fabricloader':'>=0.20.1','minecraft':'>=26.3','fabric-api':'*'}},separators=(',',':')).encode();jar=d/'original.jar';src=d/'source.zip'
    archive(jar,{'fabric.mod.json':meta,'LICENSE':MIT.encode(),CLASS:cb,'META-INF/MANIFEST.MF':b'Manifest-Version: 1.0\r\n\r\n'});archive(src,{ROOT+'/LICENSE':MIT.encode(),ROOT+'/'+SOURCE_PATH:text.encode(),ROOT+'/src/main/resources/fabric.mod.json':meta})
    stub_dir=d/'recording-classes';stub_dir.mkdir();sw=javac(java,write_sources(d/'recording-inputs',stubs()),stub_dir,[jar]);assert not (stub_dir/'demo').exists()
    trace=ok([java,'-cp',os.pathsep.join(map(str,[jar,stub_dir])),'probe.Runner',field]).stdout.splitlines();assert trace==expected_trace(case)
    assert (classes/CLASS).read_bytes()==read_zip(jar)[CLASS]==cb
    m={'target':target,'game':game,'fixture':case,'initial':initial,'key':{'letter':letter,'action':action,'scancode':ord(letter)-65+4},'field':field,'on':on,'off':off,'official_classpath':[(p.name,sh(p,256)) for p in cp],'class_sha512':hashlib.sha512(cb).hexdigest(),'source_text_sha512':hashlib.sha512(text.encode()).hexdigest(),'jar_sha512':sh(jar),'source_sha512':sh(src),'class_major':69,'java_version':subprocess.check_output([java,'-version'],stderr=subprocess.STDOUT,text=True).strip(),'javac_warnings':warnings,'stub_warnings':sw,'runtime_recording_doubles_only':True,'private_field_observation_test_only':True}
    return jar,src,text,trace,m
def export(a,d,target,jar,src):
    game,date,_,_=PINS[target];d.mkdir(mode=0o700)
    cap={'schema':1,'modrinth_url':URL,'project':{'id':'ToggleFixture1','project_type':'mod','slug':'autoport-toggle-overlay','title':'Synthetic registered Boolean toggle overlay fixture','license':{'id':'MIT'},'source_url':REPO,'loaders':['fabric'],'game_versions':[game]},'version':{'id':'ToggleRelease1','project_id':'ToggleFixture1','version_number':'1.0.0','loaders':['fabric'],'game_versions':[game],'files':[{'filename':'toggle.jar','url':'https://cdn.modrinth.com/data/ToggleFixture1/toggle.jar','size':jar.stat().st_size,'hashes':{'sha512':sh(jar)},'primary':True}]},'source':{'repo':REPO,'ref':{'name':'v1.0.0','tag':True},'license':'MIT'}}
    capture=d/'capture.json';capture.write_text(json.dumps(cap,separators=(',',':')));q=ok([a.exporter,'--export-local',d,'analysis.zip',a.library,jar,sh(jar),src,sh(src),capture,sh(capture),target,date,game]);summary=json.loads(q.stdout);assert summary['basis']=='trusted_local_static_check' and not summary['remote_lookup'] and summary['source_files']==1;return d/'analysis.zip',capture
def candidate(a,target,analysis,jar,src,base,front=False,producer=None):
    exe=a.cli if front else (producer or a.generator)
    return run([exe,'autoport-source',target,analysis,jar,sh(jar),URL,src,sh(src),REPO,base],os.environ|{'HOPPER_BLOOD_GENERATOR_BIN':str(a.generator.resolve())})
def rust_trace(a,d,code,case):
    initial,letter,action,field,on,off=CASES[case];symbol=re.sub(r'(?<=[a-z0-9])(?=[A-Z])','_',field).upper()
    body=code.split('ClientTickPostEvent) {\n',1)[1].rsplit('    }\n}\n',1)[0];register=code.split('RegistrationContext) {\n',1)[1].split('    }\n',1)[0];idline=next(x for x in code.splitlines() if x.startswith('pub const ID:'));declaration=next(x for x in code.splitlines() if x.startswith('static '))
    assert declaration==f'static {symbol}: AtomicBool = AtomicBool::new({str(initial).lower()});'
    shim='use std::sync::atomic::{AtomicBool, Ordering::Relaxed};\n'+idline+'\n'+declaration+'''
struct Text; impl Text { fn literal(s:&'static str)->&'static str{s} }
struct KeyRegistration {id:&'static str,default:&'static str,label:&'static str,category:&'static str}
impl KeyRegistration {fn new(id:&'static str,default:&'static str)->Self {Self{id,default,label:"",category:""}} fn label(mut self,s:&'static str)->Self{self.label=s;self} fn category(mut self,s:&'static str)->Self{self.category=s;self}}
struct Registrar{keys:Vec<KeyRegistration>}
impl Registrar {fn register_key_mapping(&mut self,k:KeyRegistration){self.keys.push(k);}}
struct Host {present:bool,pending:usize,key:&'static str,slot:&'static str}
struct MappingRef;
impl MappingRef{fn consume_click(&self,h:&mut Host)->Option<bool>{Some(h.consume())}}
#[allow(dead_code)]impl Host {
 fn local_player(&self)->Option<()> {self.present.then_some(())}
 fn check_key(&self,owner:&str,id:&str){assert_eq!(owner,ID);assert_eq!(id,self.key);}
 fn consume(&mut self)->bool{if self.pending==0{false}else{self.pending-=1;true}}
 fn consume_click(&mut self,owner:&str,id:&str)->bool{self.check_key(owner,id);self.consume()}
 fn mod_key_mapping(&self,owner:&str,id:&str)->Option<MappingRef>{self.check_key(owner,id);Some(MappingRef)}
 fn show_action_bar(&mut self,s:&'static str)->Result<(),()>{self.set_overlay_message(s,false)}
 fn set_overlay_message(&mut self,s:&'static str,animate:bool)->Result<(),()>{assert!(!animate);self.slot=s;println!("overlay:{s}:{animate}");Ok(())}
}
fn register(r:&mut Registrar){
'''+register+'}\nfn tick(host:&mut Host){\n'+body+'}\n'+f'''fn state()->bool{{{symbol}.load(Relaxed)}}
fn main(){{let mut r=Registrar{{keys:Vec::new()}};register(&mut r);println!("registrations:1");println!("keys:{{}}",r.keys.len());assert_eq!(r.keys.len(),1);let k=&r.keys[0];assert_eq!(k.category,"key.category.minecraft.misc");let default=k.default.as_bytes().last().unwrap()-b'a'+4;println!("key:{{}}:{{default}}",k.label);println!("initial:{{}}",state());let mut host=Host{{present:false,pending:0,key:k.id,slot:"<none>"}};let arrivals=[3,0,0,1,2,0,0,1,1,0];let present=[false,true,true,true,false,true,true,true,false,true];for i in 0..present.len(){{host.present=present[i];host.pending+=arrivals[i];println!("tick:{{i}}:{{}}:{{}}:{{}}",host.present,host.pending,state());tick(&mut host);println!("after:{{}}:{{}}:{{}}",host.pending,state(),host.slot);}}}}
'''
    p=d/'trace.rs';p.write_text(shim);binary=d/'trace';ok([a.rustc,'--edition=2024',p,'-o',binary]);return body,ok([binary]).stdout.splitlines(),symbol
def animate_first(data):
    _,methods=layout(data);start,size,_=methods[LAMBDA];code=data[start:start+size]
    assert code.count(b'\x03\xb6')==2
    code=code.replace(b'\x03\xb6',b'\x04\xb6',1)
    return data[:start]+code+data[start+size:]
def corrupt_boolean_join(data):
    _,methods=layout(data);pos,size=methods[LAMBDA][2];table=data[pos:pos+size]
    assert table[:6]==b'\x00\x05\x08\x12\x40\x01'
    return data[:pos+5]+b'\x02'+data[pos+6:]
def stock_guards(a,target,d,raw):
    ext=PINS[target][3];m=read_zip(raw);c=json.loads(m['NOTICE-AUTOPORT.json']);code=m['src/lib.rs'];marker=d/'compiler-called';tool=d/('cargo-'+target+'-mod');tool.write_text('#!/usr/bin/env python3\nimport pathlib\npathlib.Path('+repr(str(marker))+').write_text("called")\nraise SystemExit(77)\n');tool.chmod(0o700)
    def changed(old,new):assert old in code;return m|{'src/lib.rs':code.replace(old,new)}
    def recert(**kw):return m|{'NOTICE-AUTOPORT.json':json.dumps(c|kw).encode()}
    wrong_call=(b'set_overlay_message',b'show_action_bar') if target=='sunrise' else (b'show_action_bar',b'set_overlay_message')
    muts=[('wrong-initial-label',recert(certification=label(True))),('old-key-label',recert(certification='strict_fabric_guarded_key_single_click_literal_chat_v1')),('wrong-initial-state',changed(b'AtomicBool::new(false)',b'AtomicBool::new(true)')),('drain-instead-once',changed(b'if host.',b'while host.')),('wrong-toggle-negation',changed(b'!ENABLED.load',b'ENABLED.load')),('wrong-same-field',changed(b'ENABLED.store',b'OTHER.store')),('wrong-boolean-branch',changed(b'if ENABLED.load',b'if !ENABLED.load')),('wrong-action-key',changed(b'ID, "toggle"',b'ID, "other"')),('wrong-key-owner',changed(b'key.autoport_toggle.toggle',b'key.other.toggle')),('wrong-target-api',changed(*wrong_call)),('extra-state-write',changed(b'ENABLED.store(!ENABLED.load(Relaxed), Relaxed);',b'ENABLED.store(!ENABLED.load(Relaxed), Relaxed);\n            ENABLED.store(false, Relaxed);')),('wrong-count',recert(converter_statements=8,converter_converted=8)),('wrong-source-owner',recert(source_class='demo.Other')),('cargo-build-script',m|{'Cargo.toml':m['Cargo.toml'].replace(b'build = false',b'build = true')})]
    if target=='sunrise':muts.append(('animated-flag',changed(b', false);',b', true);')))
    rows=[]
    for title,v in muts:
        bad=d/(title+ext);archive(bad,v);out=d/(title+'-result');r=run([a.cli,'autoport-build',target,bad,sh(bad,256),out,'--stock-tool',tool,sh(tool,256)]);assert r.returncode!=0 and not marker.exists() and not out.with_suffix(ext).exists(),(target,title,r.stdout,r.stderr);rows.append({'target':target,'case':title,'compiler_invoked':False,'no_output':True,'diagnostic':r.stderr.strip()})
    return rows
def proof(a):
    a.work.mkdir();report={'scope':'Actual official JDK25 Java registered single-key Boolean toggle and local nonanimated actionbar. Exact unchanged original Rust converter raw hooks/state, actual Blood source candidate and independent recording doubles. Actual stock SDK separate; not gameplay.','positive':[],'negative':[],'stock_precompiler_refusals':[]}
    for target,(_,_,pin,ext) in PINS.items():
        for case,(initial,letter,action,field,on,off) in CASES.items():
            jar,src,text,jvm,meta=fixture(a,target,case);d=a.work/(case+'-'+target);analysis,cap=export(a,d,target,jar,src);raw=d/'raw';r=candidate(a,target,analysis,jar,src,raw);assert r.returncode==0,(target,case,r.stdout,r.stderr);front=d/'front';r=candidate(a,target,analysis,jar,src,front,True);assert r.returncode==0,(target,case,r.stdout,r.stderr);x=raw.with_suffix(ext);y=front.with_suffix(ext);assert x.read_bytes()==y.read_bytes()
            m=read_zip(x);cert=json.loads(m['NOTICE-AUTOPORT.json']);code=m['src/lib.rs'].decode();assert cert['certification']==label(initial) and cert['complete'] and cert['source_bytecode_verified'] and not cert['sdk_compilation_verified'] and cert['sdk']==pin and cert['converter_kept']==0 and not cert['missing'] and cert['converter_statements']==cert['converter_converted']==7 and cert['source_files']==[SOURCE_PATH];assert cert['original_jar_sha512']==sh(jar) and cert['source_archive_sha512']==sh(src) and len(m)==9 and m['LICENSE']==m['NOTICE-Source-MIT.txt']==MIT.encode() and sh(cap) in m['NOTICE-Port.txt'].decode()
            ref=json.loads(subprocess.run([a.oracle],input=json.dumps([{'path':SOURCE_PATH,'text':text}]),text=True,capture_output=True,check=True).stdout);assert ref['converted']==ref['statements']==7 and ref['kept']==0 and ref['key_defaults']=={'key.autoport_toggle.'+action:'key.keyboard.'+letter.lower()}
            body,trace,symbol=rust_trace(a,d,code,case);expected=ref['hooks']['client_tick_post'][0]['lines']
            assert ref['variables']==[[symbol,f'/// `Main.{field}` in the original.\nstatic {symbol}: AtomicBool = AtomicBool::new({str(initial).lower()});']]
            if target=='sunrise':
                expected=[line.replace(f'host.consume_click(ID, "{action}")',f'host.mod_key_mapping(ID, "{action}").and_then(|k| k.consume_click(host)).unwrap_or(false)') for line in expected]
                expected=[line.replace('show_action_bar(', 'set_overlay_message(').replace('"));','"), false);') if 'show_action_bar(' in line else line for line in expected]
            assert [line[8:] for line in body.splitlines()]==expected and trace==jvm==expected_trace(case),(target,case,trace,jvm,expected)
            again=candidate(a,target,analysis,jar,src,front,True);assert again.returncode!=0 and x.read_bytes()==y.read_bytes()
            old=d/'old';rr=candidate(a,target,analysis,jar,src,old,producer=a.old_generator);assert rr.returncode!=0 and not old.with_suffix(ext).exists(),(case,target,rr.stdout,rr.stderr)
            with zipfile.ZipFile(analysis) as z:
                checked=json.loads(z.read('report.json'))['checked']['report'];scan=checked['scan'];mapped=scan['mapped'] if target=='horizon' else checked['sunrise']['mapped'];assert len(mapped)==14 and not any(scan[k] for k in ('unknown','unknown_mixins','bundled'));meta['exact_target_scan_rows']=[{'entry':m['entry'],'status':m['status']} for m in mapped]
            report['positive'].append(meta|{'capture_sha512':sh(cap),'candidate_sha256':sh(x,256),'candidate_bytes':x.stat().st_size,'certificate':cert['certification'],'original_rust_state_and_target_adapted_hook_exact':True,'native_frontend_and_generator_bytes_equal':True,'prior_producer_refused':True,'trace':trace,'recording_trace_events':len(trace),'no_overwrite':True,'stock_verified':False})
            if case!='toggle-off-o':continue
            guards=[
              ('source-initial',lambda b:b.replace(b'enabled = false',b'enabled = true'),None),
              ('source-key-default',lambda b:b.replace(b'KEY_O',b'KEY_Z'),None),
              ('source-drain-click',lambda b:b.replace(b'if (KEY.consumeClick())',b'while (KEY.consumeClick())'),None),
              ('source-wrong-write',lambda b:b.replace(b'enabled = !enabled',b'enabled = true'),None),
              ('source-wrong-branch',lambda b:b.replace(b'if (enabled)',b'if (!enabled)'),None),
              ('source-public-boolean',lambda b:b.replace(b'private static boolean',b'public static boolean'),None),
              ('source-extra-state-write',lambda b:b.replace(b'enabled = !enabled;',b'enabled = !enabled; enabled = !enabled;'),None),
              ('source-animation',lambda b:b.replace(b', false)',b', true)'),None),
              ('source-key-owner',lambda b:b.replace(b'key.autoport_toggle.toggle',b'key.other.toggle'),None),
              ('source-guard',lambda b:b.replace(b'== null',b'!= null'),None),
              ('jvm-initial',None,lambda b:replace_method(b,'<clinit>',b'\x03\xb3',b'\x04\xb3')),
              ('jvm-negation-branch',None,lambda b:replace_method(b,LAMBDA,b'\x9a\x00\x07\x04\xa7\x00\x04\x03',b'\x99\x00\x07\x04\xa7\x00\x04\x03')),
              ('jvm-first-effect-animation',None,animate_first),
              ('jvm-first-effect-literal',None,lambda b:replace_once(b,b'\x00\x02ON',b'\x00\x02NO')),
              ('jvm-guard',None,lambda b:replace_method(b,LAMBDA,b'\xc7\x00\x04\xb1',b'\xc6\x00\x04\xb1')),
              ('jvm-stackmap-join-kind',None,corrupt_boolean_join)]
            for name,smut,jmut in guards:
                g=d/name;g.mkdir();j=jar;s=src
                if smut:v=read_zip(src);v[ROOT+'/'+SOURCE_PATH]=smut(v[ROOT+'/'+SOURCE_PATH]);s=g/'source.zip';archive(s,v)
                if jmut:v=read_zip(jar);v[CLASS]=jmut(v[CLASS]);j=g/'original.jar';archive(j,v)
                ex,_=export(a,g/'analysis',target,j,s);base=g/'refused';r=candidate(a,target,ex,j,s,base,True);assert r.returncode!=0 and not base.with_suffix(ext).exists(),(name,target,r.stdout,r.stderr)
                report['negative'].append({'target':target,'case':name,'diagnostic':r.stderr[-600:].strip(),'no_output':True})
            for name,changed in [('actual-drain-source-jvm',text.replace('if (KEY.consumeClick())','while (KEY.consumeClick())')),('actual-animated-source-jvm',text.replace(', false)',', true)')),('actual-inverted-branch-source-jvm',text.replace('if (enabled)','if (!enabled)'))]:
                g=d/name;g.mkdir();java=a.jdk/'bin/java';classes=g/'classes';classes.mkdir()
                javac(java,write_sources(g,{SOURCE_PATH:changed}),classes,verified_cp(a.api_root,PINS[target][0]))
                v=read_zip(jar);v[CLASS]=(classes/CLASS).read_bytes();j=g/'original.jar';archive(j,v)
                v=read_zip(src);v[ROOT+'/'+SOURCE_PATH]=changed.encode();s=g/'source.zip';archive(s,v)
                ex,_=export(a,g/'analysis',target,j,s);base=g/'refused';r=candidate(a,target,ex,j,s,base,True);assert r.returncode!=0 and not base.with_suffix(ext).exists(),(name,target,r.stdout,r.stderr)
                report['negative'].append({'target':target,'case':name,'actual_official_compilation':True,'jar_sha512':sh(j),'source_sha512':sh(s),'diagnostic':r.stderr[-600:].strip(),'no_output':True})
            g=d/'stock-guards';g.mkdir();report['stock_precompiler_refusals'].extend(stock_guards(a,target,g,x))
    report['summary']={'raw_candidates':len(report['positive']),'prior_producer_refusals':len(report['positive']),'source_jvm_refusals':len(report['negative']),'stock_precompiler_refusals':len(report['stock_precompiler_refusals']),'trace_events':sum(r['recording_trace_events'] for r in report['positive']),'stock_packages':0}
    if a.legacy_root:
        report['legacy_candidate_regression']=legacy_replay(a)
        report['summary']['legacy_candidate_exact']=len(report['legacy_candidate_regression'])
    a.report.write_text(json.dumps(report,indent=2)+'\n');print(report['summary'])
def legacy_replay(a):
    from autoport_overlay_certified import legacy_replay as previous,candidate as overlay_candidate,CASES as OVERLAY_CASES
    rows=previous(a);out=a.work/'legacy-replay';w=a.legacy_root/'hopper-wave18-overlay-fixtures'
    for case in OVERLAY_CASES:
        for target,(_,_,_,ext) in PINS.items():
            d=w/(case+'-'+target);sd=w/(case+'-'+target+'-inputs');base=out/(f'18-{case}-{target}')
            r=overlay_candidate(a,target,d/'analysis.zip',sd/'original.jar',sd/'source.zip',base,True);assert r.returncode==0,(case,target,r.stderr)
            current=base.with_suffix(ext);prior=d/('raw'+ext);assert current.read_bytes()==prior.read_bytes(),(case,target)
            rows.append({'fixture':case,'target':target,'prior_wave':18,'candidate_sha256':sh(current,256),'bytes':current.stat().st_size,'exact_bytes':True})
    return rows
def stock(a):
    build_stock(a);report=json.loads(a.report.read_text())
    for c in report['cases']:
        if c['stock_package_verified']:
            ids=c['actual_uses_ids'];assert [i for i in ids if i.startswith('hook:')]==['hook:client_tick_post']
            target=c['target'];assert ('method:prelude::ClientViewClientHost::'+('set_overlay_message' if target=='sunrise' else 'show_action_bar')) in ids
            assert 'method:KeyMappingsRegistrar::register_key_mapping' in ids and 'method:prelude::NetworkClientHost::chat_line' not in ids
            c['exact_key_overlay_and_post_only_uses_verified']=True
    a.report.write_text(json.dumps(report,indent=2)+'\n')
def main():
    p=argparse.ArgumentParser();p.add_argument('--generator',required=True,type=pathlib.Path);p.add_argument('--cli',required=True,type=pathlib.Path);p.add_argument('--library',required=True,type=pathlib.Path);p.add_argument('--work',required=True,type=pathlib.Path);p.add_argument('--report',required=True,type=pathlib.Path);p.add_argument('--exporter',type=pathlib.Path);p.add_argument('--oracle',type=pathlib.Path);p.add_argument('--old-generator',type=pathlib.Path);p.add_argument('--jdk',type=pathlib.Path);p.add_argument('--api-root',type=pathlib.Path);p.add_argument('--rustc',default='rustc');p.add_argument('--target',choices=PINS);p.add_argument('--stock-tool',type=pathlib.Path);p.add_argument('--case',action='append',choices=CASES,default=[]);p.add_argument('--legacy-root',type=pathlib.Path);a=p.parse_args()
    if a.stock_tool:stock(a)
    else:proof(a)
if __name__=='__main__':main()
