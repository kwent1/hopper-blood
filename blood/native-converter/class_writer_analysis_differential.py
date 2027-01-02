#!/usr/bin/env python3
"""Real original and previous/new production CLI, JVM/Rust class+hook traces, and dual SDK checks."""
import argparse,hashlib,json,os,re,subprocess,tempfile
from pathlib import Path
p=argparse.ArgumentParser(description=__doc__)
for k in ('repo','previous','native','original','rustc','java','cargo','sdk','cargo-home','target-dir','capture','out'):
    p.add_argument('--'+k,type=Path,required=True)
p.add_argument('--reuse-proof',type=Path)
a=p.parse_args();a.out.mkdir(parents=True,exist_ok=False);root=a.repo.resolve()
reuse=json.load(open(a.reuse_proof)) if a.reuse_proof else None
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def run(argv,cwd=root,env=None,timeout=150):
    r=subprocess.run([str(x) for x in argv],cwd=cwd,text=True,capture_output=True,env=env,timeout=timeout)
    if r.returncode:raise RuntimeError(str(argv[0])+' '+str(r.returncode)+'\n'+r.stdout[-3000:]+'\n'+r.stderr[-9000:])
    return r
def write(folder,files):
    for n,s in files.items():
        rel=Path(n);assert not rel.is_absolute() and '..' not in rel.parts
        p=folder/rel;p.parent.mkdir(parents=True,exist_ok=True);p.write_text(s)
FABRIC='import net.fabricmc.api.ClientModInitializer; import net.fabricmc.fabric.api.client.event.lifecycle.v1.ClientTickEvents;'
BODY='Point p = new Point(4); int n = p.twice(4); if (n > p.x && client.isPaused()) { p = new Point(n); }'
def source(method,body=BODY,field='final int x',ctor='this.x=x;'):
    return FABRIC+' class Main implements ClientModInitializer { static class Point { '+field+'; Point(int x){'+ctor+'} '+method+' } public void onInitializeClient(){ClientTickEvents.END_CLIENT_TICK.register(client->{'+body+'});} }'
POS={
 'control_renamed_parameter':source('int twice(int y){ y=y+1; return y*2; }'),
 'assigned_parameter_shadow':source('int twice(int x){ x=x+1; return x*2; }'),
 'assigned_local_shadow':source('int twice(int y){ int x=y+1; x=x+1; return x*2; }'),
 'explicit_receiver_read_shadow':source('int twice(int x){ x=x+1; return this.x+x; }'),
}
NEG={
 'actual_receiver_mutation':source('int twice(int x){ this.x+=x;return this.x; }',field='int x'),
 'aliased_instance':source('int twice(int x){x=x+1;return x*2;}','Point p=new Point(4);Point q=p;int n=q.twice(4);'),
 'unknown_call':source('int twice(int x){x=x+1;return x*2;}','Point p=new Point(4);other.run(p);int n=p.twice(4);'),
 'unverified_constructor':source('int twice(int x){x=x+1;return x*2;}',ctor='this.x=other(x);'),
}
def report(exe,folder):
    return json.loads(run([exe,'convert',folder,'--json']).stdout)
def hook(report,side='horizon'):
    blocks=report.get('sunrise',{}).get('client_tick_post') if side=='sunrise' else None
    if blocks is None:blocks=report['hooks']['client_tick_post']
    assert len(blocks)==1
    return '\n'.join(blocks[0]['lines'])
def modules(r,folder):
    cls=folder/'classes';cls.mkdir(parents=True,exist_ok=True)
    mods=[]
    for n,code in r['classes']:
        assert re.fullmatch(r'[A-Za-z_][A-Za-z_0-9]*',n);(cls/(n+'.rs')).write_text(code);mods.append('pub mod '+n+';')
    return 'mod classes{'+''.join(mods)+'}\n'
def rust_trace(r,folder):
    folder.mkdir();prefix=modules(r,folder)
    assert len(r['classes'])==1 and r['classes'][0][0]=='main'
    body=hook(r);f=folder/'main.rs'
    f.write_text(prefix+r'''
use std::cell::Cell;
struct Host{paused:bool,calls:Cell<i32>}
impl Host{fn is_paused(&self)->bool{self.calls.set(self.calls.get()+1);self.paused}}
fn tick(host:&Host){
'''+body+r'''
}
fn main(){
 for n in -200..=200{
  let p=classes::main::Point::new(4);
  println!("point:{}:{}:{}",n,p.twice(n),p.x);
 }
 for paused in [false,true]{
  let host=Host{paused,calls:Cell::new(0)};tick(&host);
  println!("tick:{}:{}",paused,host.calls.get());
 }
}
''')
    run([a.rustc,'--edition=2024','-C','overflow-checks=yes',f,'-o',folder/'run'])
    return run([folder/'run']).stdout.splitlines()
