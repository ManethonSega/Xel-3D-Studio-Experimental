"""Compile each generated CUDA entry point to PTX without assuming a device is attached."""
import ctypes as c
import json,sys,os,hashlib,subprocess
from importlib.metadata import distribution
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'e1'))
from kernels import source,OPS
dist=distribution('nvidia-cuda-nvrtc-cu12')
win=os.name=='nt'
libpath=next(Path(dist.locate_file(p)) for p in dist.files if
             (p.name.startswith('nvrtc64_') and 'alt' not in p.name and p.name.endswith('.dll') if win else p.name=='libnvrtc.so.12'))
if win:
    print('NVRTC files',sorted(p.name for p in libpath.parent.glob('*.dll')))
    handle=os.add_dll_directory(str(libpath.parent))
    os.environ['PATH']=str(libpath.parent)+os.pathsep+os.environ['PATH']
    builtins=[c.CDLL(str(p)) for p in libpath.parent.glob('nvrtc-builtins*.dll')]
lib=c.CDLL(str(libpath))
def check(err):
    if err: raise RuntimeError(f'NVRTC status {err}')
def get(label):
    n=c.c_size_t()
    check(getattr(lib,'nvrtcGet'+label+'Size')(program,c.byref(n)))
    buf=c.create_string_buffer(n.value)
    check(getattr(lib,'nvrtcGet'+label)(program,buf))
    return buf.value
program=c.c_void_p()
code=source('cuda').encode()
check(lib.nvrtcCreateProgram(c.byref(program),code,b'e1.cu',0,None,None))
try:
    args=[b'--gpu-architecture=compute_75',b'--fmad=false']
    err=lib.nvrtcCompileProgram(program,len(args),(c.c_char_p*len(args))(*args))
    log=get('ProgramLog').decode()
    if log: print(log)
    check(err)
    ptx=get('PTX')
    exports=sorted(k for k in OPS if ('.entry e1_'+k+'(').encode() in ptx)
    assert exports==sorted(OPS)
    try:
        query=subprocess.run(['nvidia-smi','-L'],capture_output=True,text=True,timeout=10)
        desc=query.stdout.strip() or query.stderr.strip()
    except FileNotFoundError: desc='nvidia-smi unavailable'
    print('CUDA_REPORT',json.dumps(dict(compiler=dist.version,target='compute_75',exports=exports,
        ptx_bytes=len(ptx),ptx_sha256=hashlib.sha256(ptx).hexdigest(),
        source_sha256=hashlib.sha256(code).hexdigest(),probe=desc,backend='compile only')))
finally:
    check(lib.nvrtcDestroyProgram(c.byref(program)))
