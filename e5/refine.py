"""Refinement audit by reflection symmetry and exact static condensation of repeated slabs."""
from holdout import e,elastic,designs,np,NU
from elastic import grid,element
from scipy import sparse
from scipy.linalg import cho_factor,cho_solve

def slab(q,level):
    xy,faces,sizes=grid(q,level)
    keep=(xy[faces].min(axis=(1,2))>=-1.e-10)
    take,rev=np.unique(faces[keep].ravel(),return_inverse=True)
    xy,faces,sizes=xy[take],rev.reshape(-1,4),sizes[keep]
    e.check(abs(4*np.prod(sizes,axis=1).sum()-e.section(np.array([q]))[0,0])<1e-7,'quadrant')
    n=len(xy)
    dz=80/(level*4)
    indices=np.hstack([faces+n*j for j in range(3)])
    dof=(3*indices[:,:,None]+np.arange(3)).reshape(len(faces),36)
    ke=[element(round(x,10),round(y,10),dz,NU) for x,y in sizes]
    rows=np.repeat(dof,36,axis=1).ravel()
    cols=np.tile(dof,(1,36)).ravel()
    K=sparse.coo_matrix((np.ravel(ke),(rows,cols)),shape=(9*n,9*n)).tocsr()
    return xy,faces,K

def eliminate(A,B):
    return -cho_solve(cho_factor((A+A.T)*.5),B)

def solve_axis(xy,K,level,axis):
    # The displacement along the load axis is even about both symmetry planes.
    n=3*len(xy)
    mask=np.ones((len(xy),3),bool)
    mask[abs(xy[:,1-axis])<1.e-10,1-axis]=False
    mask[abs(xy[:,axis])<1.e-10,:]=False
    mask[:,axis]=True
    free=np.flatnonzero(mask.ravel())
    d=len(free)
    def block(i,j):
        return K[free+n*i][:,free+n*j].toarray()
    m=eliminate(block(1,1),np.hstack([block(1,0),block(1,2)]))
    midpoints=[m]
    L=block(0,0)+block(0,1)@m[:,:d]
    C=block(0,2)+block(0,1)@m[:,d:]
    R=block(2,2)+block(2,1)@m[:,d:]
    count=1
    while count<4*level:
        m=eliminate(R+L,np.hstack([C.T,C]))
        midpoints.append(m)
        L,C,R=L+C@m[:,:d],C@m[:,d:],R+C.T@m[:,d:]
        count*=2
    e.check(count==4*level,'dyadic refinement')
    pad=np.zeros((n,2))
    pad[axis::3,0]=1
    pad[2::3,1]=xy[:,axis]*(1 if axis else -1)
    pad=pad[free]
    force=np.array([12.,-60.] if axis else [6.,30.])/4
    tip=np.linalg.solve(pad.T@R@pad,force)
    u=np.array([np.zeros(d),pad@tip])
    for m in reversed(midpoints):
        v=np.empty((2*len(u)-1,d))
        v[::2]=u
        v[1::2]=np.hstack([u[:-1],u[1:]])@m.T
        u=v
    full=np.zeros((len(u),n))
    full[:,free]=u
    forces=np.zeros_like(full)
    for i in range(0,len(u)-1,2):
        forces[i:i+3]+=(K@full[i:i+3].ravel()).reshape(3,n)
    residual=max(abs(forces[1:-1,free]).max(),abs(pad.T@forces[-1,free]-force).max())
    e.check(residual<1e-5 and abs((forces*full).sum()-force@tip)<1e-7,'residual')
    return full.reshape(len(u),-1,3),float(force@tip/force[0]),float(residual)

def solve(q,level,path=None):
    xy,faces,K=slab(q,level)
    fields,tip,residual=zip(*(solve_axis(xy,K,level,j) for j in [1,0]))
    if path:
        np.savez_compressed(path,xy=xy,faces=faces,z=np.linspace(0,80,8*level+1),
                            nodal_mm=np.stack(fields,axis=-1),tip_mm=tip,residual=residual)
    return dict(level=level,tip_mm=tip,residual=residual,nodes=len(xy)*(8*level+1))

def run():
    e.save('host',e.host())
    rows=[]
    for i,q in enumerate(designs()):
        key=f'H{i:02}'
        results=[]
        for level in (4,8):
            row,t=e.timer(lambda:solve(q,level,e.OUT/f'{key}-{level}.npz'))
            results.append({**row,**t})
        a,b=[np.array(r['tip_mm']) for r in results]
        e.check((b>=a-1.e-8).all(),'mesh monotonicity')
        rows.append(dict(id=key,params=q,meshes=results,change_pct=(100*(b-a)/b).tolist()))
        e.save('refine',rows)
        print(key,rows[-1]['change_pct'],flush=True)
if __name__=='__main__':run()
