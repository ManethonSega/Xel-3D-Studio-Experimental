"""Independent 3D continuum FE reference for E3 arms. Units N, MPa, mm."""
from functools import lru_cache
import itertools
from scipy import sparse
from scipy.sparse.linalg import splu
from protocol import np, archived, e, motion

E=2150.
NU=.35
LEVELS=(1,2,4)

def grid(q,level):
    kind=int(q[0])
    w,h,t=np.array(q[1:])/5
    x,y=w/2,h/2
    # Match the wall boundaries exactly. Refine the wider uninterrupted spans twice.
    xb=[-x,x]
    yb=[-y,y]
    if kind==1:
        xb=[-x,-t/2,t/2,x]
    if kind in (2,3):
        xb=[-x,-x+t]+([-t/2,t/2] if kind==3 else [])+[x-t,x]
    if kind in (1,2,3):
        yb=[-y,-y+t,y-t,y]
    if kind==4:
        xb=[-x,-t,t,x]
        yb=[-y,-t,t,y]
    def subdivide(bounds):
        span=bounds[-1]-bounds[0]
        return np.r_[np.concatenate([np.linspace(a,b,level*max(1,int(round(3*(b-a)/span))),
                                                 endpoint=False) for a,b in zip(bounds,bounds[1:])]),bounds[-1]]
    xs,ys=subdivide(xb),subdivide(yb)
    pts={}
    cells=[]
    sizes=[]
    for i,j in itertools.product(range(len(xs)-1),range(len(ys)-1)):
        a,b=abs(xs[i:i+2].mean()),abs(ys[j:j+2].mean())
        if kind==1 and b<y-t and a>t/2:continue
        if kind==2 and b<y-t and a<x-t:continue
        if kind==3 and b<y-t and t/2<a<x-t:continue
        if kind==4 and a>t and b>t:continue
        cells.append([pts.setdefault((xs[i+s],ys[j+r]),len(pts))
                      for s,r in itertools.product(range(2),repeat=2)])
        sizes.append((xs[i+1]-xs[i],ys[j+1]-ys[j]))
    return np.array(list(pts)),np.array(cells),np.array(sizes)

@lru_cache(None)
def element(dx,dy,dz,nu):
    # Tensor product Q1 x Q1 x Q2. Full integration, engineering shear strains.
    mu=E/(2*(1+nu))
    lam=2*mu*nu/(1-2*nu)
    D=np.diag([2*mu]*3+[mu]*3)
    D[:3,:3]+=lam
    k=np.zeros((36,36))
    gauss=[list(zip(*np.polynomial.legendre.leggauss(n))) for n in (2,2,3)]
    def linear(x):
        return np.array([(1-x)/2,(1+x)/2])
    for (x,a),(y,b),(z,c) in itertools.product(*gauss):
        X,Y,Z=linear(x),linear(y),np.array([z*(z-1)/2,1-z*z,z*(z+1)/2])
        d=np.array([-1.,1.])
        gx=np.kron(Z,np.kron(d/dx,Y))
        gy=np.kron(Z,np.kron(X,d/dy))
        gz=np.kron(np.array([2*z-1,-4*z,2*z+1])/dz,np.kron(X,Y))
        B=np.zeros((6,36))
        B[0,0::3],B[1,1::3],B[2,2::3]=gx,gy,gz
        B[3,0::3],B[3,1::3]=gy,gx
        B[4,1::3],B[4,2::3]=gz,gy
        B[5,0::3],B[5,2::3]=gz,gx
        k+=(B.T@D@B)*(dx*dy*dz*a*b*c/8)
    return (k+k.T)/2

