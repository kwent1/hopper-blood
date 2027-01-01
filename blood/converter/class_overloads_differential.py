#!/usr/bin/env python3
"""Actual original scalar overload capture, typed dispatch and unavailable siblings."""
import argparse
import hashlib
import json
import pathlib
import re
import tempfile
from classes_nested_projection_differential import native, original, run, make_files
P=pathlib.Path
RAW='package demo; class Demo { static int g(int a) { return a + 1; } static int g(float a) { return 2 * 2; } static int f(int a) { return '+'g('*60+'a'+')'*60+'; } }'
VALID='''package demo;class Demo{
 static int g(int n){return n+1;}
 static int g(float n){return (int)(n*2)+4;}
 static int g(long n,int k){return (int)n+k;}
 static int f(int n,float k){return g(n)+g(k);}
 static int nested(int n){return g(g(n));}
 static int arity(int n){return g(n,2);}
 static int safe(int n){return n+3;}
}'''
INSTANCE='''package demo;final class Demo{
 private final int bias;Demo(int bias){this.bias=bias;}
 int g(int n){return bias+n;}int g(float n){return bias+(int)n;}
 int f(int n,float k){return g(n)+g(k);}int get(){return bias+1;}
}'''
CROSS={
 'ops/Ops.java':'package ops;public class Ops{public static int g(int n){return n+1;}public static int g(float n){return (int)n+4;}}',
 'witness/Use.java':'package witness;import ops.Ops;public class Use{public static int f(int n,float k){return Ops.g(n)+Ops.g(k);}public static int safe(int n){return n+3;}}',
}
FAILED='''package demo;class Demo{
 static int g(int n){return n+1;}static int g(float n){System.out.println(n);return 7;}
 static int f(int n){return g(n);}static int h(float n){return g(n);}
 static int safe(int n){return n+3;}
}'''
FAILED_CROSS={
 'ops/Ops.java':'package ops;public class Ops{public static int g(int n){return n+1;}public static int g(float n){System.out.println(n);return 7;}public static int safe(int n){return n+3;}}',
 'witness/Use.java':'package witness;import ops.Ops;public class Use{public static int f(int n){return Ops.g(n);}public static int h(float n){return Ops.g(n);}public static int safe(int n){return n+3;}}',
}
CASES={
 'raw':{'demo/Demo.java':RAW},'static':{'demo/Demo.java':VALID},
 'instance':{'demo/Demo.java':INSTANCE},'cross':CROSS,
 'failed_sibling':{'demo/Demo.java':FAILED},'failed_cross_sibling':FAILED_CROSS,
}
REFUSE={
 'unknown_sibling':'class Demo{static int g(int n){return n+1;}static int g(Unknown n){return 2;}static int safe(int n){return n+1;}}',
 'virtual_instance':'class Demo{int g(int n){return n+1;}int g(float n){return (int)n+1;}static int safe(int n){return n+1;}}',
 'generated_suffix_collision':'class Demo{static int g(int n){return n+1;}static int g(float n){return (int)n+1;}static int g_2(int n){return n+3;}static int safe(int n){return n+1;}}',
 'unresolved_suffix_collision':'class Demo{static int g(int n){return n+1;}static int g(float n){return (int)n+1;}static Unknown g_2(int n){return null;}static int safe(int n){return n+1;}}',
 'field_suffix_collision':'class Demo{private int g_2;static int g(int n){return n+1;}static int g(float n){return (int)n+1;}static int safe(int n){return n+1;}}',
 'mixed_static_instance':'class Demo{static int g(int n){return n+1;}int g(float n){return (int)n+1;}static int safe(int n){return n+1;}}',
 'duplicate_signature':'class Demo{static int g(int n){return n+1;}static int g(int k){return k+2;}static int safe(int n){return n+1;}}',
 'constructor_family':'class Demo{private int n;Demo(int n){this.n=n;}Demo(){n=1;}static int safe(int n){return n+1;}}',
 'ambiguous_widening':'class Demo{static int g(int n){return n+1;}static int g(long n){return (int)n+2;}static int f(byte n){return g(n);}}',
 'invocation_narrowing':'class Demo{static int g(byte n){return n+1;}static int g(int n,int m){return n+m;}static int f(int n){return g(1);}}',
}
NATIVE_EXPECT={
 'raw':(0,2,1), 'static':(1,7,0), 'instance':(2,5,0), 'cross':(1,4,0),
 'failed_sibling':(1,3,2), 'failed_cross_sibling':(2,4,2),
}
def java_run(java,root,kind,files):
    values='int[] ns={Integer.MIN_VALUE,-7,0,5,Integer.MAX_VALUE};float[] fs={Float.NaN,Float.NEGATIVE_INFINITY,-3.5f,-0.0f,2.5f,Float.POSITIVE_INFINITY};'
    if kind=='raw':
        code='for(int n:ns)for(float k:fs)System.out.println(Demo.g(n)+":"+Demo.g(k));'
    elif kind=='static':
        code='for(int n:ns)for(float k:fs)System.out.println(Demo.g(n)+":"+Demo.g(k)+":"+Demo.g((long)n,2)+":"+Demo.f(n,k)+":"+Demo.nested(n)+":"+Demo.arity(n)+":"+Demo.safe(n));'
    elif kind=='instance':
        code='for(int b:new int[]{Integer.MIN_VALUE,-2,3,Integer.MAX_VALUE}){Demo d=new Demo(b);for(int n:ns)for(float k:fs)System.out.println(d.g(n)+":"+d.g(k)+":"+d.f(n,k)+":"+d.get());}'
    elif kind=='cross':
        code='for(int n:ns)for(float k:fs)System.out.println(ops.Ops.g(n)+":"+ops.Ops.g(k)+":"+Use.f(n,k)+":"+Use.safe(n));'
    elif kind=='failed_sibling':
        code='for(int n:ns)System.out.println(Demo.g(n)+":"+Demo.f(n)+":"+Demo.safe(n));'
    else:
        code='for(int n:ns)System.out.println(ops.Ops.g(n)+":"+ops.Ops.safe(n)+":"+Use.f(n)+":"+Use.safe(n));'
    pkg='witness' if kind in ('cross','failed_cross_sibling') else 'demo'
    fs={**files,f'{pkg}/Run.java':f'package {pkg};class Run{{public static void main(String[] args){{{values}{code}}}}}'}
    folder=root/('java-'+kind);make_files(folder,fs);dest=folder/'out';dest.mkdir()
    run([java,'-XX:-UsePerfData','-m','jdk.compiler/com.sun.tools.javac.Main','-d',dest,*[folder/p for p in fs]])
    return run([java,'-XX:-UsePerfData','-cp',dest,pkg+'.Run']).strip().splitlines()
