#!/usr/bin/env python3
"""Real default CLI/backend nullable static class baseline, original/JVM/Rust runtime and both SDK source checks."""
import argparse,hashlib,json,os,random,re,subprocess,tempfile
from pathlib import Path
p=argparse.ArgumentParser(description=__doc__)
for k in ('repo','previous','native','original','previous-backend','native-backend','rustc','java','cargo','sdk','cargo-home','target-dir','capture','out'):
    p.add_argument('--'+k,type=Path,required=True)
p.add_argument('--reuse-proof',type=Path)
p.add_argument('--source-proof-only',action='store_true',help='Precheck genuine original emitted Rust vs JDK and both SDKs; does not claim native CLI acceptance.')
a=p.parse_args();root=a.repo.resolve();a.out.mkdir(parents=True,exist_ok=False);reuse=json.load(open(a.reuse_proof)) if a.reuse_proof else None
def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def run(argv,cwd=root,stdin=None,env=None,timeout=180):
    r=subprocess.run([str(x) for x in argv],cwd=cwd,input=stdin,text=True,capture_output=True,env=env,timeout=timeout)
    if r.returncode:raise RuntimeError(str(argv[0])+' '+str(r.returncode)+'\n'+r.stdout[-3000:]+'\n'+r.stderr[-9000:])
    return r
def write(folder,files):
    for n,s in files.items():
        rel=Path(n);assert not rel.is_absolute() and '..' not in rel.parts
        f=folder/rel;f.parent.mkdir(parents=True,exist_ok=True);f.write_text(s)
def source(method):return 'class Demo{'+method+'}'
POS={
 'guarded_return_param':('static String f(String a){if(a==null)return "none";return a;}','nullable_string','string'),
 'nullable_local_return':('static String f(int a){String s=a>1?"b":null;return s;}','int','string'),
 'nullable_local_guard':('static String f(int a){String s=a>1?"b":null;if(s==null)return "none";return s;}','int','string'),
 'nullable_local_nested_ternary':('static String f(int a){String s=a>1?(a>2?"b":null):"a";return s;}','int','string'),
 'nullable_local_declaration':('static String f(int a){String b=null;if(a>1)b="x";return b;}','int','string'),
 'nullable_local_assignment':('static String f(String a){String b=a;b=null;return b;}','string','string'),
 'guard_throw':('static int f(String a){if(a==null)throw new IllegalArgumentException();return a.length();}','nullable_string','int'),
 'nullable_return_nested_ternary':('static String f(int a){return a>1?(a>2?"b":null):"a";}','int','string'),
}
CONTROLS={
 'previous_guard':source('static int f(String a){if(a==null)return 0;return a.length();}'),
 'previous_and':source('static boolean f(String a){return a!=null&&a.isEmpty();}'),
 'previous_simple_ternary':source('static String f(int a){return a>1?"b":null;}'),
 'previous_true_guard':source('static int f(String a){if(a!=null){return a.length();}return 0;}'),
 'previous_else_guard':source('static int f(String a){if(a==null){return 0;}else{return a.length();}}'),
}
NEG={
 'unknown_call':source('static String f(String a){if(a==null)return "none";return unknown(a);}'),
 'instance':source('String f(String a){if(a==null)return "none";return a;}'),
 'mut_nullable_parameter':source('static String f(String a){if(a==null){a="x";}return a;}'),
 'foreign_method':source('static String f(String a){if(a==null)return other(a);return a;}'),
 'field_state':source('static String value; static String f(){if(value==null)return "none";return value;}'),
 'missing_return':source('static String f(String a){if(a==null)return "none";}'),
}
def cli(exe,folder):return json.loads(run([exe,'convert',folder,'--json']).stdout)
def backend(exe,files):return json.loads(run([exe],stdin=json.dumps([{'path':k,'text':v} for k,v in files.items()])).stdout)
rng=random.Random(0x1919)
strings=[None,'','a','b','é','β','💛','a\x00b','\n','\t','"\\','𝄞','中文','\ufeff','\u200b']
alphabet=['a','z','X','é','β','💛','𝄞','中','\x00','\n','\t','"','\\','\u200b',' ']
while len(strings)<320:
    s=''.join(rng.choice(alphabet) for _ in range(rng.randrange(1,16)))
    if s not in strings:strings.append(s)
