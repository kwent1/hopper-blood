#!/usr/bin/env python3
"""Compare *the same three kernel tests* in canonical Blood and generated Rust."""
import argparse, json, os, pathlib, shutil, statistics, subprocess, tempfile, time
HERE=pathlib.Path(__file__).resolve().parent

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('generator',type=pathlib.Path)
    ap.add_argument('--warm-repeats',type=int,default=5)
    ap.add_argument('--output',type=pathlib.Path)
    ap.add_argument('--cache-root',type=pathlib.Path,required=True,help='Cache directory outside source checkout')
    args=ap.parse_args()
    with tempfile.TemporaryDirectory(prefix='replay-matched-') as d, tempfile.TemporaryDirectory(prefix='replay-kernel-caches-',dir=args.cache_root) as c:
        root=pathlib.Path(d)
        shutil.copytree(HERE/'logic',root/'blood')
        shutil.copytree(HERE/'matched-rust',root/'rust',ignore=shutil.ignore_patterns('replay_logic_generated.rs','target'))
        subprocess.run([str(args.generator.resolve()),'typed-rust',str(root/'blood/replay_native_logic.blood'),str(root/'rust/src/replay_logic_generated.rs')],check=True)
        env=os.environ.copy();env.update(BLOOD_JOBS='2',BLOOD_TOOLCHAIN='local',BLOOD_CPU='x86-64-v3',BLOOD_CACHE_DIR=str(pathlib.Path(c)/'blood-cache'),BLOOD_NO_VERDICT_CACHE='1',CARGO_BUILD_JOBS='2',CARGO_TARGET_DIR=str(pathlib.Path(c)/'rust-target'),RUSTFLAGS='-C target-cpu=x86-64-v3')
        commands={'blood':['blood','--frozen','test','replay_tests.blood','--release','--engine','native','--offline'],'rust':['cargo','test','--lib','--release','--locked','--offline']}
        result={'cold':{'blood':[],'rust':[]},'warm':{'blood':[],'rust':[]}}
        def run(kind,name):
            start=time.perf_counter_ns()
            p=subprocess.run(commands[name],cwd=root/name,env=env,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True)
            ns=time.perf_counter_ns()-start
            assert p.returncode==0,p.stdout
            assert ('picked=3 executed=3 passed=3 failed=0 skipped=0 refused=0' if name=='blood' else '3 passed; 0 failed') in p.stdout,p.stdout
            result[kind][name].append(ns)
            print(kind,name,round(ns/1e6,3),'ms',flush=True)
        for lang in ['blood','rust']:run('cold',lang)
        for i in range(args.warm_repeats):
            for lang in (['blood','rust'] if i%2==0 else ['rust','blood']):run('warm',lang)
    summary={k:{lang:{'median_ns':int(statistics.median(v)),'min_ns':min(v),'max_ns':max(v),'samples_ns':v} for lang,v in data.items()} for k,data in result.items()}
    report={'method':'Same three tests and 1024 finite Replay interpolations, native release Blood and generated Rust. No external dependencies in either test package. Generated Rust emitted before timing (not original Rust authoring and excludes transpiler time). Isolated fresh build caches for cold; retained caches for five warm samples, alternating language order, two compiler workers and matching x86-64-v3 target; actual tests on every invocation; Blood result cache disabled. Wall clock includes driver overhead, compile as needed and test run.','commands':commands,'timings':summary}
    if args.output:args.output.write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps(report,indent=2))
if __name__=='__main__':main()
