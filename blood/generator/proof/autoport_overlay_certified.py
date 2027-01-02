#!/usr/bin/env python3
"""Exact official-JDK25 GUI-Hud nonanimated literal actions, original Rust
oracle, actual Blood output and stock SDK. Recording doubles, not gameplay."""
import argparse,hashlib,json,os,pathlib,subprocess,zipfile
from autoport_stride_certified import PINS,ROOT,CLASS,SOURCE_PATH,MIT,archive,read_zip,sh,run,ok,replace_method
from autoport_ordered_certified import javac,verified_cp,write_sources,modern_stubs,stock as build_stock
from autoport_certified import replace_once
URL='https://modrinth.com/mod/autoport-overlay';REPO='https://github.com/example/autoport-overlay'
CASES={
 'overlay-one':[(True,'HUD status')],
 'overlay-replacement-max':[(True,f'previous {i}') for i in range(14)]+[(True,'x'*256),(True,'')],
 'mixed-order':[(False,'chat before'),(True,'first overlay'),(False,'chat middle'),(True,'second overlay'),(False,'chat after')],
}
LABELS={False:'strict_fabric_guarded_nonanimated_literal_overlay_v1',True:'strict_fabric_guarded_nonanimated_overlay_and_literal_chat_v1'}
PRESENCE=[False,True,True,False,True,False]
RUNNER='''package probe;
import demo.Main;
import net.minecraft.client.Minecraft;
import net.minecraft.client.player.LocalPlayer;
import net.fabricmc.fabric.api.client.event.lifecycle.v1.ClientTickEvents;
public final class Runner {
    public static void main(String[] args) {
        new Main().onInitializeClient();
        System.out.println("registrations:"+ClientTickEvents.count());
        Minecraft c=new Minecraft();
        boolean[] present={false,true,true,false,true,false};
        for(int i=0;i<present.length;i++){
            c.player=present[i]?new LocalPlayer():null;
            System.out.println("tick:"+i+":"+present[i]);
            ClientTickEvents.fire(c);
            System.out.println("slot:"+c.gui.hud.slot);
        }
    }
}'''
def source(effects):
    return '''package demo;
import net.fabricmc.api.ClientModInitializer;
import net.fabricmc.fabric.api.client.event.lifecycle.v1.ClientTickEvents;
import net.minecraft.network.chat.Component;
public final class Main implements ClientModInitializer {
    @Override public void onInitializeClient() {
        ClientTickEvents.END_CLIENT_TICK.register(client -> {
            if (client.player == null) return;
'''+''.join(f'            client.gui.hud.setOverlayMessage(Component.literal("{m}"), false);\n' if action else f'            client.player.sendSystemMessage(Component.literal("{m}"));\n' for action,m in effects)+'''        });
    }
}
'''
def stubs():
    return modern_stubs() | {
      'src/net/minecraft/client/Minecraft.java':'''package net.minecraft.client;
import net.minecraft.client.player.LocalPlayer;
import net.minecraft.client.gui.Gui;
public final class Minecraft { public LocalPlayer player; public final Gui gui=new Gui(); }
''',
      'src/net/minecraft/client/gui/Gui.java':'''package net.minecraft.client.gui;
public final class Gui {public final Hud hud=new Hud();}
''',
      'src/net/minecraft/client/gui/Hud.java':'''package net.minecraft.client.gui;
import net.minecraft.network.chat.Component;
public final class Hud {
   public String slot="<none>";
   public void setOverlayMessage(Component message,boolean animateColor){
      if(animateColor)throw new IllegalArgumentException("only false");
      slot=message.getString();System.out.println("overlay:"+slot+":"+animateColor);
   }
}
''',
      'src/probe/Runner.java':RUNNER
    }
