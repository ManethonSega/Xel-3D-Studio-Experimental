"""Revision-bound, data-only local CAD edits and independent STEP evidence."""
import copy
import hashlib
import itertools
import json
import math
from pathlib import Path
import cadquery as cq
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from mechanics import require
from surfaces import single
from manufacture import mesh_of


def digest(obj):
    return hashlib.sha256(json.dumps(obj,sort_keys=True,allow_nan=False,separators=(',',':')).encode()).hexdigest()


def vector(v,n):
    require(isinstance(v,list) and len(v)==n and all(type(x) in (float,int) and abs(x)<=5000 for x in v),'Expected finite local coordinates in mm')
    return tuple(v)


def sketch(op):
    """Explicitly closed planar chain. Preserve analytic edges in the STEP."""
    origin,x,z=[vector(op[k],3) for k in ('origin','x','normal')]
    require(abs(np.dot(x,z))<1e-6 and min(np.linalg.norm(x),np.linalg.norm(z))>.01,'Use orthogonal local axes')
    plane=cq.Plane(origin,x,z)
    point=lambda p:plane.toWorldCoords(vector(p,2))
    start=last=point(op['start'])
    edges=[]
    require(2<=len(op['edges'])<=48,'Supply 2 to 48 profile edges')
    for kind,*pts in op['edges']:
        args=[point(p) for p in pts]
        require(0<len(args)<=12 and (args[-1]-last).Length>1e-5,'Collapsed segment')
        if kind=='line' and len(args)==1: edge=cq.Edge.makeLine(last,args[0])
        elif kind=='arc' and len(args)==2: edge=cq.Edge.makeThreePointArc(last,*args)
        elif kind=='bezier' and len(args)==3: edge=cq.Edge.makeBezier([last]+args)
        elif kind=='spline' and len(args)>=2: edge=cq.Edge.makeSpline([last]+args)
        else: raise ValueError('Unknown profile segment or handle count')
        last=args[-1]
        edges.append(edge)
    require((last-start).Length<1e-6,'Close the profile explicitly')
    wire=cq.Wire.assembleEdges(edges)
    face=cq.Face.makeFromWires(wire)
    require(face.isValid() and face.Area()>.001,'Crossed or degenerate sketch')
    h=vector([op['height']],1)[0]
    require(abs(h)>.01,'Zero extrusion')
    return single(cq.Solid.extrudeLinear(wire,[],plane.zDir*h))


def region(raw):
    a,b=np.array(vector(raw,6),float).reshape(2,3)
    require(np.min(b-a)>.001,'Region needs positive spans')
    return cq.Solid.makeBox(*(b-a),pnt=tuple(a))


def mapped(item,solid):
    shape=item['shape']
    bb=solid.BoundingBox()
    return dict(name=item['name'],part=item.get('part'),id=digest(item),
        source=shape.get('type','bounded CAD'),bounds=[round(getattr(bb,k),4) for k in ('xmin','ymin','zmin','xmax','ymax','zmax')],
        sections=shape.get('sections',[]),profile=shape.get('profile',[]),frame=shape.get('frame','XY'),
        volume=round(solid.Volume(),4),faces=len(solid.Faces()))


