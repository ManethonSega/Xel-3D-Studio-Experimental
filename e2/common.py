"""E2 measurement primitives. No repository write access from benchmark jobs."""
from pathlib import Path
import contextlib, gc, hashlib, json, os, platform, statistics, sys, threading, time
import psutil
ROOT=Path(__file__).resolve().parents[1]
OUT=Path(os.environ.get('E2_OUT','out2')).resolve()
OUT.mkdir(parents=True,exist_ok=True)
sys.path[:0]=[str(ROOT/'e1'),str(ROOT/'baseline'/'native')]
P=psutil.Process()
if hasattr(P,'cpu_affinity'):
    P.cpu_affinity(sorted(P.cpu_affinity())[:2])
def save(name,data):
    p=OUT/(name+'.json')
    p.write_text(json.dumps(data,indent=2,sort_keys=True,allow_nan=False)+'\n',encoding='utf8')
def host():
    cpu=platform.processor()
    if sys.platform=='linux':
        cpu=next((x.split(':',1)[1].strip() for x in Path('/proc/cpuinfo').read_text().splitlines() if x.startswith('model name')),cpu)
    return dict(cpu=cpu,os=platform.platform(),py=sys.version,affinity=P.cpu_affinity(),ram_gib=psutil.virtual_memory().total/2**30,
        sha=os.getenv('GITHUB_SHA'),run=os.getenv('GITHUB_RUN_ID'))
def now(): return time.perf_counter_ns()
def elapsed(start): return (now()-start)/1e6
def rss(): return P.memory_info().rss/2**20
def timer(fn):
    mem=rss()
    cpu=time.process_time_ns()
    start=now()
    out=fn()
    ms=elapsed(start)
    return out,dict(ms=ms,cpu_ms=(time.process_time_ns()-cpu)/1e6,start_mib=mem,end_mib=rss())
def median(rows,key='ms'): return statistics.median(x[key] for x in rows)
def codehash(p): return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def check(ok,detail):
    if not ok: raise ValueError(str(detail))