def expected_trace(effects):
    trace=['registrations:1'];slot='<none>'
    for i,p in enumerate(PRESENCE):
        trace.append(f'tick:{i}:{str(p).lower()}')
        if p:
            for action,m in effects:
                if action:slot=m;trace.append('overlay:'+m+':false')
                else:trace.append('message:'+m)
        trace.append('slot:'+slot)
    return trace
def fixture(a,target,case):
    effects=CASES[case];game=PINS[target][0];d=a.work/(case+'-'+target+'-inputs');d.mkdir();text=source(effects);java=a.jdk/'bin/java';files=write_sources(d,{SOURCE_PATH:text});classes=d/'official-classes';classes.mkdir();cp=verified_cp(a.api_root,game)
    warnings=javac(java,files,classes,cp);assert [p.relative_to(classes).as_posix() for p in classes.rglob('*.class')]==[CLASS];cb=(classes/CLASS).read_bytes();assert int.from_bytes(cb[6:8],'big')==69
    meta=json.dumps({'schemaVersion':1,'id':'autoport_overlay','version':'1.0.0','name':'Synthetic nonanimated HUD overlay fixture','description':'Authored JDK25 fixture compiled against exact official API classpath; recording runtime doubles only.','authors':['Hopper QA'],'environment':'client','license':'MIT','entrypoints':{'client':['demo.Main']},'depends':{'fabricloader':'>=0.20.1','minecraft':'>=26.3','fabric-api':'*'}},separators=(',',':')).encode();jar=d/'original.jar';src=d/'source.zip'
    archive(jar,{'fabric.mod.json':meta,'LICENSE':MIT.encode(),CLASS:cb,'META-INF/MANIFEST.MF':b'Manifest-Version: 1.0\r\n\r\n'});archive(src,{ROOT+'/LICENSE':MIT.encode(),ROOT+'/'+SOURCE_PATH:text.encode(),ROOT+'/src/main/resources/fabric.mod.json':meta})
    stub_dir=d/'recording-classes';stub_dir.mkdir();sw=javac(java,write_sources(d/'recording-inputs',stubs()),stub_dir,[jar]);assert not (stub_dir/'demo').exists()
    trace=ok([java,'-cp',os.pathsep.join(map(str,[jar,stub_dir])),'probe.Runner']).stdout.splitlines()
    assert trace==expected_trace(effects);assert (classes/CLASS).read_bytes()==read_zip(jar)[CLASS]==cb
    m={'target':target,'game':game,'fixture':case,'effects':[{'overlay':action,'literal':m} for action,m in effects],'official_classpath':[(p.name,sh(p,256)) for p in cp],'class_sha512':hashlib.sha512(cb).hexdigest(),'source_text_sha512':hashlib.sha512(text.encode()).hexdigest(),'jar_sha512':sh(jar),'source_sha512':sh(src),'class_major':69,'java_version':subprocess.check_output([java,'-version'],stderr=subprocess.STDOUT,text=True).strip(),'javac_warnings':warnings,'stub_warnings':sw,'runtime_recording_doubles_only':True}
    return jar,src,text,trace,m
def export(a,d,target,jar,src):
    game,date,_,_=PINS[target];d.mkdir(mode=0o700)
    cap={'schema':1,'modrinth_url':URL,'project':{'id':'OverlayFixture1','project_type':'mod','slug':'autoport-overlay','title':'Synthetic nonanimated HUD overlay fixture','license':{'id':'MIT'},'source_url':REPO,'loaders':['fabric'],'game_versions':[game]},'version':{'id':'OverlayRelease1','project_id':'OverlayFixture1','version_number':'1.0.0','loaders':['fabric'],'game_versions':[game],'files':[{'filename':'overlay.jar','url':'https://cdn.modrinth.com/data/OverlayFixture1/overlay.jar','size':jar.stat().st_size,'hashes':{'sha512':sh(jar)},'primary':True}]},'source':{'repo':REPO,'ref':{'name':'v1.0.0','tag':True},'license':'MIT'}}
    capture=d/'capture.json';capture.write_text(json.dumps(cap,separators=(',',':')));q=ok([a.exporter,'--export-local',d,'analysis.zip',a.library,jar,sh(jar),src,sh(src),capture,sh(capture),target,date,game]);summary=json.loads(q.stdout);assert summary['basis']=='trusted_local_static_check' and not summary['remote_lookup'] and summary['source_files']==1;return d/'analysis.zip',capture