def validate(plan):
    s=plan['sculpt']
    require(set(s)<=set('edits locks probes section axis source effect evidence uncertainty scalar dimensions critique round'.split()),'Unknown refinement field')
    require(all(isinstance(s.get(k),str) and 2<=len(s[k].strip())<=360 for k in ('effect','evidence','uncertainty')),'Record effect, evidence view and uncertainty')
    require(s.get('source') in ('user','observed','inferred'),'Identify source')
    forms={f['name']:f for f in plan['forms'] if 'part' in f}
    require(len(s['edits'])<=8 and (s['edits'] or s.get('scalar') is True),'Select one to eight regions or scalar comparison')
    require(len(s.get('locks',[]))<=12 and len(s.get('probes',[]))<=24,'Reduce checks')
    vector([s['section']],1)
    require(s.get('axis','Z') in ('X','Y','Z'),'Choose a section axis')
    for raw in s.get('locks',[]):region(raw)
    require(len(forms)==sum('part' in f for f in plan['forms']),'Ambiguous form identity')
    require(plan.get('parent') or not {'critique','round'}.intersection(s),'Supply parent revision for critique')
    parent_checks(plan,forms)
    for e in dimensions(s):
        require(set(e)<=set('name id set mode tool zone'.split()) and e['name'] in forms,'Unknown or unmounted feature')
        require(e.get('id',digest(forms[e['name']]))==digest(forms[e['name']]),'Stale feature')
        if 'zone' in e:region(e['zone'])
        require(e.get('mode','reshape') in ('reshape','cut','add','replace'),'Unknown edit')
        require(('tool' in e)==(e.get('mode','reshape')!='reshape'),'Specify one construction')
        if 'tool' in e:require(e['tool']['type'] in ('profile31','skin','spine','petal','equation'),'Unsupported tool')
        require(set(e.get('set',{}))<=set('sections type ruled frame curve ribs sides profile relief cage depth subdivide panels walls continuity section across'.split()),'Unsupported surface property')
        require(e.get('set',{}).get('type','skin') in ('skin','spine','petal','silhouette'),'Unknown surface')


def edit(item,ops,locks,final):
    import artwork,reconstruct
    source=item['shape']
    build=lambda op: artwork.form(op,op.get('dimensions',{}))
    shaped=copy.deepcopy(source)
    tool=None
    for e in ops:
        if e.get('set'):
            require(tool is None and 'program' not in source,'Reshape section controls before Boolean edits')
            for k,v in e['set'].items():
                if k=='sections' and isinstance(v,dict):
                    for key,row in v.items():
                        i=int(key)
                        require(0<=i<len(shaped[k]),'Missing section')
                        for field,value in row.items():
                            j=int(field)
                            require(0<=j<6,'Invalid station coordinate')
                            shaped[k][i][j]=vector([value],1)[0]
                else:shaped[k]=v
        if 'tool' in e:
            operand=build(e['tool'])
            if e['mode']=='replace':tool=operand
            else:
                if tool is None:tool=build(shaped)
                tool=single(tool.cut(operand) if e['mode']=='cut' else tool.fuse(operand))
    if tool is None:tool=build(shaped)
    require(tool.isValid() and len(tool.Solids())==1,'Edit separated material')
    if final:
        before=build(source)
        reconstruct.verify_locks(before,tool,dict(locks=locks))
        for e in ops:
            if 'zone' in e:
                area=region(e['zone'])
                a,b=before.cut(area),tool.cut(area)
                if a.Volume()+b.Volume()>1e-5:
                    require(abs(a.Volume()-b.Volume())<1e-5 and a.cut(b).Volume()+b.cut(a).Volume()<1e-5,'Material outside edit region changed')
        return tool,before
    return tool,None


def probes(s,parts):
    rows=[]
    for p in s.get('probes',[]):
        obj=parts[p['part']]
        start,end=[cq.Vector(*vector(p[k],3)) for k in ('start','end')]
        length=(end-start).Length
        require(length>.01,'Probe has no length')
        line=cq.Edge.makeLine(start,end)
        spans=[a.Length() for a in obj.intersect(line).Edges()]
        if p['mode']=='empty':ok=sum(spans)<1e-5
        elif p['mode']=='solid':ok=sum(spans)>=length-1e-5
        else:
            require(p['mode']=='wall' and 0<p['min']<length,'Specify a wall minimum')
            ok=bool(spans) and min(spans)>=p['min']
        require(ok,'Failed fitted '+p['mode']+' probe on '+p['part'])
        rows.append(dict(p,materialMM=spans))
    return rows


def section(mesh,axis,h):
    tri=np.concatenate(list(mesh.values()))
    v=tri[:,:,axis]-h
    tri=tri[(v.min(1)<=0)&(v.max(1)>0)]
    points=[[] for _ in tri]
    for i in range(3):
        a,b=tri[:,i],tri[:,(i+1)%3]
        mask=(a[:,axis]>h)!=(b[:,axis]>h)
        span=b[mask]-a[mask]
        q=a[mask]+span*((h-a[mask,axis])/span[:,axis])[:,None]
        for j,p in zip(np.flatnonzero(mask),np.delete(q,axis,axis=1)):points[j].append(p)
    return np.asarray(points).reshape(-1,2,2)


