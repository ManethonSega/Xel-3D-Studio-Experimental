"""E4 common protocol. E1 control, E2 timing methods, E3 search and selectors stay frozen."""
import sys, os, json, itertools, math
from pathlib import Path
import numpy as np
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'e3'))
import search as e
from cover import cover
from compare import agree

HOSTS = ('windows-2025','ubuntu-24.04')
SYSTEM = HOSTS[os.name != 'nt']
SEED = 3101

def archived(system=SYSTEM):
    folder = ROOT/'results'/'E3'
    a = json.loads((folder/'53214054485-1'/('compare-'+system)/'compare.json').read_text())['trials']
    b = json.loads((folder/'53214834585-1'/('cover-'+system)/'cover.json').read_text())
    def selected(rows, task):
        row, = [r for r in rows if r['task']==task and r['mode']=='adaptive' and
                r.get('lang','numpy')=='numpy' and r['seed']==SEED]
        return row
    result = {}
    for task in e.TASKS:
        fixed, mixed = selected(a,task), selected(b,task)
        items = dict(zip(fixed['picks'],fixed['params']))
        for i,q in zip(mixed['picks'],mixed['params']):
            e.check(items.setdefault(i,q)==q, 'E3 parameter collision')
        result[task] = dict(ids=list(items), params=list(items.values()), fixed=fixed['picks'],
                            mixed=mixed['picks'], candidates=fixed['candidates'])
    return result

def bending(lang, call, length, height, breadth, force, modulus):
    # Equivalent rectangle bending about the breadth axis with the E1 tip extension.
    args = np.ascontiguousarray(np.array(np.broadcast_arrays(length,height,breadth,force,modulus),
                                        dtype=float).reshape(5,-1).T)
    if lang=='ref':
        L,h,b,F,E = args.T
        factor = 12*F/(E*b*h**3)
        return np.column_stack([factor*((L+5)**3-125)/3, factor*(L+5)*h/2])
    if lang=='xel':
        fn=e.original_beam()
        def beam(L,h,b,F,E):
            u,strain,_ = fn([[(0.,0.),(L,0.)]],h,b,E,F)
            return u[1],strain
        return np.array([beam(*r) for r in args])
    result = np.empty((len(args),2))
    call('beam',args,result)
    return result

def corners(n):
    return np.array([(0.,)*n]+list(itertools.product([-.1,.1],repeat=n)))

def motion(q, lang, call, count=257):
    spec = (q[:,None,:]/10+corners(6)).reshape(-1,6)
    if lang=='ref':
        vals=[]
        for start in range(0,len(spec),16):
            vals.append(e.features(e.reference(spec[start:start+16],count)))
        y=np.vstack(vals)
    elif lang=='xel':
        result=e.original(spec,count)
        result['geometry']=e.Batch(call,spec,count).run('geometry')['geometry']
        y=e.features(result)
    else:
        y=e.features(e.Batch(call,spec,count).run())
    _,dy,strain,gap,travel=y.T
    margins=np.column_stack([.2-dy,.012-strain,gap-np.maximum(11.55,spec[:,4]/2+4.5),travel-19])
    return dict(inputs=spec, values=y[:,1:], margins=margins)

def arm(q, lang, call):
    # The same 8 geometric corners, 3 stiffness values and two separate load levels per design.
    settings=np.array(list(itertools.product(corners(3).tolist(),[2150.,1200.,840.],[1.,1.25])),
                      dtype=object)
    settings=np.column_stack((np.stack(settings[:,0]),settings[:,1:])).astype(float)
    spec=np.repeat(q.astype(float),len(settings),axis=0)
    delta=np.tile(settings,(len(q),1))
    spec[:,1:]+=5*delta[:,:3]
    _,ix,iy=e.section(spec)
    w,h,t=spec[:,1:].T/5
    E,scale=delta[:,3:].T
    v,sv=bending(lang,call,80.,h,12*ix/h**3,12*scale,E).T
    l,sl=bending(lang,call,80.,w,12*iy/w**3,6*scale,E).T
    return dict(inputs=np.column_stack([spec[:,0],w,h,t,E,scale]), values=np.column_stack([v,l,sv,sl]),
                margins=np.column_stack([1.5-v,1.5-l,.004-np.maximum(sv,sl)]))

def vessel(q, lang, call):
    # Freeze the as-designed height. Re-sizing to match each perturbation would hide fill error.
    r=e.radial(q)
    z=np.broadcast_to(np.linspace(0,1,17),r.shape)
    height=np.ceil(np.round(425000/e.integral(lang,call,r,z),8))/5
    shifts=np.array([(0,0)]+[p for p in itertools.product([-.1,0.,.1],repeat=2) if p!=(0,0)])
    bias,dz=np.tile(shifts,(len(q),1)).T
    h=np.repeat(height,len(shifts))+dz
    radius=np.repeat(r,len(shifts),axis=0)+bias[:,None]
    fill=e.integral(lang,call,radius,np.linspace(0,1,17)*h[:,None])/1000
    slope=abs(np.diff(radius)).max(1)*16/h
    foot=radius[:,0]+1.8
    return dict(inputs=np.column_stack([bias,dz,h,radius]), values=fill[:,None],
                margins=np.column_stack([fill-85,85.5-fill,95-h-2.4,.75-slope,foot-.22*(h+2.4)]))

TESTS={'motion':motion,'arm':arm,'vessel':vessel}

def check_sweep(actual,gold):
    errors={}
    for field in gold:
        np.testing.assert_allclose(actual[field],gold[field],atol=1.e-7,rtol=0,equal_nan=False)
        errors[field]=float(abs(actual[field]-gold[field]).max())
    e.check(np.array_equal(actual['margins']>=-1.e-7,gold['margins']>=-1.e-7),'changed decision')
    return errors