def candidate(a,target,analysis,jar,src,base,front=False,producer=None):
    exe=a.cli if front else (producer or a.generator);return run([exe,'autoport-source',target,analysis,jar,sh(jar),URL,src,sh(src),REPO,base],os.environ|{'HOPPER_BLOOD_GENERATOR_BIN':str(a.generator.resolve())})
def rust_trace(a,d,code):
    body=code.split('ClientTickPostEvent) {\n',1)[1].rsplit('    }\n}\n',1)[0]
    shim='''
struct Text; impl Text { fn literal(s:&'static str)->&'static str{s} }
struct Host{present:bool,slot:&'static str}
#[allow(dead_code)] impl Host{
 fn local_player(&self)->Option<()> {self.present.then_some(())}
 fn show_action_bar(&mut self,s:&'static str)->Result<(),()>{self.set_overlay_message(s,false)}
 fn set_overlay_message(&mut self,s:&'static str,animate:bool)->Result<(),()>{assert!(!animate);self.slot=s;println!("overlay:{s}:{animate}");Ok(())}
 fn chat_line(&mut self,s:&'static str)->Result<(),()>{println!("message:{s}");Ok(())}
}
fn tick(host:&mut Host){
'''+body+'}\nfn main(){let mut host=Host{present:false,slot:"<none>"};println!("registrations:1");let present=[false,true,true,false,true,false];for i in 0..present.len(){host.present=present[i];println!("tick:{i}:{}",host.present);tick(&mut host);println!("slot:{}",host.slot);}}\n'
    p=d/'trace.rs';p.write_text(shim);bin=d/'trace';ok([a.rustc,'--edition=2024',p,'-o',bin]);return body,ok([bin]).stdout.splitlines()
def stock_guards(a,target,d,raw):
    _,_,_,ext=PINS[target];rows=[];original=read_zip(raw);code=original['src/lib.rs'];cert=json.loads(original['NOTICE-AUTOPORT.json']);marker=d/'compiler-called';tool=d/('cargo-'+target+'-mod')
    tool.write_text('#!/usr/bin/env python3\nimport pathlib\npathlib.Path('+repr(str(marker))+').write_text("called")\nraise SystemExit(77)\n');tool.chmod(0o700)
    def changed(old,new):
        assert old in code;return original|{'src/lib.rs':code.replace(old,new)}
    def recert(**kwargs):return original|{'NOTICE-AUTOPORT.json':json.dumps(cert|kwargs).encode()}
    wrong_call=(b'set_overlay_message',b'show_action_bar') if target=='sunrise' else (b'show_action_bar',b'set_overlay_message')
    mutants=[('wrong-profile-label',recert(certification=LABELS[True])),('wrong-chat-label',recert(certification='strict_fabric_guarded_literal_chat_v1')),('wrong-target-call',changed(*wrong_call)),('call-expression-injection',changed(b'Text::literal("HUD status")',b'Text::literal("HUD status").clone()')),('extra-action',changed(b'        let _ = host.',b'        let _ = host.chat_line(Text::literal("extra"));\n        let _ = host.')),('wrong-guard',changed(b'is_none()',b'is_some()')),('wrong-phase',changed(b'ClientTickPostEvent',b'ClientTickPreEvent')),('wrong-count',recert(converter_statements=4,converter_converted=4)),('wrong-owner',recert(source_class='demo.Other')),('cargo-build-script',original|{'Cargo.toml':original['Cargo.toml'].replace(b'build = false',b'build = true')})]
    if target=='sunrise':mutants.append(('animated-true',changed(b', false);',b', true);')))
    for name,files in mutants:
        bad=d/(name+ext);archive(bad,files);final=d/(name+'-result');r=run([a.cli,'autoport-build',target,bad,sh(bad,256),final,'--stock-tool',tool,sh(tool,256)])
        assert r.returncode!=0 and not marker.exists() and not final.with_suffix(ext).exists(),(target,name,r.stdout,r.stderr)
        rows.append({'target':target,'case':name,'compiler_invoked':False,'no_output':True,'diagnostic':r.stderr.strip()})
    return rows