def inputs(kind):
    if kind=='int':return [-(2**31),*range(-200,201),2**31-1]
    return strings if kind=='nullable_string' else strings[1:]
def rlit(s):
    return '"'+''.join('\\'+c if c in ('"','\\') else '\\u{'+format(ord(c),'x')+'}' if ord(c)<32 or ord(c)>=127 else c for c in s)+'"'
def java_value(s):
    if s is None:return 'null'
    return 'new String(new int[]{'+','.join(str(ord(c)) for c in s)+'},0,'+str(len(s))+')'
def java_trace(text,kind,ret,folder):
    xs=inputs(kind);it='int' if kind=='int' else 'String';arr=','.join(str(n) if kind=='int' else java_value(n) for n in xs)
    enc='enc' if ret=='string' else 'number'
    harness='''import java.nio.charset.StandardCharsets;
import java.util.HexFormat;
class Probe {
 static String enc(String v){return v==null?"none":"some:"+HexFormat.of().formatHex(v.getBytes(StandardCharsets.UTF_8));}
 static String number(int n){return "number:"+n;}
 public static void main(String[] args){
 '''+it+'[] xs={'+arr+'};\n'+'''
 for(int i=0;i<xs.length;i++){
  try{System.out.println(i+":"+'''+enc+'''(Demo.f(xs[i])));}
  catch(RuntimeException e){System.out.println(i+":throw");}
 }
 }}
'''
    write(folder,{'Demo.java':text,'Probe.java':harness});dest=folder/'out';dest.mkdir()
    run([a.java,'-XX:-UsePerfData','-m','jdk.compiler/com.sun.tools.javac.Main','-d',dest,folder/'Demo.java',folder/'Probe.java'])
    return run([a.java,'-XX:-UsePerfData','-cp',dest,'Probe']).stdout.splitlines()
def rust_trace(report,kind,ret,folder):
    assert len(report['classes'])==1 and report['classes'][0][0]=='demo'
    folder.mkdir();(folder/'demo.rs').write_text(report['classes'][0][1])
    xs=inputs(kind)
    if kind=='int':
        init='let xs:Vec<i32>=vec!['+','.join(str(n) for n in xs)+'];'
        arg='v'
    else:
        init='let xs:Vec<Option<String>>=vec!['+','.join('None' if n is None else 'Some('+rlit(n)+'.into())' for n in xs)+'];'
        arg='&v' if kind=='nullable_string' else 'v.as_deref().unwrap()'
    enc='enc' if ret=='string' else 'number'
    rs=folder/'main.rs'
    rs.write_text('''mod demo;
fn enc(v:Option<String>)->String { match v { None=>"none".into(), Some(v)=>format!("some:{}",v.as_bytes().iter().map(|b|format!("{b:02x}")).collect::<Vec<_>>().join("")) } }
fn number(n:i32)->String {format!("number:{n}")}
fn main(){
 std::panic::set_hook(Box::new(|_|{}));
 '''+init+'''
 for (i,v) in xs.into_iter().enumerate(){
 let out=std::panic::catch_unwind(||demo::Demo::f('''+arg+'''));
 match out { Ok(v)=>println!("{i}:{}",'''+enc+'''(v)), Err(_)=>println!("{i}:throw") }
 }
}
''')
    run([a.rustc,'--edition=2024','-C','overflow-checks=yes',rs,'-o',folder/'run'])
    return run([folder/'run']).stdout.splitlines()
binaries={k:sha(getattr(a,k)) for k in (('previous','original','previous_backend') if a.source_proof_only else ('previous','native','original','previous_backend','native_backend'))}
receipt={'scope':'Actual previous/current default CLI and backend, unchanged original release, generated Rust executed against actual JDK Java class inputs. Both real SDK source API dependencies typechecked; standalone pure classes do not call invented game APIs. No gameplay, launcher binary or ABI claim.',
 'binaries_sha256':binaries,'cases':{},'sdk':{},'regression':{},'source_only':a.source_proof_only}