def elastic(q,level,nu=NU,store=None):
    points,faces,sizes=grid(q,level)
    n=len(points)
    steps=4*level
    dz=80./steps
    area=float(np.prod(sizes,axis=1).sum())
    np.testing.assert_allclose(area,e.section(np.array([q]))[0,0],atol=1.e-9,rtol=0)
    # Assemble a single slab before tiling it along the prism.
    nodes=np.hstack([faces+n*j for j in range(3)])
    dof=(3*nodes[:,:,None]+np.arange(3)).reshape(len(faces),36)
    blocks=[element(round(x,10),round(y,10),dz,nu) for x,y in sizes]
    rows=np.repeat(dof,36,axis=1).ravel()
    cols=np.tile(dof,(1,36)).ravel()
    slab=sparse.coo_matrix((np.ravel(blocks),(rows,cols)),shape=(9*n,9*n)).tocsr().tocoo()
    offset=np.arange(steps)[:,None]*6*n
    size=(2*steps+1)*3*n
    K=sparse.coo_matrix((np.tile(slab.data,steps),((slab.row+offset).ravel(),(slab.col+offset).ravel())),
                        shape=(size,size)).tocsr()
    # Condense the tip to a rigid plane. Set the displacement of every root node to zero.
    tip=np.zeros((3*n,6))
    for i,(x,y) in enumerate(points):
        tip[3*i:3*i+3]=[[1,0,0,0,0,-y],[0,1,0,0,0,x],[0,0,1,y,-x,0]]
    T=sparse.block_diag([sparse.csr_matrix((3*n,0)),sparse.eye(size-6*n),sparse.csr_matrix(tip)],format='csr')
    reduced=(T.T@K@T).tocsc()
    load=np.zeros((reduced.shape[0],3))
    # Vertical and lateral forces 5 mm beyond the tip, plus a pure bending moment control.
    load[-6:]=np.array([[0,12,0,-60,0,0],[6,0,0,0,30,0],[0,0,0,1,0,0]]).T
    solution=splu(reduced,permc_spec='MMD_AT_PLUS_A').solve(load)
    displacements=T@solution
    forces=K@displacements
    residual=float(np.max(abs(T.T@forces-load)))
    reaction=forces[:3*n].reshape(n,3,3)
    xyz=np.column_stack([points,np.zeros(n)])
    moments=np.cross(xyz[:,:,None],reaction,axis=1).sum(axis=0)
    balance=np.vstack([reaction.sum(axis=0),moments])+load[-6:]
    balance[3]-=80*load[-5]
    balance[4]+=80*load[-6]
    work=load.T@solution
    np.testing.assert_allclose(work,displacements.T@forces,rtol=1e-7,atol=1.e-8)
    e.check(residual<1e-6 and np.max(abs(balance))<1e-5 and (work.diagonal()>0).all(),'equilibrium')
    tip_mm=work.diagonal()[:2]/[12.,6.]
    if store:
        np.savez_compressed(store,xy=points,faces=faces,dimensions=sizes,z=np.linspace(0,80,2*steps+1),
                            nodal_mm=displacements.reshape(2*steps+1,n,3,3),reaction=reaction,work=work,
                            loads=load[-6:],tip=solution[-6:],balance=balance)
    return dict(level=level,area=area,elements=len(faces)*steps,dof=len(load),tip_mm=tip_mm.tolist(),
                moment_rotation=float(work[2,2]),residual=residual,max_imbalance=float(abs(balance).max()))

def main():
    e.save('host',e.host())
    prior=archived()
    controls=[]
    for kind in range(5):
        q=[kind,80,90,9]
        ref=80/(E*e.section(np.array([q]))[1,0])
        b=elastic(q,1,0.)
        np.testing.assert_allclose(b['moment_rotation'],ref,rtol=1.e-8,atol=0)
        controls.append(dict(q=q,expected=float(ref),**b))
    e.save('pure_bending',controls)
    results=[]
    a=prior['arm']
    for i,q in zip(a['ids'],a['params']):
        calc=e.evaluate('arm',np.array([q]),'ref',None)[0,1:3]
        entries=[]
        for level in LEVELS:
            row,t=e.timer(lambda:elastic(q,level,NU,e.OUT/f'arm-{i}-{level}.npz'))
            entries.append(dict(**row,**t))
        u=np.array([v['tip_mm'] for v in entries])
        e.check((np.diff(u,axis=0)>-1.e-9).all(),'nested mesh compliance')
        change=abs(u[-1]-u[-2])/u[-1]*100
        results.append(dict(id=i,params=q,beam_mm=calc.tolist(),meshes=entries,
                       change_pct=change.tolist(),beam_error_pct=((calc/u[-1]-1)*100).tolist()))
        e.save('elastic',results)
        print(i,change,results[-1]['beam_error_pct'],flush=True)
    # Refine the independently calculated minimum joint clearance across every motion fixture.
    tests={}
    for turns in (65,257,1025,4097):
        result=motion(np.array(prior['motion']['params']),'ref',None,turns)
        tests[str(turns)]=result['values']
    np.savez_compressed(e.OUT/'resolution.npz',**tests)
    e.check(np.max(np.diff(np.array(list(tests.values()))[:,:,2],axis=0))<1.e-8,'clearance refinement')

if __name__=='__main__':
    main()