def evidence(plan,active,step):
    import artwork
    s=plan['sculpt']
    obj=cq.importers.importStep('Assembly.step').solids().vals()
    require(obj and all(part.isValid() for part in obj),'STEP did not reopen as valid solids')
    actual={'Assembly':mesh_of(cq.Compound.makeCompound(obj))}
    frame=np.array(list(itertools.product(*active.bounds.T))).reshape(1,8,3)
    a='XYZ'.index(s.get('axis','Z'))
    h=s['section']
    sheet=Image.new('RGB',(1260,912),'#f4f8f7')
    pen=ImageDraw.Draw(sheet)
    font=ImageFont.load_default(size=18)
    def title(x,y,t):pen.text((x+14,y+8),t,fill='#14373a',font=font)
    def tile(mesh,i,label,eye):
        x,y=i%3*420,i//3*456
        pic=artwork.pose(mesh,dict.fromkeys(mesh,'#638891'),eye,414,frame=frame)[0]
        sheet.paste(pic,(x+3,y+35))
        title(x,y,label)
    eye=plan.get('eye',[1.2,-1.7,1])
    tile(actual,0,'Assembled STEP',eye)
    tile(actual,1,'Elevation',[0,-1,0])
    tile(actual,2,'Plan',[0,0,1])
    tile(actual,3,'Side',[1,0,0])
    before=dict(active.mesh,**active.before)
    b=np.delete(active.bounds,a,axis=1)
    def lines(mesh,x,color):
        segments=section(mesh,a,h)
        for seg in (segments-b.mean(0))*[370/(b[1]-b[0]).max(),-370/(b[1]-b[0]).max()]+[x+210,695]:
            pen.line(list(map(tuple,seg)),fill=color,width=2)
        return len(segments)
    for raw in s.get('locks',[]):
        lo,hi=np.asarray(raw).reshape(2,3)
        if lo[a]<=h<=hi[a]:
            xy=(np.delete(np.array([lo,hi]),a,axis=1)-b.mean(0))*[370/(b[1]-b[0]).max(),-370/(b[1]-b[0]).max()]+[630,695]
            pen.rectangle([*xy.min(0),*xy.max(0)],fill='#f5dfb1',outline='#90630e')
    title(420,456,'Exterior section  /  orange before, teal after')
    lines(before,420,'#d67539')
    lines(active.mesh,420,'#087269')
    title(840,456,'STEP section  /  '+ 'XYZ'[a]+' = '+str(h)+' mm')
    count=lines(actual,840,'#14373a')
    require(count>0,'Choose a section crossing the assembled STEP')
    radius=float(np.ptp(active.bounds,axis=0)[a])*.05
    samples=[section_stats(actual,a,round(h+c*radius,5)) for c in (-1,0,1)]
    sheet.save('Geometry.png')
    return dict(step=step,image=hashlib.sha256(Path('Geometry.png').read_bytes()).hexdigest(),solids=len(obj),
        camera=eye,sectionSegments=count,checks=active.checks,features=active.features,
        transaction=s,review='pending',unit='mm',samples=samples,cameraKey=camera(plan),parent=plan.get('parent'))