STUBS={
 'net/fabricmc/api/ClientModInitializer.java':'package net.fabricmc.api;public interface ClientModInitializer{void onInitializeClient();}',
 'net/fabricmc/fabric/api/client/event/lifecycle/v1/ClientTickEvents.java':'''package net.fabricmc.fabric.api.client.event.lifecycle.v1;
import java.util.function.Consumer;
public class ClientTickEvents {
 public static class Client {public final boolean paused; public int calls; public Client(boolean paused){this.paused=paused;} public boolean isPaused(){calls++;return paused;}}
 public static class Event {private Consumer<Client> callback; public void register(Consumer<Client> c){if(callback!=null)throw new IllegalStateException();callback=c;}public void fire(Client c){callback.accept(c);}}
 public static final Event END_CLIENT_TICK=new Event();
}''',
 'Probe.java':'''import net.fabricmc.fabric.api.client.event.lifecycle.v1.ClientTickEvents;
public class Probe { public static void main(String[] args){
 for(int n=-200;n<=200;n++){var p=new Main.Point(4);System.out.println("point:"+n+":"+p.twice(n)+":"+p.x);}
 new Main().onInitializeClient();for(boolean paused:new boolean[]{false,true}){var c=new ClientTickEvents.Client(paused);ClientTickEvents.END_CLIENT_TICK.fire(c);System.out.println("tick:"+paused+":"+c.calls);}
}}''',
}
def java_trace(source,folder):
    files={**STUBS,'Main.java':source};write(folder,files);dst=folder/'out';dst.mkdir()
    run([a.java,'-XX:-UsePerfData','-m','jdk.compiler/com.sun.tools.javac.Main','-d',dst,*[folder/n for n in files]])
    return run([a.java,'-XX:-UsePerfData','-cp',dst,'Probe']).stdout.splitlines()
results={'scope':'Actual previous/native/original default CLI reports, generated Rust class and callback lines executed against genuine JDK Java inputs on deterministic minimal Fabric host, official pinned SDK source typechecks. No gameplay/loader ABI claim.',
 'binaries_sha256':{k:sha(getattr(a,k)) for k in ('previous','native','original')},'cases':{},'sdk':{},'regression':{}}
for name,text in {**POS,**NEG}.items():
    d=a.out/name;d.mkdir();folder=d/'source';write(folder,{'Main.java':text})
    reports={k:report(getattr(a,k),folder) for k in ('previous','native','original')}
    for k,r in reports.items():(d/(k+'.json')).write_text(json.dumps(r,indent=2))
    x=reports['native'];o=reports['original'];prev=reports['previous']
    row={'source':text,'reports':reports,'previous_full_exact':prev==o,'native_full_exact':x==o}
    if name in POS:
        assert x==o,(name,x,o)
        assert x['converted']==x['statements']==4 and len(x['classes'])==1 and 'pub fn twice(&self,' in x['classes'][0][1]
        if name=='control_renamed_parameter':assert prev==x
        else:assert prev['converted']==0 and not prev['classes'],(name,prev)
        if reuse:
            prior=reuse['cases'][name]
            assert prior['source']==text and prior['reports']['native']==x and prior['reports']['original']==o and prior['java_native_original_exact']
            j=prior['trace']
            row['runtime_reused_after_exact_generated_source_comparison']=True
        else:
            j=java_trace(text,d/'java');rust=rust_trace(x,d/'native-run');original=rust_trace(o,d/'original-run')
            assert j==rust==original,(name,j[:5],rust[:5],original[:5])
        assert len(j)==403
        row.update({'runtime_vectors':len(j),'java_native_original_exact':True,'trace':j})
    else:
        assert x==prev and x['converted']==0 and not x['classes'],(name,x,prev)
        row['previous_guard_exact']=True
    results['cases'][name]=row
    print(name,'new/old/original',x['converted'],prev['converted'],o['converted'],flush=True)
