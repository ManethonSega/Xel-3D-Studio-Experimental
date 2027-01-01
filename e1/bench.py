"""Measure wall time, process CPU and resident memory on identical batches."""
import time,os,json,sys,platform,subprocess,threading,statistics,hashlib,multiprocessing
from functools import lru_cache
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import psutil
from cases import (np, fixtures, features, original, original_beam, Batch, engine, reference, ranking, screen, verify)

OUT=Path(os.getenv('E1_OUT','out')).resolve()
OUT.mkdir(exist_ok=True,parents=True)
REPEATS=5
def save(name,data):
    p=OUT/(name+'.json')
    p.write_text(json.dumps(data,allow_nan=False,indent=2,sort_keys=True)+'\n',encoding='utf8')
def ns():
    return time.perf_counter_ns()
def measure(fn,repeat=REPEATS,calibrate=True,check=None):
    t=ns()
    out=fn()
    elapsed=ns()-t
    if check: check(out)
    loops=max(1,min(2500,round(10e6/max(1,elapsed)))) if calibrate else 1
    samples=[]
    for _ in range(repeat):
        cpu=time.process_time_ns()
        start=ns()
        for _ in range(loops):
            out=fn()
        wall=(ns()-start)/loops
        cpu=(time.process_time_ns()-cpu)/loops
        if check: check(out)
        samples.append(dict(wall_ms=wall/1e6,cpu_ms=cpu/1e6))
    walls=[x['wall_ms'] for x in samples]
    return dict(median_ms=statistics.median(walls),loops=loops,samples=samples,
                cv=statistics.stdev(walls)/statistics.mean(walls))

def gpu_query():
    try:
        proc=subprocess.run(['nvidia-smi','--query-gpu=name,utilization.gpu,memory.used',
            '--format=csv,noheader,nounits'],capture_output=True,text=True,timeout=5)
        return proc.stdout.strip() if proc.returncode==0 and proc.stdout.strip() else None
    except (OSError,subprocess.SubprocessError): return None

class Monitor:
    def __init__(self):
        self.done=threading.Event()
        self.rss=[]
        self.gpu=[]
        self.process=psutil.Process()
        self.thread=threading.Thread(target=self.sample,daemon=True)
    def sample(self):
        while True:
            procs=[self.process,*self.process.children(recursive=True)]
            rss=0
            for p in procs:
                try: rss+=p.memory_info().rss
                except psutil.Error: pass
            self.rss.append(rss)
            if self.cuda and len(self.rss)%10==1: self.gpu.append(gpu_query())
            if self.done.wait(.02): return
    def __enter__(self):
        self.cuda=bool(gpu_query())
        self.thread.start()
        self.start=ns()
        self.cpu=time.process_time()
        return self
    def __exit__(self,*args):
        self.done.set()
        self.thread.join()
        self.summary=dict(wall_s=(ns()-self.start)/1e9,parent_cpu_s=time.process_time()-self.cpu,
                          peak_tree_rss_mib=max(self.rss)/2**20,device_samples=self.gpu or None,
                          rss_samples=len(self.rss))