if a.source_proof_only:receipt['scope']='Actual original release expected source vs genuine JDK and both pinned SDK source checks before final native common CLI. No native CLI acceptance claimed. Final native must exactly match original emitted report and execute the compiled native output.'
all_sources={k:source(m) for k,(m,_,_) in POS.items()}
if not a.source_proof_only:all_sources.update({**CONTROLS,**NEG})
for name,text in all_sources.items():
    folder=a.out/name;folder.mkdir();src=folder/'source';write(src,{'Demo.java':text})
    reports={k:cli(getattr(a,k),src) for k in (('previous','original') if a.source_proof_only else ('previous','native','original'))}
    back={k:backend(getattr(a,k+'_backend'),{'Demo.java':text}) for k in (('previous',) if a.source_proof_only else ('previous','native'))}
    old=reports['previous'];o=reports['original']
    if a.source_proof_only:
        assert len(o['classes'])==1 and not old['classes'] and not back['previous']['classes']['files']
        _,kind,ret=POS[name]
        j=java_trace(text,kind,ret,folder/'java');r=rust_trace(o,kind,ret,folder/'original-run')
        assert j==r and len(j)==len(inputs(kind)),(name,j[:8],r[:8])
        row={'source':text,'reports':reports,'backend_reports':back,'runtime_vectors':len(j),'java_original_exact':True,'trace':j}
        receipt['cases'][name]=row
        (folder/'result.json').write_text(json.dumps(row,ensure_ascii=False,indent=2))
        print(name,'genuine original expected source runtime passed',len(j),flush=True)
        continue
    x=reports['native']
    row={'source':text,'reports':reports,'backend_reports':back,'previous_full_exact':old==o,'native_full_exact':x==o}
    if name in POS:
        assert len(o['classes'])==1 and x==o,(name,x,o)
        assert len(old['classes'])==0 and len(back['previous']['classes']['files'])==0,(name,old,back['previous'])
        assert back['native']['classes']['files']==o['classes'] and back['native']['classes']['methods']==1 and back['native']['classes']['left']==0
        _,kind,ret=POS[name]
        if reuse:
            prior=reuse['cases'][name]
            assert prior['source']==text and prior['reports']['original']==o
            j=prior['trace']
            if reuse.get('source_only'):
                assert prior['java_original_exact'] and x==o
                # Compile and execute actual final emitted native code, rather
                # than just labeling original source runtime as native.
                n=rust_trace(x,kind,ret,folder/'native-run')
                assert n==j,(name,n[:8],j[:8])
                row['java_original_trace_reused_native_executed']=True
            else:
                assert prior['reports']['native']==x and prior['java_native_original_exact']
                row['runtime_reused_after_exact_generated_source_comparison']=True
        else:
            j=java_trace(text,kind,ret,folder/'java');n=rust_trace(x,kind,ret,folder/'native-run');r=rust_trace(o,kind,ret,folder/'original-run')
            assert j==n==r,(name,j[:8],n[:8],r[:8])
        assert len(j)==len(inputs(kind))
        row.update({'runtime_vectors':len(j),'java_native_original_exact':True,'trace':j})
    elif name in CONTROLS:
        assert x==old==o and back['native']==back['previous'],(name,x,old,o)
        row['previous_exact_control_preserved']=True
    else:
        assert x==old and back['native']==back['previous'],(name,x,old,back)
        row['previous_guard_preserved']=True
    receipt['cases'][name]=row
    (folder/'result.json').write_text(json.dumps(row,ensure_ascii=False,indent=2))
    print(name,'old/new/original classes',len(old['classes']),len(x['classes']),len(o['classes']),flush=True)
