"""E1 control fixtures and independent checks. Distances mm, force N, elastic modulus MPa."""
import os,sys,math,ast
from functools import lru_cache
from kernels import ROOT,np,engine,edges,OPS
NATIVE=ROOT.parent/'baseline'/'native'
sys.path.insert(0,str(NATIVE))
import architect

@lru_cache(None)
def original_beam():
    # Avoid loading the CAD stack into the timed numerical processes.
    tree=ast.parse((NATIVE/'invent.py').read_text(encoding='utf8'))
    tree.body=[v for v in tree.body if isinstance(v,ast.FunctionDef) and v.name=='beam_frame']
    ns=dict(math=math,np=np,require=architect.require)
    exec(compile(tree,'invent.py','exec'),ns)
    return ns['beam_frame']

@lru_cache(None)
def fixtures():
    rng=np.random.default_rng(35001)
    return rng.uniform([58,17,54,45,7,3],[70,25,66,60,13,7],size=(1000,6)).round(5)

def inputs(spec,n=65):
    d,a,b,c,width,depth=spec.T
    force=np.full(len(a),8.)
    modulus=np.full(len(a),2150.)
    g=np.column_stack([a,width,depth])
    theta=np.deg2rad(np.linspace(30,100,n))
    m=np.empty((len(a),n,6))
    m[:,:,:4]=spec[:,None,:4]
    m[:,:,4]=np.cos(theta)
    m[:,:,5]=np.sin(theta)
    return dict(geometry=g,beam=np.column_stack([g,force,modulus]),motion=m.reshape(-1,6))

def reference(spec,n=65):
    # Independent law of cosines, vector distances and integration of bending moments.
    d,a,b,c,w,t=spec.T
    th=np.deg2rad(np.linspace(30,100,n))
    crank=a[:,None]*np.exp(1j*th)
    anchor=np.broadcast_to(d[:,None],crank.shape)
    delta=anchor-crank
    r=abs(delta)
    alpha=np.arccos((r*r + (b*b-c*c)[:,None])/(2*r*b[:,None]))
    pin=crank+b[:,None]*np.exp(1j*(np.angle(delta)+alpha))
    pos=[np.zeros_like(pin),anchor,crank,pin]
    gap=np.full(pin.shape,np.inf)
    for i,j in edges:
        line=pos[j]-pos[i]
        gap=np.minimum(gap,abs(line))
        for k in set(range(4))-{i,j}:
            offset=pos[k]-pos[i]
            along=(offset*line.conjugate()).real/abs(line)
            orth=abs((offset*line.conjugate()).imag)/abs(line)
            dist=np.where(along<0,abs(offset),np.where(along>abs(line),abs(offset-line),orth))
            gap=np.minimum(gap,dist)
    pat=np.array([[-1,-1,0],[1,-1,0],[1,1,0],[-1,1,0],[-1,-1,1],[1,-1,1],[1,1,1],[-1,1,1]])
    vertices=np.column_stack([(a+w)/2,w/2,t])[:,None,:]*pat
    vertices[:,:,0]+=a[:,None]/2
    dy=8*((a+5)**3-5**3)*4/(2150*t*w**3)
    eps=48*(a+5)/(2150*t*w*w)
    return dict(geometry=np.column_stack([vertices.reshape(len(d),24),(a+w)*w*t]),
                beam=np.column_stack([dy,eps]),
                motion=np.stack([anchor,crank.real,crank.imag,pin.real,pin.imag],axis=-1).reshape(-1,5),
                clearance=gap.reshape(-1,1))

def original(spec,n=65):
    result={k:[] for k in ('motion','clearance','beam')}
    bars=np.array(edges)
    idx=architect.indices(4,bars)
    angles=np.linspace(0,70,n)
    beam=original_beam()
    for d,a,b,c,w,t in spec:
        p=a*np.exp(1j*np.pi/6)
        span=d-p
        ang=np.angle(span)+math.acos((b*b+abs(span)**2-c*c)/(2*b*abs(span)))
        home=[0j,d+0j,p,p+b*np.exp(1j*ang)]
        path,margin=architect.trace(home,2,[(2,1)],angles)
        assert np.min(margin)>0
        result['motion'].append(np.stack([path[1].real,path[2].real,path[2].imag,path[3].real,path[3].imag],axis=-1))
        result['clearance'].append(architect.clearance(path,bars,idx).min(axis=0)[:,None])
        sol,strain,_=beam([[(0,0),(a,0)]],w,t,2150.,8.)
        result['beam'].append([sol[1],strain])
    return {k:np.array(v).reshape(-1,len(OPS[k][2])) for k,v in result.items()}

class Batch:
    def __init__(self,call,spec,n=65):
        self.call=call
        self.x=inputs(spec,n)
        self.y={k:np.empty((len(v),len(OPS[k][2]))) for k,v in self.x.items()}
        self.x['clearance']=self.y['motion']
        self.y['clearance']=np.empty((len(spec)*n,1))
    def run(self,only=None):
        for k in ([only] if only else self.x):
            self.call(k,self.x[k],self.y[k])
        return self.y

def verify(y,ref):
    errors={}
    for k,data in y.items():
        assert data.shape==ref[k].shape and np.isfinite(data).all(),k
        err=float(np.max(abs(data-ref[k])))
        if err>dict(geometry=1e-8,beam=1e-11,motion=1e-9,clearance=1e-9)[k]:
            raise ValueError(f'{k} error {err}')
        errors[k]=err
    return errors

def features(y):
    length=len(y['beam'])
    path=y['motion'].reshape(length,-1,5)
    return np.column_stack([y['geometry'][:,-1],y['beam'],
        y['clearance'].reshape(length,-1).min(axis=1),
        np.linalg.norm(path[:,0,3:]-path[:,-1,3:],axis=-1)])

def screen(f):
    vol,dy,eps,gap,stroke=f.T
    # Equal nominal radii for a 6 mm post and 10 mm bar swept envelope,
    # conservatively replace 10 by each actual blank width in ranking().
    return (eps<.012)&(dy<.20)&(gap>=11.55)&(stroke>=19)

def ranking(f,spec):
    feasible=screen(f) & (f[:,3]>(spec[:,4]/2+3+1.5))
    ids=np.flatnonzero(feasible)
    costs=f[ids][:,[0,1,3,4]]*[1,1,-1,-1]
    nondom=np.array([not np.any(np.all(costs<=row,axis=1)&np.any(costs<row,axis=1)) for row in costs])
    frontier=ids[nondom]
    assert len(frontier)>=5
    scale=np.ptp(spec,axis=0)
    normalized=(spec-spec.min(axis=0))/scale
    picked=[int(frontier[f[frontier,0].argmin()])]
    while len(picked)<5:
        dist=np.linalg.norm(normalized[frontier,None,:]-normalized[picked],axis=2).min(axis=1)
        picked.append(int(frontier[dist.argmax()]))
    return dict(feasible=ids.tolist(),pareto=frontier.tolist(),selected=picked,
                min_distance=min(float(np.linalg.norm(normalized[i]-normalized[j])) for i in picked for j in picked if i<j))

if __name__=='__main__':
    spec=fixtures()
    ref=reference(spec)
    print(verify(original(spec),ref))
    print(verify(Batch(engine('python'),spec).run(),ref))
    r=ranking(features(ref),spec)
    print(len(r['feasible']),len(r['pareto']),r['selected'])