def rust_run(rustc,root,kind,rows,who,checks):
    modules='\n'.join('pub mod '+m+'{\n'+code+'\n}' for m,code in rows)
    vals='let ns=[i32::MIN,-7,0,5,i32::MAX];let fs=[f32::NAN,f32::NEG_INFINITY,-3.5f32,-0.0,2.5,f32::INFINITY];'
    if kind=='raw':
        code='use classes::demo::Demo;for n in ns{for k in fs{println!("{}:{}",Demo::g(n),Demo::g_2(k));}}'
    elif kind=='static':
        code='use classes::demo::Demo;for n in ns{for k in fs{println!("{}:{}:{}:{}:{}:{}:{}",Demo::g(n),Demo::g_2(k),Demo::g_3(n as i64,2),Demo::f(n,k),Demo::nested(n),Demo::arity(n),Demo::safe(n));}}'
    elif kind=='instance':
        code='use classes::demo::Demo;for b in [i32::MIN,-2,3,i32::MAX]{let d=Demo::new(b);for n in ns{for k in fs{println!("{}:{}:{}:{}",d.g(n),d.g_2(k),d.f(n,k),d.get());}}}'
    elif kind=='cross':
        code='use classes::{ops::Ops,use_::Use};for n in ns{for k in fs{println!("{}:{}:{}:{}",Ops::g(n),Ops::g_2(k),Use::f(n,k),Use::safe(n));}}'
    elif kind=='failed_sibling':
        code='use classes::demo::Demo;for n in ns{println!("{}:{}:{}",Demo::g(n),Demo::f(n),Demo::safe(n));}'
    else:
        code='use classes::{ops::Ops,use_::Use};for n in ns{println!("{}:{}:{}:{}",Ops::g(n),Ops::safe(n),Use::f(n),Use::safe(n));}'
    label=who+'-'+kind;src=root/(label+'.rs');exe=root/label
    src.write_text('#![allow(unused,unused_parens)]\nmod classes{\n'+modules+'\n}\nfn main(){'+vals+code+'}')
    run([rustc,'--edition=2024','-C','overflow-checks='+checks,src,'-o',exe])
    return run([exe]).strip().splitlines()
def method(code,name):
    m=re.search(r'(?m)^    pub fn '+re.escape(name)+r'\(',code)
    assert m,(name,code)
    start=m.start();end=code.find('\n    }',start)
    assert end!=-1
    return code[start:end+6]