# Save source/runtime checkpoint before heavy SDK checks; exact output may subsequently
# be reused only if the final common executable emits the same entire report.
(a.out/'runtime-checkpoint.json').write_text(json.dumps(receipt,indent=2,ensure_ascii=False)+'\n')
for side in ('horizon','sunrise'):
    folder=a.out/('sdk-'+side);folder.mkdir();src=folder/'src';src.mkdir()
    api=a.sdk/side/'crates'/f'{side}-mod-api';assert (api/'Cargo.toml').is_file()
    lib=['#![allow(dead_code)]','use mod_api as _;']
    for i,name in enumerate(POS):
        code=receipt['cases'][name]['reports']['original' if a.source_proof_only else 'native']['classes'][0][1]
        (src/f'case_{i}.rs').write_text(code);lib.append(f'mod case_{i};')
    (src/'lib.rs').write_text('\n'.join(lib)+'\n')
    (folder/'Cargo.toml').write_text(f'[package]\nname="hopper-nullable-class-{side}-proof"\nversion="0.0.0"\nedition="2024"\n[workspace]\n[dependencies]\nmod_api={{package="{side}-mod-api",path="{api.resolve()}"}}\n')
    if reuse and side in reuse.get('sdk',{}):
        prior=reuse['sdk'][side];assert prior['passed'] and prior['cases']==list(POS) and prior['api_manifest_sha256']==sha(api/'Cargo.toml') and prior['sdk_workspace_sha256']==sha(a.sdk/side/'Cargo.toml')
        receipt['sdk'][side]={**prior,'reused_after_exact_generated_source_comparison':True}
    else:
        env=dict(os.environ,PATH=str(a.cargo.parent)+':'+os.environ.get('PATH',''),CARGO_HOME=str(a.cargo_home),CARGO_TARGET_DIR=str(a.target_dir),CARGO_BUILD_JOBS='1')
        checked=run([a.cargo,'check','--offline'],cwd=folder,env=env,timeout=240)
        receipt['sdk'][side]={'passed':True,'api_manifest_sha256':sha(api/'Cargo.toml'),'sdk_workspace_sha256':sha(a.sdk/side/'Cargo.toml'),'cases':list(POS),'stderr':checked.stderr[-4000:]}
    print(side,'actual SDK passed',flush=True)
(a.out/'runtime-sdk-checkpoint.json').write_text(json.dumps(receipt,indent=2,ensure_ascii=False)+'\n')
if a.source_proof_only:
    assert all(sha(getattr(a,k))==v for k,v in binaries.items())
    (a.out/'results.json').write_text(json.dumps(receipt,ensure_ascii=False,indent=2)+'\n')
    print('genuine original expected source observations',sum(x['runtime_vectors'] for x in receipt['cases'].values()),flush=True)
    raise SystemExit(0)
# Full original class capture regression includes actual CLI and backend.
rows=[json.loads(x) for x in a.capture.read_text().splitlines()];assert len(rows)==69
def methods(rows):return {(n,m) for n,c in rows for m in re.findall(r'\bpub fn ([^\s(<]+)',c)}
reg=[]
with tempfile.TemporaryDirectory(prefix='actual-nullable-class-replay-') as td:
    folder=Path(td)
    for i,files in enumerate(rows):
        content={r['path']:r['text'] for r in files};f=folder/str(i);write(f,content)
        old=cli(a.previous,f);new=cli(a.native,f);ref=cli(a.original,f)
        ob=backend(a.previous_backend,content);nb=backend(a.native_backend,content)
        before=old['classes']==ref['classes'];after=new['classes']==ref['classes']
        bo=ob['classes']['files']==ref['classes'];bn=nb['classes']['files']==ref['classes']
        lost=sorted(methods(old['classes'])-methods(new['classes']));blost=sorted(methods(ob['classes']['files'])-methods(nb['classes']['files']))
        reg.append({'row':i,'input_sha256':hashlib.sha256(json.dumps(files,sort_keys=True).encode()).hexdigest(),'cli_unchanged':old==new,'backend_unchanged':ob==nb,'previous_exact_classes':before,'new_exact_classes':after,'previous_exact_backend_classes':bo,'new_exact_backend_classes':bn,'lost_public_methods':lost,'backend_lost_public_methods':blost})
        assert not lost and not blost and (not before or after) and (not bo or bn),(i,old,new,ref,ob,nb)
receipt['regression']={'capture_sha256':sha(a.capture),'unique_inputs':len(reg),'unchanged_cli':sum(x['cli_unchanged'] for x in reg),'unchanged_backend':sum(x['backend_unchanged'] for x in reg),'lost_public_methods':sum(len(x['lost_public_methods'])+len(x['backend_lost_public_methods']) for x in reg),'rows':reg}
assert all(sha(getattr(a,k))==v for k,v in binaries.items())
if reuse:receipt['prior_proof_sha256']=sha(a.reuse_proof)
(a.out/'results.json').write_text(json.dumps(receipt,ensure_ascii=False,indent=2)+'\n')
print('runtime vectors',sum(x.get('runtime_vectors',0) for x in receipt['cases'].values()),'regressions',receipt['regression']['unchanged_cli'],receipt['regression']['unchanged_backend'],flush=True)
