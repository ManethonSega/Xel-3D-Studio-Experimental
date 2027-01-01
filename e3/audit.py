"""Recompute the evidence in a clean checkout before publishing a result."""
import itertools, zipfile, tempfile, io, re
from xml.etree import ElementTree as ET
from models import *
from compare import independent_front,quality
from cover import cover,evaluate_five,BASE
from geometry import stl_read
from manufacture import printable
SYS=('windows-2025','ubuntu-24.04')
OUT3=ROOT/'results'/'E3'
BASELINE=['223fc3e793eaef4994cffffe845bde64f29b2b10','b9b9fcd82d846598a345c7875373495a05fac12a','6444657f9ff1f13f441041986884f5cecf8ad80f']
def read(p):return json.loads(p.read_bytes())
def rows(s,**kw):return [r for r in s if all(r.get(k)==v for k,v in kw.items())]
def one(s,**kw):
    chosen=rows(s,**kw)
    check(len(chosen)==1,kw)
    return chosen[0]
def index():
    runs={};history=[];files=0
    for m in sorted(OUT3.glob('*/run.json')):
        meta=read(m);folder=m.parent
        label=meta['LANE']
        manifest=(folder/'SHA256SUMS').read_text().splitlines()
        names=set()
        for line in manifest:
            expected,name=line.split('  ',1)
            p=folder/name
            check(hashlib.sha256(p.read_bytes()).hexdigest()==expected,p)
            if p.suffix in ('.npz','.zip','.3mf'):
                with zipfile.ZipFile(p) as z:check(z.testzip() is None,p)
            names.add(name);files+=1
        check(names=={p.relative_to(folder).as_posix() for p in folder.rglob('*') if p.is_file() and p.name!='SHA256SUMS'},folder)
        history.append(meta)
        if meta['STATUS']!='success':continue
        for system in SYS:
            d=folder/(label+'-'+system)
            h=read(d/'host.json')
            check(h['sha']==meta['GITHUB_SHA'] and h['run']==meta['GITHUB_RUN_ID'] and len(h['affinity'])==2,h)
            check((d/'commit.txt').read_text().splitlines()==[h['sha'],*BASELINE],d)
        runs[label]=folder
    check(runs['compare']==BASE,'replay must use the exact source archive')
    return runs,history,files

def selection(task,rec):
    q,v=rec['genes'],rec['reference']
    check(len(q)==4096 and len(set(map(tuple,q)))==4096,'uniqueness')
    low,high=BOUNDS[task]
    check((q>=low).all() and (q<=high).all(),'search bounds')
    g=np.flatnonzero(np.min(v[:,4:].round(6),axis=1)>=0)
    f=independent_front(v)
    np.testing.assert_array_equal(g,rec['valid'])
    np.testing.assert_array_equal(f,rec['pareto'])
    # An independent weighted sort reserves the compromise first.
    selected=[]
    for j in (4,0,1,2,3):
        def key(i):
            return round(float(sum(v[i,:4].round(6)/SCALE[task]*WEIGHTS[j])),11),int(i)
        selected.append(int(min((i for i in f if i not in selected),key=key)))
    picks=selected[1:]+selected[:1]
    np.testing.assert_array_equal(picks,rec['picks'])
    return q,v,g,f,picks

def check_catalogues(a,b,comp,refines):
    check(len(comp['trials'])==108 and len(comp['warmup'])==18 and len(comp['quality'])==9 and comp['controls']==17,'search count')
    check(len(refines)==18,'coverage count')
    for task,seed in itertools.product(TASKS,SEEDS):
        pair={}
        for mode in ('adaptive','random'):
            name=f'{task}-{seed}-{mode}.npz'
            with np.load(a/name,allow_pickle=False) as rec,np.load(b/name,allow_pickle=False) as other:
                q,v,g,f,picks=selection(task,rec)
                pair[mode]=(q,v,g,f,picks)
                for key in ('genes','valid','pareto','picks'):np.testing.assert_array_equal(rec[key],other[key])
                check(abs(v-other['reference']).max()<1.e-7,'reference platform drift')
                x=one(refines,task=task,seed=seed,mode=mode)
                revised=cover(task,v,f)
                check(x['picks']==revised and x['params']==q[revised].tolist() and x['original']==picks,'coverage drift')
                score=evaluate_five(task,v,f,picks,revised)
                for k in score:np.testing.assert_allclose(x[k],score[k],rtol=0,atol=1.e-8)
                for k in LANGS:
                    row=one(comp['trials'],task=task,lang=k,seed=seed,mode=mode)
                    data=rec[k]
                    check(np.isfinite(data).all() and abs(data-v).max()<1.e-7,(task,k))
                    check(abs(other[k]-data).max()<1.e-7,'cross-platform drift')
                    check(row['candidates']==digest(q) and row['feasible_hash']==digest(g) and row['pareto_hash']==digest(f),'hash')
                    check(row['picks']==picks and row['params']==q[picks].tolist() and row['feasible']==len(g) and row['pareto']==len(f),'trial records')
                    check(0<row['calc_ms']<=row['ms'] and cover(task,data,f)==revised,'method coverage')
                    np.testing.assert_allclose(row['costs'],v[picks,:4],atol=1.e-7,rtol=0)
                for pick in (picks,revised):
                    fine=evaluate(task,q[pick],'ref',None,True)
                    check(fine[:,4:].min()>=-1.e-7 and abs(fine[:,:4]-v[pick,:4]).max()<.002,'dense check')
        np.testing.assert_array_equal(pair['adaptive'][0][:1024],pair['random'][0][:1024])
        scores=quality(task,pair['adaptive'],pair['random'])
        info=one(comp['quality'],task=task,seed=seed)
        for k in scores:np.testing.assert_allclose(info[k],scores[k],atol=1.e-8,rtol=0)

