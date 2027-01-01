"""Reopen both hosts' retained models in a separate process, outside timed work."""
import json, tempfile, math, zipfile, re
from pathlib import Path
from xml.etree import ElementTree as ET
import report as data
from geometry import check_solid, check_mesh, stl_read, cq, np, printable
from cases import fixtures, reference, edges
from threads import adaptive

def parse_step(blob,dest):
    dest.write_bytes(blob)
    model=cq.importers.importStep(str(dest)).val()
    data.require(model.isValid(),'unreadable STEP')
    return model

def verify_layout(model,params,edited):
    """Use the untimed law-of-cosines reference for all six bore centres."""
    d,x,y,u,v=reference(params[None,:])['motion'][0]
    pts=[(0.,0.),(d,0.),(x,y),(u,v)]
    w,t=params[-2:]
    solids=sorted(model.Solids(),key=lambda s:s.Center().z)
    data.require(len(solids)==3,'body count')
    aerr=verr=0.
    for j,(a,b) in enumerate(edges):
        r=3. if edited and j==0 else 2.5
        holes=[f for f in solids[j].Faces() if f.geomType()=='CYLINDER']
        data.require(len(holes)==2,'layout bores')
        for q in (a,b):
            c=cq.Vector(*pts[q],j*(t+.5)+t/2)
            face=min(holes,key=lambda f:(f.Center()-c).Length)
            holes.remove(face)
            aerr=max(aerr,(face.Center()-c).Length)
            data.require(abs(face.Area()-2*math.pi*r*t)<1.e-5,'stale bore')
        volume=((params[j+1]+w)*w-2*math.pi*r*r)*t
        verr=max(verr,abs(solids[j].Volume()-volume))
    data.require(aerr<1.e-5 and verr<1.e-5,'layout accuracy')
    return aerr,verr

def samples(o,dest):
    spec=fixtures()
    count=0
    for route in data.routes:
        with zipfile.ZipFile(data.path('matrix',o)/(route+'-links.zip')) as z:
            for name in z.namelist():
                i,j=map(int,Path(name).stem.split('-'))
                params=spec[i,j+1],*spec[i,4:]
                if route in data.routes[:3]:
                    check_solid(parse_step(z.read(name),dest),params)
                else:
                    check_mesh(stl_read(z.read(name)),params,96)
                count+=1
    maxpos=maxvol=0.
    failures=0
    for phase in ('new','edit'):
        with zipfile.ZipFile(data.path('combined',o)/(phase+'.zip')) as z:
            for i in data.ids:
                m=parse_step(z.read(str(i)+'.step'),dest)
                changed=i==data.ids[0] and phase=='edit'
                pos,vol=verify_layout(m,spec[i],changed)
                maxpos,maxvol=max(maxpos,pos),max(maxvol,vol)
                if i==data.ids[0]:
                    try: verify_layout(m,spec[i],not changed)
                    except RuntimeError as err:
                        if str(err)!='stale bore': raise
                        failures+=1
                    else: raise RuntimeError('diameter mismatch accepted')
                count+=1
    data.require(failures==2,'negative controls')
    for (name,level),record in data.stress[o].items():
        with zipfile.ZipFile(data.path('families',o)/(name+'-'+str(level)+'.zip')) as z:
            model=parse_step(z.read(name+'.step'),dest)
            expected=record['records'][0]
            solids=model.Solids()
            data.require(len(solids)==expected['bodies'],'retained body count')
            if name=='threaded':
                fine=[adaptive(s,1e-8)[0] for s in sorted(solids,key=lambda s:s.Center().x)]
                data.verify_pair(fine,data.measurements[o,o,level,False]['fine'])
            else:
                data.require(math.isclose(sum(s.Volume() for s in solids),expected['volume'],rel_tol=1.e-5,abs_tol=.001),name)
            count+=1
    for level in range(2):
        for edit in (False,True):
            with zipfile.ZipFile(data.path('threads',o)/f'threaded-{level}-{int(edit)}.zip') as z:
                m=parse_step(z.read('threaded.step'),dest)
                fine=[adaptive(s,1e-8)[0] for s in sorted(m.Solids(),key=lambda s:s.Center().x)]
                data.verify_pair(fine,data.measurements[o,'rebuilt',level,edit]['fine'])
                count+=1
    folder=data.path('techniques',o)
    verts,faces,volume=printable('link',stl_read((folder/'link.stl').read_bytes()),False,write=False)
    with zipfile.ZipFile(folder/'link.3mf') as z:
        model=ET.fromstring(z.read('3D/3dmodel.model'))
        data.require(model.attrib['unit']=='millimeter','3MF units')
        vs=[[float(v.attrib[k]) for k in 'xyz'] for v in model.findall('.//{*}vertex')]
        fs=[[int(f.attrib[k]) for k in ('v1','v2','v3')] for f in model.findall('.//{*}triangle')]
        np.testing.assert_array_equal(np.array(vs,dtype=np.float32),verts)
        np.testing.assert_array_equal(fs,faces)
        count+=2
    data.require(count==111,'sample coverage')
    print(o,count,'saved models verified',flush=True)
    return [o,count,f'{maxpos:.4g}',f'{maxvol:.4g}',failures]

if __name__=='__main__':
    with tempfile.TemporaryDirectory() as work:
        rows=[samples(o,Path(work)/'example.step') for o in data.systems]
    lines=['# Verification of retained E2 models','',
       'A new process on Linux loaded the examples saved on both operating systems. Each set contains 75 individual links, ten complete linkage layouts, 20 family examples, four thread retests, a separate STL and its matching 3MF. The checks use geometry read from the files. Both deliberate attempts to use the wrong bore diameter must fail on each platform.']
    lines+=data.table(['Source','Models checked','Max bore centre error (mm)','Max link volume error (mm³)','Wrong-diameter cases rejected'],rows)
    lines+=['The error columns apply to the retained five-layout STEP studies, including the edited versions. The audit also checks the STEP and STL link dimensions, validates family body counts and volumes, and matches the recentred STL vertices and triangles to the 3MF mesh.','',
            '[Audit code](../../e2/check_samples.py) · [Results](summary.md)']
    data.publish('verification.md',lines)
    for md in data.out.glob('*.md'):
        for link in re.findall(r'\]\(([^)]+)\)',md.read_text(encoding='utf8')):
            if not link.startswith('https://'): data.require((md.parent/link).exists(),(md,link))
