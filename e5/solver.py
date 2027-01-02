"""Section warping estimate calibrated on the eight E4 arms only."""
from pathlib import Path
import sys,json
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'e4'))
from protocol import np,e
from elastic import grid
TRAIN=ROOT/'results/E4/53282716034-1/elastic-ubuntu-24.04/elastic.json'

# Bilinear scalar Laplacian and consistent mass on a rectangular cell.
D=np.array([[1.,-1],[-1,1]])
M=np.array([[2.,1],[1,2]])/6
X,Y,MASS=np.kron(D,M),np.kron(M,D),np.kron(M,M)

def features(q):
    """Two independent shape predictors for the 80 mm prism and 5 mm rigid pad."""
    xy,faces,sizes=grid(q,1)
    n=len(xy)
    dx,dy=sizes.T
    K=np.zeros((n,n))
    B=np.zeros((n,2))
    np.add.at(K,(faces[:,:,None],faces[:,None,:]),(dy/dx)[:,None,None]*X+(dx/dy)[:,None,None]*Y)
    np.add.at(B,faces,(dx*dy)[:,None,None]*(MASS@xy[faces]))
    # Both loads integrate to zero by symmetry. Pin one scalar value to remove the constant mode.
    e.check(abs(B.sum(axis=0)).max()<1.e-8 and np.min(sizes)>0,'section symmetry')
    U=np.linalg.solve(K[1:,1:],B[1:])
    energy=(U*B[1:]).sum(axis=0)[::-1]
    area,ix,iy=e.section(np.array([q]))[:,0]
    I=np.array([ix,iy])
    shear=(energy/I)*(2*1.35)*80*3/(85**3-5**3)
    slenderness=12*I/(area*80**2)
    return np.column_stack([shear,slenderness])

def fit():
    records=json.loads(TRAIN.read_text())
    e.check(len(records)==8,'E4 training cases')
    x=np.array([features(r['params']) for r in records])
    y=np.array([np.array(r['meshes'][-1]['tip_mm'])/r['beam_mm']-1 for r in records])
    def solve(mask):
        beta,_,rank,_=np.linalg.lstsq(x[mask].reshape(-1,2),y[mask].ravel(),rcond=None)
        e.check(rank==2,'fit rank')
        return beta
    idx=np.arange(len(records))
    beta=solve(idx)
    loo=np.array([solve(idx!=i) for i in idx])
    return dict(ids=[r['id'] for r in records],features=x.tolist(),targets=y.tolist(),
                beta=beta.tolist(),leave_one_out=loo.tolist())

def factors(q,beta):
    # Reuse only identical dimensions within a single call, never across timed queries.
    u,rev=np.unique(q,axis=0,return_inverse=True)
    f=np.array([features(row) for row in u])
    out=1+f@np.asarray(beta)
    e.check((out>0).all() and np.isfinite(out).all(),'invalid compliance')
    return out[rev.ravel()]

def correct(sweep,beta):
    inputs=sweep['inputs']
    q=np.column_stack([inputs[:,0],inputs[:,1:4]*5])
    scale=factors(q,beta)
    vals=sweep['values'].copy()
    vals[:,:2]*=scale
    margins=sweep['margins'].copy()
    margins[:,:2]=1.5-vals[:,:2]
    return dict(factors=scale,corrected=vals,corrected_margins=margins)

def one_reading(f,y):
    # Known first reading on each specimen, then predict the four remaining force levels.
    force=f.reshape(-1,5)
    compliance=y.reshape(-1,5)[:,0]/force[:,0]
    return compliance[:,None]*force[:,1:]