def check_delivery(d,comp):
    records=read(d/'delivery.json')
    check(len(records)==216,'delivery count')
    rejected=read(d/'rejected.json')
    check(len(rejected)==6 and {(r['task'],r['reverse']) for r in rejected}==set(itertools.product(TASKS,(False,True))),'stale checks')
    for turn,k,task in itertools.product(range(4),LANGS,TASKS):
        row=one(comp['trials'],task=task,lang=k,seed=SEEDS[0],mode='adaptive')
        for phase in ('new','repeat','edit'):
            r=one(records,round=turn,task=task,lang=k,phase=phase)
            check(r['candidate_hash']==row['candidates'] and r['picks']==row['picks'],'language trial')
            check(len(r['layouts'])==5 and r['cad_ms']>0 and abs(r['ms']-r['cad_ms']-r['search_ms']-r['finalist_check_ms'])<1e-6,'stages')
            for i,layout in enumerate(r['layouts']):
                check(layout['reused']==(phase=='repeat' or phase=='edit' and i>0),'wrong cache entry')
                check(layout['volume_error']<.0001 and layout.get('axis_error',0)<.00001,'dimensions')
                delta=abs(layout['volume']-row['costs'][i][0])
                check(delta>1 if phase=='edit' and i==0 else delta<.0001,'unintended change')
    return records

def verify_file(task,q,edit,blob,dest):
    # Reopen actual archived bytes using a fresh CAD process, including both hosts' edits.
    if task=='motion':
        spec,pose=motion_input(q)
        d,_=layout((spec,pose,3. if edit else 2.5,dest,True,blob))
    else:
        dest.write_bytes(blob)
        d=inspect_part(task,q,edit,cq.importers.importStep(str(dest)).val())
    return d['volume']

def verify_plate(z,i,task,record,volume):
    with zipfile.ZipFile(io.BytesIO(z.read(f'{i}/{task}-{i}.3mf'))) as part:
        check(part.testzip() is None,'damaged 3MF')
        xml=ET.fromstring(part.read('3D/3dmodel.model'))
    objs=xml.findall('.//{*}object')
    check(xml.attrib['unit']=='millimeter' and len(objs)==record['solids']==(3 if task=='motion' else 1),'plate')
    total=0.;triangles=0
    for j,obj in enumerate(objs):
        v=np.array([[float(x.attrib[k]) for k in 'xyz'] for x in obj.findall('.//{*}vertex')],dtype=np.float32)
        f=np.array([[int(x.attrib[k]) for k in ('v1','v2','v3')] for x in obj.findall('.//{*}triangle')])
        stl=stl_read(z.read(f'{i}/part{j}.stl'))
        np.testing.assert_array_equal(v[f],stl)
        total+=printable('check',stl,False,write=False)[2]
        triangles+=len(stl)
    check(abs(total-volume)/volume<.003 and triangles==record['final_faces'],'mesh transfer')
    check(record['seconds']>0 and record['grams']>0 and record['layers']>0,'slice')
    check(abs(record['grams']-record['filamentMM']*math.pi*.875**2*1.24/1000)<1.e-8,'mass')
    check(abs(record['grams']*.02-record['material_eur'])<1.e-8,'material cost')
    check(z.read(f'{i}/slicer.txt').decode().splitlines()==record['source'],'slicer log')

def check_samples(d,comp,refines,variant,slices):
    check(len(slices)==15,'incomplete plates')
    with tempfile.TemporaryDirectory() as w:
        dest=Path(w)/'audit.step'
        for task in TASKS:
            row=(one(comp['trials'],task=task,lang='numpy',seed=SEEDS[0],mode='adaptive') if variant=='delivery'
                 else one(refines,task=task,seed=SEEDS[0],mode='adaptive'))
            with zipfile.ZipFile(d/f'{task}-models.zip') as z:
                for i,q in enumerate(row['params']):
                    name=f'{task}-{i}.step'
                    blob=z.read(f'{i}/{name}')
                    vol=verify_file(task,q,False,blob,dest)
                    check(abs(vol-row['costs'][i][0])<.0001,'model reference')
                    plate=one(slices,task=task,index=i)
                    check(plate['id']==row['picks'][i],'slice identification')
                    verify_plate(z,i,task,plate,vol)
                    if variant=='delivery':
                        with zipfile.ZipFile(d/f'{task}-new.zip') as first,zipfile.ZipFile(d/f'{task}-edit.zip') as edit:
                            check(first.read(name)==blob,'wrong source STEP')
                            changed=edit.read(name)
                            check((changed!=blob)==(i==0),'stale STEP bytes')
                            if not i:
                                check(abs(verify_file(task,q,True,changed,dest)-vol)>1,'edited sample')

def load():
    runs,history,count=index()
    comp={};delivery={};extra={};slices={}
    def path(l,o):return runs[l]/(l+'-'+o)
    for system in SYS:
        c=comp[system]=read(path('compare',system)/'compare.json')
        r=extra[system]=read(path('cover',system)/'cover.json')
        check_catalogues(path('compare',system),path('compare',SYS[1-SYS.index(system)]),c,r)
        delivery[system]=check_delivery(path('delivery',system),c)
        for variant in ('delivery','cover'):
            d=path(variant,system)
            plates=slices[system,variant]=read(d/'slices.json')
            check_samples(d,c,r,variant,plates)
        print(system,'verified all search, STEP, STL, 3MF, slicing and stale-data controls',flush=True)
    return runs,history,count,comp,delivery,extra,slices
if __name__=='__main__':load()
