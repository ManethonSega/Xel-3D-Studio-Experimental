"""Equivalent-width reuse, restricted to the straight linear E3 cantilever."""
from protocol import np, e, bending

def scaled_bend(k,m,dimension,breadth,load,modulus):
    # For this straight, prismatic fixture the full stiffness matrix is proportional
    # to E * breadth at fixed section height. Displacement and strain both scale
    # with F / (E * breadth). Evaluate the reference response with the actual adapter.
    height,idx=np.unique(dimension,return_inverse=True)
    ref=bending(k,m,80.,height,1.,1.,2150.)
    return ref[idx.ravel()]*(load*2150./(modulus*breadth))[:,None]

def arm_batch(q,k,m):
    area,ix,iy=e.section(q)
    n=len(q)
    w,h=q[:,1:3].T/5
    dim=np.r_[h,w]
    effective=12*np.r_[ix,iy]/dim**3
    x=scaled_bend(k,m,dim,effective,np.repeat([12.,6.],n),2150.)
    v,l=x[:n,0],x[n:,0]
    strain=np.maximum(x[:n,1],x[n:,1])
    return np.column_stack([area*80,v,l,strain,1.5-v,1.5-l,.004-strain])

def arm_cases(q,k,m):
    # Reuse E4's exact set of case inputs, with a vectorised response for every load.
    from protocol import corners
    delta=np.repeat(corners(3),6,axis=0)
    levels=np.tile(np.repeat([2150.,1200.,840.],2),len(q)*9)
    load=np.tile([1.,1.25],len(q)*27)
    spec=np.repeat(q.astype(float),54,axis=0)
    spec[:,1:]+=np.tile(delta,(len(q),1))*5
    _,ix,iy=e.section(spec)
    w,h,t=spec[:,1:].T/5
    dim=np.r_[h,w]
    breadth=12*np.r_[ix,iy]/dim**3
    x=scaled_bend(k,m,dim,breadth,np.r_[12*load,6*load],np.r_[levels,levels])
    v,sv=x[:len(spec)].T
    l,sl=x[len(spec):].T
    return dict(inputs=np.column_stack([spec[:,0],w,h,t,levels,load]),values=np.column_stack([v,l,sv,sl]),
                margins=np.column_stack([1.5-v,1.5-l,.004-np.maximum(sv,sl)]))

def probe(k,m):
    # Deliberately include dimensions, moduli and loads outside the discrete training grid.
    rng=np.random.default_rng(5914)
    h=np.tile(rng.uniform(9.,24.,16),16)
    d,f,E=rng.uniform([.5,1.,600.],[24.,18.,3200.],size=(256,3)).T
    direct=bending(k,m,80.,h,d,f,E)
    scaled=scaled_bend(k,m,h,d,f,E)
    np.testing.assert_allclose(scaled,direct,atol=1.e-10,rtol=1.e-10)
    return dict(inputs=np.column_stack([h,d,f,E]),direct=direct,scaled=scaled)