def dimensions(s):
    """Resolve named, bounded local dimensions. No input is executable."""
    fields=s.get('dimensions',{})
    require(isinstance(fields,dict) and len(fields)<=48,'Use up to 48 linked dimensions')
    values={}
    visiting=set()
    def get(name):
        require(isinstance(name,str) and name in fields,'Missing dimension '+str(name))
        if name in values:return values[name]
        require(name not in visiting,'Cyclic dimension at '+name)
        visiting.add(name)
        entry=fields[name]
        unit=entry['unit']
        require(unit in ('mm','deg','ratio','count'),'Unknown unit for '+name)
        lo,hi=vector(entry['bounds'],2)
        require(lo<=hi,'Conflicting bounds for '+name)
        if 'value' in entry:
            require(set(entry)=={'value','unit','bounds'},'Conflicting definition for '+name)
            value=vector([entry['value']],1)[0]
        else:
            require(set(entry)=={'expr','unit','bounds'},'Invalid expression for '+name)
            op,l,r=entry['expr']
            a,u=get(l)
            b,v=get(r)
            scalar=('ratio','count')
            if op in ('+','-') and u==v==unit:
                value=a+b if op=='+' else a-b
            elif op=='*' and ((u in scalar and unit==v) or (v in scalar and unit==u)):
                value=a*b
            elif op=='/' and b!=0 and ((v in scalar and unit==u) or (u==v and unit in scalar)):
                value=a/b
            else:
                raise ValueError(f'Cannot use {l} ({u}) {op} {r} ({v}) for {name} ({unit})')
        require(lo<=value<=hi,f'{name} = {value} {unit} outside [{lo}, {hi}]')
        if unit=='count':
            require(value==int(value) and value>=1,'Expected a positive whole count for '+name)
            value=int(value)
        visiting.remove(name)
        values[name]=value,unit
        return values[name]
    for k in fields:get(k)
    def walk(v,path):
        if isinstance(v,dict) and set(v)=={'dim'}:
            value,unit=get(v['dim'])
            key=path[-1]
            kinds={'ribs':'count','sides':'count','repeat':'count','depth':'ratio','width':'ratio',
                   'height':'mm','turns':'ratio','phase':'ratio','walls':'mm'}
            kind=kinds.get(key)
            if 'sections' in path:kind='deg' if str(key)=='5' else 'mm'
            elif any(k in path for k in ('origin','edges','start','zone','walls')):kind='mm'
            require(kind==unit,'Wrong unit or unsupported linked property '+str(key))
            return value
        if isinstance(v,list):return [walk(x,path+[i]) for i,x in enumerate(v)]
        if isinstance(v,dict):return {k:walk(x,path+[k]) for k,x in v.items()}
        return v
    return walk(s['edits'],[])


def camera(plan):
    return digest([plan['bounds'],plan.get('eye',[1.2,-1.7,1]),plan.get('roll',0),plan['direction']['views']])


def parent_checks(plan,forms):
    s=plan['sculpt']
    if not plan.get('parent'):return
    raw=Path('Parent.json').read_bytes()
    require(hashlib.sha256(raw).hexdigest()==plan['parent'],'Stale parent study')
    prior=json.loads(raw)
    require(camera(prior)==camera(plan) and prior.get('reference')==plan.get('reference'),
            'Camera or reference changed. Preserve the previous result and start a fresh baseline')
    old=prior.get('sculpt',{})
    for k in ('locks','probes'):
        require(all(v in s.get(k,[]) for v in old.get(k,[])),'Restore protected '+k)
    require(prior.get('empty',[])==plan.get('empty',[]),'Restore reserved spaces')
    original=prior.get('sourceForms',prior['forms'])
    require(len(original)==len(plan['forms']) and sorted(map(digest,original))==sorted(map(digest,plan['forms'])),
            'Source geometry changed. Re-select the parent or start a new baseline')
    for edit in s['edits']:
        edit.setdefault('id',digest(forms[edit['name']]))
    if 'critique' in s:
        row=s['critique']
        require(set(row)=={'step','image','defect','prediction'} and
                all(isinstance(row[k],str) and 2<=len(row[k])<=320 for k in ('defect','prediction')),
                'Identify the defect and expected difference')
        for k in ('step','image'):
            require(isinstance(row[k],str) and len(row[k])==64 and all(c in '0123456789abcdef' for c in row[k]),'Invalid evidence identifier')
    if 'round' in s:
        require(type(s['round'])==int and s['round']==old.get('round',0)+1<=3 and 'critique' in s,
                'Recheck the correction round and evidence')


def section_stats(mesh,axis,h):
    segments=section(mesh,axis,h)
    if not len(segments):return dict(at=h,segments=0)
    pts=segments.reshape(-1,2)
    return dict(at=h,segments=len(segments),span=np.ptp(pts,axis=0).round(4).tolist(),
                perimeter=round(float(np.linalg.norm(segments[:,1]-segments[:,0],axis=1).sum()),4))