def proof(a):
    a.work.mkdir();report={'scope':'Actual JDK25 both receipt-verified game classpaths, entire original authored Java/JVM and generated Blood Rust source, original Rust reference exact raw effect and authenticated target-specific action API adaptation. Recording only; no live game/publication.','positive':[],'negative':[],'stock_precompiler_refusals':[]}
    for target,(_,_,pin,ext) in PINS.items():
        for case,effects in CASES.items():
            jar,src,text,jvm,meta=fixture(a,target,case);d=a.work/(case+'-'+target);analysis,cap=export(a,d,target,jar,src);raw=d/'raw';r=candidate(a,target,analysis,jar,src,raw);assert r.returncode==0,(target,case,r.stdout,r.stderr);front=d/'front';r=candidate(a,target,analysis,jar,src,front,True);assert r.returncode==0,(target,case,r.stdout,r.stderr);x=raw.with_suffix(ext);y=front.with_suffix(ext);assert x.read_bytes()==y.read_bytes()
            m=read_zip(x);cert=json.loads(m['NOTICE-AUTOPORT.json']);code=m['src/lib.rs'].decode();mixed=any(not a for a,_ in effects);count=len(effects)+2;assert cert['certification']==LABELS[mixed] and cert['complete'] and cert['source_bytecode_verified'] and not cert['sdk_compilation_verified'] and cert['sdk']==pin and cert['converter_kept']==0 and not cert['missing'] and cert['converter_statements']==cert['converter_converted']==count and cert['source_files']==[SOURCE_PATH];assert cert['original_jar_sha512']==sh(jar) and cert['source_archive_sha512']==sh(src) and len(m)==9 and m['LICENSE']==m['NOTICE-Source-MIT.txt']==MIT.encode() and sh(cap) in m['NOTICE-Port.txt'].decode()
            ref=json.loads(subprocess.run([a.oracle],input=json.dumps([{'path':SOURCE_PATH,'text':text}]),text=True,capture_output=True,check=True).stdout);assert ref['converted']==ref['statements']==count and ref['kept']==0
            body,trace=rust_trace(a,d,code);expected=ref['hooks']['client_tick_post'][0]['lines'];raw_expected=['if host.local_player().is_none() {','    return;','}']+[('let _ = host.show_action_bar(Text::literal("'+m+'"));') if action else ('let _ = host.chat_line(Text::literal("'+m+'"));') for action,m in effects];assert expected==raw_expected
            if target=='sunrise':expected=[line.replace('show_action_bar(', 'set_overlay_message(').replace('"));','"), false);') if 'show_action_bar(' in line else line for line in expected]
            assert [line[8:] for line in body.splitlines()]==expected and trace==jvm==expected_trace(effects),(target,case,trace,jvm,expected)
            again=candidate(a,target,analysis,jar,src,front,True);assert again.returncode!=0 and x.read_bytes()==y.read_bytes()
            old=d/'old';rr=candidate(a,target,analysis,jar,src,old,producer=a.old_generator);assert rr.returncode!=0 and not old.with_suffix(ext).exists(),(case,target,rr.stdout,rr.stderr)
            with zipfile.ZipFile(analysis) as z:
                checked=json.loads(z.read('report.json'))['checked']['report'];scan=checked['scan'];mapped=scan['mapped'] if target=='horizon' else checked['sunrise']['mapped'];assert len(mapped)==(9 if mixed else 8) and not any(scan[k] for k in ('unknown','unknown_mixins','bundled'));meta['exact_target_scan_rows']=[{'entry':m['entry'],'status':m['status']} for m in mapped]
            report['positive'].append(meta|{'capture_sha512':sh(cap),'candidate_sha256':sh(x,256),'candidate_bytes':x.stat().st_size,'certificate':cert['certification'],'original_rust_raw_exact':True,'target_specific_nonanimated_adaptation_exact':True,'native_frontend_and_generator_bytes_equal':True,'prior_producer_refused':True,'trace':trace,'recording_trace_events':len(trace),'no_overwrite':True,'stock_verified':False})
            if case!='overlay-one':continue
            guards=[
              ('source-animated',lambda b:b.replace(b', false)',b', true)'),None),
              ('source-computed-flag',lambda b:b.replace(b', false)',b', !true)'),None),
              ('source-wrong-receiver',lambda b:b.replace(b'client.gui.hud',b'client.gui'),None),
              ('source-wrong-action',lambda b:b.replace(b'client.gui.hud.setOverlayMessage(Component.literal("HUD status"), false)',b'client.player.sendSystemMessage(Component.literal("HUD status"))'),None),
              ('source-wrong-phase',lambda b:b.replace(b'END_CLIENT_TICK',b'START_CLIENT_TICK'),None),
              ('source-guard',lambda b:b.replace(b'== null',b'!= null'),None),
              ('source-extra-effect',lambda b:b.replace(b'if (client.player == null) return;',b'if (client.player == null) return; System.out.println("extra");'),None),
              ('jvm-overlay-literal',None,lambda b:replace_once(b,b'HUD status',b'HUD wrong!')),
              ('jvm-animated',None,lambda b:replace_method(b,'lambda$onInitializeClient$0',b'\x03\xb6',b'\x04\xb6')),
              ('jvm-guard',None,lambda b:replace_method(b,'lambda$onInitializeClient$0',b'\xc7\x00\x04\xb1',b'\xc6\x00\x04\xb1'))]
            for name,smut,jmut in guards:
                g=d/name;g.mkdir();j=jar;s=src
                if smut:v=read_zip(src);v[ROOT+'/'+SOURCE_PATH]=smut(v[ROOT+'/'+SOURCE_PATH]);s=g/'source.zip';archive(s,v)
                if jmut:v=read_zip(jar);v[CLASS]=jmut(v[CLASS]);j=g/'original.jar';archive(j,v)
                ex,_=export(a,g/'analysis',target,j,s);base=g/'refused';r=candidate(a,target,ex,j,s,base,True);assert r.returncode!=0 and not base.with_suffix(ext).exists(),(name,target,r.stdout,r.stderr)
                report['negative'].append({'target':target,'case':name,'diagnostic':r.stderr[-600:].strip(),'no_output':True})
            # Actually compile matching animated/computed source and class
            # together against the official pin. This is separate from the
            # one-sided source or executable mutation controls above.
            for name,flag in [('actual-animated-source-and-jvm','true'),('actual-computed-source-and-jvm','!true')]:
                g=d/name;g.mkdir();changed=text.replace(', false)',', '+flag+')');java=a.jdk/'bin/java';classes=g/'classes';classes.mkdir()
                javac(java,write_sources(g,{SOURCE_PATH:changed}),classes,verified_cp(a.api_root,PINS[target][0]))
                v=read_zip(jar);v[CLASS]=(classes/CLASS).read_bytes();j=g/'original.jar';archive(j,v)
                v=read_zip(src);v[ROOT+'/'+SOURCE_PATH]=changed.encode();ss=g/'source.zip';archive(ss,v)
                ex,_=export(a,g/'analysis',target,j,ss);base=g/'refused';r=candidate(a,target,ex,j,ss,base,True)
                assert r.returncode!=0 and not base.with_suffix(ext).exists(),(name,target,r.stdout,r.stderr)
                report['negative'].append({'target':target,'case':name,'compiled_official_classpath':True,'jar_sha512':sh(j),'source_sha512':sh(ss),'diagnostic':r.stderr[-600:].strip(),'no_output':True})
            g=d/'stock-guards';g.mkdir();report['stock_precompiler_refusals'].extend(stock_guards(a,target,g,x))
    report['summary']={'raw_candidates':len(report['positive']),'prior_producer_refusals':len(report['positive']),'source_jvm_refusals':len(report['negative']),'stock_precompiler_refusals':len(report['stock_precompiler_refusals']),'trace_events':sum(r['recording_trace_events'] for r in report['positive']),'stock_packages':0}
    if a.legacy_root:
        report['legacy_candidate_regression']=legacy_replay(a)
        report['summary']['legacy_candidate_exact']=len(report['legacy_candidate_regression'])
    a.report.write_text(json.dumps(report,indent=2)+'\n');print(report['summary'])
