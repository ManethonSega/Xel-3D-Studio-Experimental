"""New geometry test set for E5, independent of any proposed correction."""
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'e4'))
from protocol import e,np,archived
from elastic import elastic,LEVELS,NU

def designs():
    rng=np.random.default_rng(55057)
    seen=set(map(tuple,archived()['arm']['params']))
    # Cover short/wide, tall/narrow, and approximately square envelopes for every family.
    rows=[]
    for kind in range(5):
        for lo,hi in [([86,52],[108,71]),([53,86],[72,110]),([72,72],[92,92])]:
            while True:
                w,h=rng.integers(lo,hi)
                wall=6 if kind==0 else int(rng.integers(6,min(17,(int(w)-3)//3+1)))
                q=[kind,int(w),int(h),wall]
                if tuple(q) not in seen:
                    seen.add(tuple(q))
                    rows.append(q)
                    break
    return rows

def run():
    e.save('host',e.host())
    qs=designs()
    e.save('designs',qs)
    rows=[]
    for i,q in enumerate(qs):
        levels=[]
        for level in LEVELS:
            result,t=e.timer(lambda:elastic(q,level,NU,e.OUT/f'H{i:02}-{level}.npz'))
            levels.append({**result,**t})
        y=np.array([r['tip_mm'] for r in levels])
        e.check((np.diff(y,axis=0)>-1.e-9).all(),'nested mesh')
        rows.append(dict(id=f'H{i:02}',params=q,meshes=levels,
                         change_pct=(100*(y[-1]-y[-2])/y[-1]).tolist()))
        e.save('holdout',rows)
        print(rows[-1]['id'],q,y[-1],rows[-1]['change_pct'],flush=True)
if __name__=='__main__':run()