def prior_retained(old,new):
    preserved=[]
    for mod,code in old['files']:
        body=dict(new['files'])[mod]
        for name in re.findall(r'(?m)^    pub fn ([^\s(<]+)\(',code):
            assert method(code,name)==method(body,name),(mod,name)
            preserved.append(mod+'::'+name)
    return preserved
def main():
    ap=argparse.ArgumentParser(description=__doc__)
    for flag in ('blood','previous','rust-hopper','rustc','java','output'):ap.add_argument('--'+flag,required=True,type=P)
    ap.add_argument('--capture',type=P)
    ap.add_argument('--cli',type=P)
    a=ap.parse_args()
    if a.capture:
        row=json.loads(a.capture.read_text().splitlines()[6])
        assert row==[{'path':'demo/Demo.java','text':RAW}],row
    assert 'fn calls_in_calls_end()' in (P(__file__).resolve().parents[2]/'core/src/convert/classes/tests.rs').read_text()
    with tempfile.TemporaryDirectory(prefix='hopper-class-overloads-') as d:
        root=P(d);receipt={'actual_original_capture_sha256':hashlib.sha256(json.dumps([{'path':'demo/Demo.java','text':RAW}],sort_keys=True).encode()).hexdigest(),'cases':{},'refusals':[]}
        for kind,files in CASES.items():
            old=native(a.previous.resolve(),files);new=native(a.blood.resolve(),files)
            before,after,left=NATIVE_EXPECT[kind]
            assert old['methods']==before and new['methods']==after and new['left']==left,(kind,old,new)
            preserved=prior_retained(old,new)
            ref=original(a.rust_hopper.resolve(),root/('original-'+kind),files)
            new_modules=dict(new['files']);ref_modules=dict(ref)
            if kind=='raw':
                assert 'pub fn f(' not in new_modules['demo'] and 'pub fn f(' not in ref_modules['demo']
                assert 'TODO (Java)' in new_modules['demo'] and 'TODO (Java)' in ref_modules['demo']
            if kind=='failed_sibling':
                assert 'pub fn g_2(' not in new_modules['demo'] and 'pub fn h(' not in new_modules['demo']
                assert 'pub fn g_2(' not in ref_modules['demo'] and 'pub fn h(' not in ref_modules['demo']
            if kind=='failed_cross_sibling':
                assert 'pub fn g_2(' not in new_modules['ops'] and 'pub fn h(' not in new_modules['use_']
                assert 'pub fn g_2(' not in ref_modules['ops'] and 'pub fn h(' not in ref_modules['use_']
            want=java_run(a.java.resolve(),root,kind,files)
            assert want==rust_run(a.rustc.resolve(),root,kind,ref,'reference','no')==rust_run(a.rustc.resolve(),root,kind,new['files'],'blood','yes'),kind
            receipt['cases'][kind]={'methods_before':before,'methods_after':after,'explicit_unported':left,'prior_function_bytes_preserved':preserved,'jvm_original_native_observations':len(want),'trace_sha256':hashlib.sha256('\n'.join(want).encode()).hexdigest(),'trace_samples':want[:3]+want[-3:]}
            if a.cli:assert original(a.cli.resolve(),root/('cli-'+kind),files)==new['files'],kind
        for name,src in REFUSE.items():
            files={'demo/Demo.java':src};new=native(a.blood.resolve(),files);old=native(a.previous.resolve(),files)
            body=dict(new['files']).get('demo','')
            if name in ('ambiguous_widening','invocation_narrowing'):
                assert 'pub fn g(' in body and 'pub fn g_2(' in body and 'pub fn f(' not in body,name
            elif name=='constructor_family':
                assert new==old and 'pub fn new(' not in body,name
            else:
                assert new==old and 'pub fn g(' not in body,(name,old,new)
            receipt['refusals'].append(name)
        if a.cli:receipt['native_default_folder_output']='all six positive/refusal-subset projects equal app backend'
    receipt['scope']='Original calls_in_calls_end source capture, scalar static and nonvirtual instance overload families, exact source-imported static dispatch, and known-signature sibling whose body has unsupported side effects. Real Java and original/Blood-generated standalone Rust execute matching supported behavior checked vs wrapping profiles; no unsupported body reconstruction, virtual/constructor/shared/reference overload inference or game API claim.'
    a.output.write_text(json.dumps(receipt,indent=2)+'\n');print(json.dumps(receipt))
if __name__=='__main__':main()