def legacy_replay(a):
    from autoport_dual_key_certified import legacy_replay as previous,candidate as dual_candidate,CASES as DUAL_CASES
    rows=previous(a);out=a.work/'legacy-replay';w=a.legacy_root/'hopper-wave17-dual-fixtures'
    for case in DUAL_CASES:
        for target,(_,_,_,ext) in PINS.items():
            d=w/(case+'-'+target);sd=w/(case+'-'+target+'-inputs');base=out/(f'17-{case}-{target}')
            r=dual_candidate(a,target,d/'analysis.zip',sd/'original.jar',sd/'source.zip',base,True);assert r.returncode==0,(case,target,r.stderr)
            current=base.with_suffix(ext);prior=d/('raw'+ext);assert current.read_bytes()==prior.read_bytes(),(case,target)
            rows.append({'fixture':case,'target':target,'prior_wave':17,'candidate_sha256':sh(current,256),'bytes':current.stat().st_size,'exact_bytes':True})
    return rows
def stock(a):
    build_stock(a);report=json.loads(a.report.read_text())
    for c in report['cases']:
        if c['stock_package_verified']:
            ids=c['actual_uses_ids'];assert [i for i in ids if i.startswith('hook:')]==['hook:client_tick_post']
            target=c['target'];assert ('method:prelude::ClientViewClientHost::'+('set_overlay_message' if target=='sunrise' else 'show_action_bar')) in ids
            assert ('method:prelude::NetworkClientHost::chat_line' in ids)==(c['fixture']=='mixed-order')
            c['exact_overlay_and_post_only_uses_verified']=True
    a.report.write_text(json.dumps(report,indent=2)+'\n')
def main():
    p=argparse.ArgumentParser();p.add_argument('--generator',required=True,type=pathlib.Path);p.add_argument('--cli',required=True,type=pathlib.Path);p.add_argument('--library',required=True,type=pathlib.Path);p.add_argument('--work',required=True,type=pathlib.Path);p.add_argument('--report',required=True,type=pathlib.Path);p.add_argument('--exporter',type=pathlib.Path);p.add_argument('--oracle',type=pathlib.Path);p.add_argument('--old-generator',type=pathlib.Path);p.add_argument('--jdk',type=pathlib.Path);p.add_argument('--api-root',type=pathlib.Path);p.add_argument('--rustc',default='rustc');p.add_argument('--target',choices=PINS);p.add_argument('--stock-tool',type=pathlib.Path);p.add_argument('--case',action='append',choices=CASES,default=[]);p.add_argument('--legacy-root',type=pathlib.Path);a=p.parse_args()
    if a.stock_tool:stock(a)
    else:proof(a)
if __name__=='__main__':main()