def same_time(call,spec,ref):
    # A finite catalogue, no counting a model twice. Include independent verification.
    runs=[]
    for _ in range(3):
        start=ns()
        count=admitted=0
        for i in range(0,len(spec),10):
            res=Batch(call,spec[i:i+10]).run()
            expected={k:v[i*len(v)//len(spec):(i+10)*len(v)//len(spec)] for k,v in ref.items()}
            verify(res,expected)
            passing=int(screen(features(res)).sum())
            if ns()-start>50_000_000: break
            count+=10
            admitted+=passing
        runs.append(dict(budget_ms=50,completed=count,passing=admitted,catalogue_exhausted=count==len(spec)))
    return runs

def accuracy(call,spec):
    # Maximum midpoint error at all nested grid levels, relative to independent analytical path.
    paths={n:reference(spec,2*n-1)['motion'].reshape(len(spec),-1,5)[:,1::2,3:] for n in (9,17,33,65,129,257)}
    def refine():
        history=[]
        for n,exact in paths.items():
            batch=Batch(call,spec,n)
            p=batch.run('motion')['motion'].reshape(len(spec),n,5)[:,:,3:]
            err=float(np.linalg.norm((p[:,1:]+p[:,:-1])/2-exact,axis=2).max())
            history.append([n,err])
            if err<=.01: return history
        raise AssertionError('0.01 mm target missed')
    hist=refine()
    return dict(samples=hist,timing=measure(refine,calibrate=False,check=lambda a: verify_steps(a,hist)))
def verify_steps(a,b):
    np.testing.assert_allclose(a,b,rtol=0,atol=1.e-10)

@lru_cache(None)
def worker_batch(lang,start,stop):
    return Batch(engine(lang),fixtures()[start:stop])
def worker(task):
    return features(worker_batch(*task).run())
def parallel(lang,expected):
    results={}
    for n in (1,2):
        tasks=[(lang,i*1000//n,(i+1)*1000//n) for i in range(n)]
        with ProcessPoolExecutor(n,mp_context=multiprocessing.get_context('spawn')) as pool:
            def trial(): return np.concatenate(list(pool.map(worker,tasks)))
            results[str(n)]=measure(trial,calibrate=False,check=lambda f: np.testing.assert_allclose(f,expected,rtol=0,atol=1e-8))
    return results

def run(lang):
    spec=fixtures()
    ref=reference(spec)
    expected=features(ref)
    best=ranking(expected,spec)
    report={'engine':lang,'times':{},'max_abs_error':{}}
    if lang=='xel':
        original_beam()
        for n in [10,100,1000]:
            r=reference(spec[:n])
            report['times'][str(n)]={'shared':measure(lambda:original(spec[:n]),check=lambda y: verify(y,r))}
        report['max_abs_error']=verify(original(spec),ref)
        return report
    call=engine(lang)
    for n in [10,100,1000]:
        batch=Batch(call,spec[:n])
        r=reference(spec[:n])
        verify(batch.run(),r)
        times={}
        for op in batch.x:
            times[op]=measure(lambda:batch.run(op),check=lambda y:verify({op:y[op]},r))
        times['all']=measure(batch.run,check=lambda y:verify(y,r))
        def shared():
            # Match the three results provided by the original implementation, including setup.
            b=Batch(call,spec[:n])
            for op in ('motion','clearance','beam'): b.run(op)
            return {k:b.y[k] for k in ('motion','clearance','beam')}
        times['shared']=measure(shared,check=lambda y:verify(y,r))
        report['times'][str(n)]=times
    result=batch.run()
    report['max_abs_error']=verify(result,ref)
    f=features(result)
    report['ranking']=ranking(f,spec)
    if report['ranking']!=best: raise AssertionError('changed Pareto frontier')
    np.savetxt(OUT/(lang+'-catalogue.csv.gz'),np.column_stack((np.arange(len(spec)),spec,f)),delimiter=',',
        header='id,d,a,b,c,width,depth,volume_mm3,deflection_mm,strain,gap_mm,stroke_mm',fmt='%.17g')
    report['equal_time']=same_time(call,spec,ref)
    report['equal_accuracy']=accuracy(call,spec[:100])
    if lang!='cuda': report['parallel']=parallel(lang,expected)
    return report

def benchmark():
    import importlib.metadata
    gpu=gpu_query()
    host=dict(os=platform.platform(),cpu=platform.processor(),machine=platform.machine(),
        logical_cores=psutil.cpu_count(),physical_cores=psutil.cpu_count(logical=False),
        ram_gib=psutil.virtual_memory().total/2**30,python=sys.version,versions={k:importlib.metadata.version(k)
        for k in ['numpy','scipy','psutil']},commit=os.getenv('GITHUB_SHA'),run=os.getenv('GITHUB_RUN_ID'),
        cuda_device=gpu,design_sha256=hashlib.sha256(fixtures().astype('<f8').tobytes()).hexdigest())
    if sys.platform.startswith('linux'):
        host['cpu']=next((l.partition(':')[2].strip() for l in Path('/proc/cpuinfo').read_text().splitlines() if l.startswith('model name')),host['cpu'])
    save('host',host)
    names=['xel','python','rust','go','blood']
    if gpu: names.append('cuda')
    failures=[]
    for lang in names:
        print('Running',lang,flush=True)
        p=subprocess.run([sys.executable,__file__,lang],capture_output=True,text=True,errors='replace')
        if p.returncode:
            print(p.stderr,flush=True)
            failures.append(lang)
            save(lang+'-failure',dict(exit=p.returncode,stderr=p.stderr,stdout=p.stdout))
    if failures: raise RuntimeError(failures)
if __name__=='__main__':
    if len(sys.argv)==1: benchmark()
    else:
        with Monitor() as mon: report=run(sys.argv[1])
        report['resources']=mon.summary
        save(sys.argv[1],report)