# Typecheck actual emitted class modules and actual per-target hook text with both real SDK APIs.
for side in ('horizon','sunrise'):
    folder=a.out/('sdk-'+side);folder.mkdir()
    api=a.sdk/side/'crates'/f'{side}-mod-api';assert (api/'Cargo.toml').is_file()
    src=folder/'src';src.mkdir();lib=[]
    for i,name in enumerate(POS):
        r=results['cases'][name]['reports']['native']
        mod=src/f'case_{i}';mod.mkdir();decl=modules(r,mod)
        (mod/'mod.rs').write_text(decl+'pub fn tick(host:&mut dyn mod_api::ClientHost){\n'+hook(r,side)+'\n}\n')
        lib.append(f'mod case_{i};')
    (src/'lib.rs').write_text('#![allow(dead_code,unused_variables,unused_assignments)]\n'+'\n'.join(lib))
    (folder/'Cargo.toml').write_text(f'[package]\nname="hopper-class-analysis-{side}-proof"\nversion="0.0.0"\nedition="2024"\n[workspace]\n[dependencies]\nmod_api={{package="{side}-mod-api",path="{api.resolve()}"}}\n')
    env=dict(os.environ,PATH=str(a.cargo.parent)+':'+os.environ.get('PATH',''),CARGO_HOME=str(a.cargo_home),CARGO_TARGET_DIR=str(a.target_dir),CARGO_BUILD_JOBS='1')
    if reuse and side in reuse.get('sdk',{}):
        prior=reuse['sdk'][side]
        assert prior['passed'] and prior['cases']==list(POS) and prior['api_manifest_sha256']==sha(api/'Cargo.toml') and prior['sdk_workspace_sha256']==sha(a.sdk/side/'Cargo.toml')
        # The entire original and actual native generated report has already
        # been compared byte-for-byte above. SDK source wrappers are regenerated
        # identically by this script from those reports.
        results['sdk'][side]={**prior,'reused_after_exact_generated_source_comparison':True}
    else:
        checked=run([a.cargo,'check','--offline'],cwd=folder,env=env,timeout=360)
        results['sdk'][side]={'passed':True,'api_manifest_sha256':sha(api/'Cargo.toml'),'sdk_workspace_sha256':sha(a.sdk/side/'Cargo.toml'),'cases':list(POS),'stdout':checked.stdout,'stderr':checked.stderr[-3000:]}
    print(side,'SDK check passed',flush=True)
# Replay the exact 69 captured original classes through actual full CLIs; retain previous exact bytes and public methods.
rows=[json.loads(x) for x in a.capture.read_text().splitlines()];assert len(rows)==69
def methods(r):return {(n,m) for n,c in r.get('classes',[]) for m in re.findall(r'\bpub fn ([^\s(<]+)',c)}
reg=[]
with tempfile.TemporaryDirectory(prefix='actual-class-analysis-replay-') as td:
    folder=Path(td)
    for i,files in enumerate(rows):
        f=folder/str(i);write(f,{r['path']:r['text'] for r in files})
        prev=report(a.previous,f);native=report(a.native,f);original=report(a.original,f)
        before=prev['classes']==original['classes'];after=native['classes']==original['classes']
        lost=sorted(methods(prev)-methods(native))
        reg.append({'row':i,'input_sha256':hashlib.sha256(json.dumps(files,sort_keys=True).encode()).hexdigest(),'full_report_unchanged':native==prev,'classes_unchanged':native['classes']==prev['classes'],'previous_exact_classes':before,'new_exact_classes':after,'lost_public_methods':lost})
        assert not lost and (not before or after),(i,prev,native,original)
results['regression']={'capture_sha256':sha(a.capture),'unique_inputs':len(reg),'unchanged_reports':sum(r['full_report_unchanged'] for r in reg),'unchanged_classes':sum(r['classes_unchanged'] for r in reg),'lost_public_methods':sum(len(r['lost_public_methods']) for r in reg),'previous_exact_classes':sum(r['previous_exact_classes'] for r in reg),'new_exact_classes':sum(r['new_exact_classes'] for r in reg),'rows':reg}
assert all(sha(getattr(a,k))==v for k,v in results['binaries_sha256'].items())
if reuse:results['prior_proof_sha256']=sha(a.reuse_proof)
(a.out/'results.json').write_text(json.dumps(results,ensure_ascii=False,indent=2)+'\n')
print('runtime observations',sum(r.get('runtime_vectors',0) for r in results['cases'].values()),'regression',results['regression']['unchanged_reports'],flush=True)
