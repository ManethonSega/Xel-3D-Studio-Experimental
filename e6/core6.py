"""E6 uses the Windows runner and the pinned Run 35 source only."""
import ast,sys,os,re,hashlib,math,json
from pathlib import Path
from PIL import Image,ImageOps,ImageFilter
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
if sys.platform!='win32':
    raise RuntimeError('E6 is Windows only')
sys.path.insert(0,str(ROOT/'e2'))
from common import OUT,check,host,save,now,elapsed
NATIVE=ROOT/'baseline/native'
LANGS=('xel','python','numpy','go','rust','blood')
def sha(blob):
    return hashlib.sha256(blob).hexdigest()

def extract():
    # Keep the actual frozen comparison, including the original rounding order.
    ns=dict(np=np,math=math,re=re,Image=Image,ImageOps=ImageOps,ImageFilter=ImageFilter,require=check)
    for name,wanted in [('artwork',('pose','rgb')),('direction',('normalize','rank'))]:
        src=NATIVE/(name+'.py')
        tree=ast.parse(src.read_text(encoding='utf8'))
        tree.body=[f for f in tree.body if isinstance(f,ast.FunctionDef) and f.name in wanted]
        exec(compile(tree,str(src),'exec'),ns)
    return ns['pose'],ns['normalize'],ns['rank']
pose,normalize,rank=extract()

def key(mask):
    return sha(np.packbits(mask).tobytes())

def score(iou,tiles):
    overlap=round(float(iou),5)
    errors=[round(float(t),5) for t in tiles]
    merit=rank([dict(overlap=overlap,regions=[dict(error=t) for t in errors],landmarks=[])])
    return overlap,errors,merit

def original(a,b):
    # Frozen direction.compare overlap and rectangular-region expressions.
    iou=float((a & b).sum() / (a | b).sum())
    errors=[float((a ^ b)[y:y+45,x:x+45].mean()) for y in range(0,180,45) for x in range(0,180,45)]
    return score(iou,errors)

def adapters():
    import kernels
    from selection import numpy_engine
    def make(k):
        call=numpy_engine() if k=='numpy' else kernels.engine(k)
        def run(a,b):
            src=np.column_stack([a.ravel(),b.ravel()]).astype(np.float64)
            dst=np.empty((len(src),3))
            call('visual',src,dst)
            hit,union,err=dst.T
            regions=err.reshape(4,45,4,45).mean(axis=(1,3)).ravel()
            return score(hit.sum()/union.sum(),regions)
        return run
    return {k:original if k=='xel' else make(k) for k in LANGS}

def register():
    import kernels
    kernels.op('visual','a b','''hit = a * b
unionval = a + b - hit
mismatch = unionval - hit''','hit unionval mismatch')
