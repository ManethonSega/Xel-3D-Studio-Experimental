"""Recompute the E2 tables from committed Git records, without the CAD dependencies."""
import json, hashlib, zipfile, math, itertools
from pathlib import Path
from statistics import median
root=Path(__file__).resolve().parents[1]
out=root/'results'/'E2'
systems=['windows-2025','ubuntu-24.04']
langs=['xel','python','numpy','go','rust','blood']
labels=['Xel control','Python','NumPy','Go','Rust','Blood']
routes=['occt','cadquery','build123d','manifold','cgal']
names=['OCCT','CadQuery','build123d','Manifold','CGAL']
families=['bracket','vent','threaded','gear','iris','flex','lamp','weave','assembly','packdock']
familynames=['Bracket','Vent panel','Screw and nut','Planetary set','Iris','Flexible element','Sculpted lamp body','Woven panel','Repeated assembly','PackDock study']
def read(p): return json.loads(p.read_bytes())
def require(cond,why):
    if not cond: raise RuntimeError(why)
def num(x): return f'{x:.2f}'
def saving(a,b): return 100*(1-b/a)
def pct(a,b): return f'{saving(a,b):.1f}%'
def subset(rows,**filters): return [r for r in rows if all(r.get(k)==v for k,v in filters.items())]
def med(rows,key='ms',**filters):
    vals=[r[key] for r in subset(rows,**filters) if r['round']!=0]
    require(len(vals)==3 and all(math.isfinite(x) and x>=0 for x in vals),(key,filters,vals))
    return median(vals)
def table(header,rows):
    return ['','| '+' | '.join(header)+' |','|'+'---|'*len(header)]+['| '+' | '.join(str(v) for v in row)+' |' for row in rows]+['']
def publish(name,lines): (out/name).write_text('\n'.join(lines)+'\n',encoding='utf8')
runs={}
history=[]
files=zips=0
for p in sorted(out.glob('*/run.json')):
    folder=p.parent
    meta=read(p)
    lane=meta['LANE']
    history.append([folder.name,lane,meta['STATUS'],'[data]('+folder.name+'/)', '[job](https://github.com/ManethonSega/Xel-3D-Studio-Experimental/actions/runs/'+meta['GITHUB_RUN_ID']+')'])
    manifest=set()
    for row in (folder/'SHA256SUMS').read_text().splitlines():
        checksum,name=row.split('  ',1)
        manifest.add(name)
        f=folder/name
        require(hashlib.sha256(f.read_bytes()).hexdigest()==checksum,name)
        files+=1
        if f.suffix in ('.zip','.3mf'):
            with zipfile.ZipFile(f) as z: require(z.testzip() is None and len(z.namelist())>0,name)
            zips+=1
    require(manifest=={f.relative_to(folder).as_posix() for f in folder.rglob('*') if f.is_file() and f.name!='SHA256SUMS'},folder)
    if meta['STATUS']!='success': continue
    for osname in systems:
        d=folder/(lane+'-'+osname)
        h=read(d/'host.json')
        require(h['sha']==meta['GITHUB_SHA'] and h['run']==meta['GITHUB_RUN_ID'] and len(h['affinity'])==2,h)
        require((d/'commit.txt').read_text().splitlines()==[h['sha'],(root/'e1/tree').read_text().strip(),'b9b9fcd82d846598a345c7875373495a05fac12a'],d)
    runs[lane]=folder
def path(k,o): return runs[k]/(k+'-'+o)
def records(k,o,f): return read(path(k,o)/(f+'.json'))
def rlink(k,o,f): return str((path(k,o)/f).relative_to(out))
def times(k,o,arm='pool-reuse',phase='new'):
    return med(combined[o],arm=arm,phase=phase,lang=k)
def e1(k,o): return med(replays[o],key='wall_ms',engine=k)

matrix={}; budgets={};replays={}; combined={};tech={};stress={}
original=read(root/'results/53174702687-1/E1-ubuntu-24.04/selection.json')
e1data=original['outcome']
ids=e1data['selected']
for o in systems:
    matrix[o]=q=records('matrix',o,'matrix')
    require(records('matrix',o,'decision')==e1data,'E1 decision drift')
    require(len(q)==120,'matrix size')
    for lang,route in itertools.product(langs,routes):
        samples=subset(q,lang=lang,route=route)
        require(sorted(r['round'] for r in samples)==list(range(4)),'missing cell')
        for s in samples:
            require(s['selected']==ids and s['links']==15 and s['max_sag_mm']<.004,'layout or resolution drift')
            require(s['error_mm3']<(1e-5 if route in routes[:3] else .25),'volume')
            require(set(s['numerical_error'])=={'geometry','beam','motion','clearance'},'missing operation')
            require(all(0<=v<=dict(geometry=1e-8,beam=1e-11,motion=1e-9,clearance=1e-9)[k] for k,v in s['numerical_error'].items()),'numerical mismatch')
    for route in routes:
        with zipfile.ZipFile(path('matrix',o)/(route+'-links.zip')) as z:
            ext='.step' if route in routes[:3] else '.stl'
            require(set(z.namelist())=={str(i)+'-'+str(j)+ext for i in ids for j in range(3)},'link archive')
    budgets[o]=b=records('matrix',o,'budgets')
    replays[o]=records('matrix',o,'e1-replay')
    require(len(replays[o])==24 and all(s['selected']==ids for s in replays[o]),'E1 replay')
    for k in langs:
        require(all(0<=r['error_mm']<=.01 and r['poses']==65 for r in b[k]['target_01mm']),'accuracy')
        require(all(0<=r['admitted']<=r['processed']<=1000 for r in b[k]['fixed_50ms']),'throughput')
    tech[o]=t=records('techniques',o,'techniques')
    require(len(t)==28 and {(x['id'],x['level']) for x in t}==set(itertools.product(range(1,15),[0,1])),'technique omissions')
    for x in t:
        if x['id']==13:
            require(len(x['records'])==20 and set(x['route_ms'])==set(routes),'engine coverage')
            continue
        require(len(x['records'])==8,x['title'])
        for arm,key in [('trial','trial_ms'),('control','control_ms')]:
            require(med(x['records'],variant=arm)==x[key],x['title'])
        for i in range(4):
            a,c=subset(x['records'],round=i)
            def same(u,v):
                if isinstance(u,list): return len(u)==len(v) and all(same(m,n) for m,n in zip(u,v))
                return u==v if isinstance(u,str) else math.isclose(u,v,abs_tol=1.e-5,rel_tol=1.e-10)
            require(same(a['output'],c['output']),x['title'])
    combined[o]=tr=records('combined',o,'combined')
    configs={(k,arm,phase,r) for k in langs for arm in (['original','pool-reuse']+(['profile','serial-reuse'] if k=='numpy' else []))
             for phase in ['new','repeat','edit'] for r in range(4)}
    require(len(tr)==168 and {(s['lang'],s['arm'],s['phase'],s['round']) for s in tr}==configs,'combined coverage')
    for s in tr:
        require(s['selected']==ids and len(s['layouts'])==5,'combined IDs')
        reuse={'new':0,'repeat':5,'edit':4}[s['phase']] if s['arm'].endswith('reuse') else 0
        require(s['reused']==reuse,'cache')
        for j,r in enumerate(s['layouts']):
            require(r['volume_error']<1e-5 and r['axis_error']<1e-5,'layout')
            design=original['designs'][j]
            require(design['id']==ids[j],'design order')
            _,a,b,c,w,t0=design['parameters']
            expected=((a+b+c+3*w)*w-6*math.pi*2.5**2)*t0
            if j==0 and s['phase']=='edit':expected-=2*math.pi*(3.**2-2.5**2)*t0
            require(abs(r['volume']-expected)<1e-5,'independent analytical check')
    stress[o]={}
    family_rows=records('families',o,'families')
    require(len(family_rows)==20,'family count')
    for s in family_rows:
        key=(s['name'],s['level'])
        require(len(s['records'])==8 and s['edited']['build_ms']>0 and abs(s['edited']['volume']-s['records'][0]['volume'])>1e-6,key)
        require(med(s['records'],cached=True)==s['reuse_ms'] and med(s['records'],cached=False)==s['control_ms'],key)
        stress[o][key]=s
    require(set(stress[o])==set(itertools.product(families,range(2))),'family omissions')
def closevol(x,y):return math.isclose(x,y,rel_tol=1.e-5,abs_tol=.001)
def verify_pair(left,right):
    require(len(left)==len(right)==2,'screw and nut required')
    require(all(closevol(x,y) for x,y in zip(left,right)) and closevol(sum(left),sum(right)),(left,right))
measurements={}
for o in systems:
    records_t=records('threads',o,'threads')
    require(len(records_t)==8,'thread coverage')
    for r in records_t:
        key=o,r['source'],r['level'],r['edit']
        require(key not in measurements,key)
        measurements[key]=r['step']
        for target in ['step']+(['model'] if 'model' in r else []):
            value=r[target]
            require(len(value['fine'])==2 and all(abs(x-y)<.002 for x,y in zip(value['fine'],value['coarse'])),key)
        if 'model' in r:
            verify_pair(r['model']['fine'],r['step']['fine'])
            ref=stress[o]['threaded',r['level']]
            entry=ref['edited'] if r['edit'] else ref['records'][0]
            require(entry['parameters']==r['parameters'],key)
            require(closevol(sum(r['step']['default']),entry['volume']),('reproduce original measurement',key))
        else:
            require(r['source'] in systems and not r['edit'],key)
    for l in range(2):
        for origin in systems:
            verify_pair(measurements[o,origin,l,False]['fine'],measurements[o,'rebuilt',l,False]['fine'])
for k in stress[systems[0]]:
    a,b=[stress[o][k] for o in systems]
    for j,(ref,other) in enumerate(zip(a['records']+[a['edited']],b['records']+[b['edited']])):
        require(ref['bodies']==other['bodies'],k)
        if k[0]=='threaded':
            # Integrate each solid adaptively at the same pass criteria used for all families.
            verify_pair(*(measurements[o,'rebuilt',k[1],j==8]['fine'] for o in systems))
        else: require(closevol(ref['volume'],other['volume']),k)
lines=['# E2 · Screw and nut volume audit','',
       'The [first cross-platform review](https://github.com/ManethonSega/Xel-3D-Studio-Experimental/actions/runs/53183942393) flagged the default three-turn screw and nut volume. Reopening the file on the same host had passed. The original measurements are preserved below and in the family logs.',
       '', 'Each host reopened both original STEP archives. Both hosts also regenerated all four cases, including the two edits, from the same dimensions. Each body was measured using OCCT adaptive volume integration at requested relative precisions of 0.000001 and 0.00000001. The two estimates must differ by less than 0.002 mm³ per body. The tighter estimate is compared between systems separately for screw, nut and total with the original relative tolerance of 0.00001 or absolute tolerance of 0.001 mm³. The new measurements are outside the original timing window.',
       '', '## Generated on each system','',
       'Volumes and absolute differences are in mm³. Links in the adaptive columns contain the regenerated STEP models. A difference in a default numerical volume estimate alone does not establish a dimensional fault.']
rows=[]
for l,edit in itertools.product(range(2),(False,True)):
    raw_vol=[];fine=[];links=[]
    for o in systems:
        x=stress[o]['threaded',l]
        raw_vol.append((x['edited'] if edit else x['records'][0])['volume'])
        fine.append(sum(measurements[o,'rebuilt',l,edit]['fine']))
        links.append('['+f'{fine[-1]:.7f}'+']('+rlink('threads',o,f'threaded-{l}-{int(edit)}.zip')+')')
    rows.append([str([3,8][l])+' turns',3.25 if edit else 3.0,*[f'{x:.7f}' for x in raw_vol],f'{abs(raw_vol[0]-raw_vol[1]):.7g}',
                 'Pass' if closevol(*raw_vol) else 'Fail',*links,f'{abs(fine[0]-fine[1]):.7g}','Pass' if closevol(*fine) else 'Fail'])
lines+=table(['Case','Pitch (mm)','Win default','Linux default','Difference','Default','Win adaptive','Linux adaptive','Difference','Adaptive'],rows)
lines+=['## Cross-read of original STEP files','',
        'Each row refers to one archived file evaluated by both readers. The elapsed time covers two adaptive integrations of both bodies.']
rows=[]
for origin,l in itertools.product(systems,range(2)):
    a,b=[measurements[o,origin,l,False] for o in systems]
    verify_pair(a['fine'],b['fine'])
    rows.append([origin,[3,8][l],*[f"{sum(s['fine']):.7f}" for s in (a,b)],num(a['integration_ms']),num(b['integration_ms'])])
lines+=table(['Source','Turns','Win read (mm³)','Linux read (mm³)','Win (ms)','Linux (ms)'],rows)
lines+=['[Source](../../e2/threads.py) · '+ ' · '.join('['+o+']('+rlink('threads',o,'threads.json')+')' for o in systems)+' · [Summary](summary.md)']
publish('threads.md',lines)
def tr(o,i,l=1):return subset(tech[o],id=i,level=l)[0]
for o in systems:
    require(all(x['rebuilt']==2 and x['verified']==150 for x in subset(tr(o,3)['records'],variant='trial')),'incremental')
    require(stress[o]['vent',1]['records'][0]['parameters']['holes']==1000,'vent')
    require(stress[o]['assembly',1]['records'][0]['bodies']==150,'assembly')
lines=['# E2 · Same work on six numerical implementations and five geometry routes','',
       'Each cell is the median of three measured runs in milliseconds. One initial round is retained separately. The five selected designs are identical to E1. Each cell builds and reopens 15 individual links. The placement and assembly timings are in [the combined study](summary.md).',
       '', 'Compare STEP paths with one another and STL paths with one another. Each implementation runs the numerical front end and passes dimensions into the same five adapters. This test makes no claim that any of these languages implements a complete CAD kernel.']
for o in systems:
    q=matrix[o]
    lines+=['','## '+o,'','### From 1,000 candidates through 15 checked files']
    rows=[]
    for k,label in zip(langs,labels):
        rows.append([label]+[num(med(q,lang=k,route=r)) for r in routes]+[num(e1(k,o))])
    lines+=table(['Front end','OCCT STEP','CadQuery STEP','build123d STEP','Manifold STL','CGAL STL','E1 assembly replay¹'],rows)
    lines+=['¹ The E1 replay writes five assembled layouts. Its different file count excludes it from direct comparisons with the 15-file cells.','','### Geometry stages pooled across the six front ends']
    rows=[]
    for r,label in zip(routes,names):
        trials=[s for s in subset(q,route=r) if s['round']]
        fields=['build_ms','write_ms','reopen_ms','verify_ms']
        rows.append(['['+label+']('+rlink('matrix',o,r+'-links.zip')+')',*[num(median(s[k] for s in trials)) for k in fields],
            num(median(sum(s[k] for k in fields) for s in trials)),f"{max(s['error_mm3'] for s in trials):.3g}",f"{max(s['max_sag_mm'] for s in trials):.6g}"])
    lines+=table(['Link samples','Build','Write','Reopen','Validate','Total','Max volume error (mm³)','Max chord sag (mm)'],rows)
    lines+=['### Equal resources, time and accuracy','', 'The batch columns show numerical time in ms. The throughput test includes independent verification in sets of ten. A count of 1,000 means the catalogue ran out. The 0.01 mm test refines paths for 100 designs.']
    rows=[]
    for k,label in zip(langs,labels):
        b=budgets[o][k]
        rows.append([label,*[num(med(b['batches'],n=n)) for n in (10,100,1000)],int(med(b['fixed_50ms'],'processed')),int(med(b['fixed_50ms'],'admitted')),num(med(b['target_01mm'])),f"{max(v['error_mm'] for v in b['target_01mm']):.6f}"])
    lines+=table(['Method','10','100','1,000','Checked in 50 ms','Admitted','Time to target (ms)','Error (mm)'],rows)
    lines+=['[Raw matrix]('+rlink('matrix',o,'matrix.json')+') · [Budget tests]('+rlink('matrix',o,'budgets.json')+') · [E1 replay]('+rlink('matrix',o,'e1-replay.json')+')']
publish('matrix.md',lines)

def pairtime(o,i,k,level=1):
    return [med(tr(o,i,level)['records'],k,variant=arm) for arm in ('control','trial')]
def measure(o,i,l=1):return pairtime(o,i,'ms',l)
def summary(a,b):return [num(a),num(b),pct(a,b)]
def paired(rows,title,unit='ms'):
    return table([title,*[f'{s} {v}' for s in ('Win','Linux') for v in ('base '+unit,'trial '+unit,'saved')]],rows)
def techrow(label,fn):return [label,*[val for o in systems for val in summary(*fn(o))]]
def cad(o,arm,phase='new'):
    return med(combined[o],'cad_ms',lang='numpy',arm=arm,phase=phase)
def workflow(o,phase,k='numpy'):return [times(k,o,arm,phase) for arm in ('original','pool-reuse')]
def pre(o):return pairtime(o,10,'preview_ms')
def peak(o):return pairtime(o,12,'peak_mib')
def assemble(o):return [cad(o,a) for a in ('original','pool-reuse')]
def memo(o,i=12):return pairtime(o,i,'increment_mib')
def use(o,i,l=1):return tr(o,i,l)['records']
levels=['Smaller workload','Larger workload']
loads=[('2 links','6 links'),('9 requests','24 requests'),('12 parts','150 parts'),('6 links','24 links'),
       ('4 bores','16 bores'),('6 edges','16 edges'),('5 depths','18 depths'),('6 parts','24 parts'),
       ('2 pairs','10 pairs'),('15 mm radius','40 mm radius'),('15 parts','150 parts'),('30 meshes','150 meshes'),
       ('64 segments','128 segments'),('6 files','24 files')]
lines=['# E2 · Optimisation experiments','',
       'Times include the checks in each experiment. A negative saving means a slowdown. The paired trials alternate order. Each number is the median of three measured runs after one warm-up. Test 01 measures the overhead of the profiler itself. Test 13 compares five routes in a separate table. Test 15 combines compatible changes in an end-to-end job.']
for level in range(2):
    rows=[]
    for i in range(1,15):
        if i==13:continue
        rows.append(techrow(tr(systems[0],i,level)['title']+' ('+loads[i-1][level]+')',lambda o:measure(o,i,level)))
    lines+=['','## '+levels[level]]+paired(rows,'Experiment')
lines+=['## Separate build, preview and memory measurements','',
    'The edit touches one plate and its pin. All 150 components are verified in both arms. The preview changes tessellation during interaction. Its exported mesh matches the full-resolution control byte for byte. Test 10 times mesh creation, excluding display and input latency.']
rows=[techrow(label,lambda o:pairtime(o,i,k)) for label,i,k in [
    ('03 Rebuild only',3,'build_ms'),('08 STEP writer',8,'write_ms'),('08 STEP reader',8,'read_ms'),
    ('10 Preview mesh only',10,'preview_ms'),('12 Mesh processing only',12,'processing_ms')]]
lines+=paired(rows,'Larger workload')
rows=[techrow('12 Peak sampled RSS',peak),techrow('12 Increase above ready state',memo)]
lines+=paired(rows,'150 meshes','MiB')
lines+=['Memory is sampled after each binary STL is prepared in an isolated worker. The process already holds the interpreter, CAD libraries and master mesh before the incremental measurement starts. Sub-sample peaks may be missed. The total time for 12 includes worker startup.','','## 13 · Alternative geometry paths','',
        'One two-bore link per run. Segment counts apply to the mesh routes. The STEP routes keep analytic circles.']
rows=[]
for o,l in itertools.product(systems,range(2)):
    t=tr(o,13,l)
    for k in routes: require(med(t['records'],route=k)==t['route_ms'][k],k)
    rows.append([o,loads[12][l],*[num(t['route_ms'][k]) for k in routes]])
lines+=table(['System','Mesh resolution',*[n+(' STEP' if i<3 else ' STL') for i,n in enumerate(names)]],rows)
lines+=['## 15 · Combined workflow','',
        'All six implementations perform numerical screening, selection and CAD verification. The results below use the same NumPy front end for both arms. See [all six comparisons and the two serial controls](summary.md).']
lines+=paired([techrow(phase.title(),lambda o:workflow(o,phase)) for phase in ('new','repeat','edit')],'Five layouts')
for o in systems:
    lines+=['['+o+' paired data]('+rlink('techniques',o,'techniques.json')+') · [Profile]('+rlink('techniques',o,'profile-1.txt')+') · [STL]('+rlink('techniques',o,'link.stl')+') · [3MF]('+rlink('techniques',o,'link.3mf')+')','']
publish('techniques.md',lines)

lines=['# E2 · Ten design families','','See the [helical volume audit](threads.md) for a cross-platform measurement discrepancy, the retained default measurements and the adaptive integration results.','',
       'Each size has four full builds and four repeats including one warm-up for each. The repeat writes saved STEP bytes and reopens the file for checks. A separate edit forces a rebuild. The edited time is one observation. All times are in milliseconds. Each linked ZIP contains the original STEP example for that case.',
       '', 'These fixtures test geometric complexity and file exchange. The planetary teeth are simplified, the iris is a static assembly, and the PackDock model is a tray and dock study. These trials do not establish strength, gearing, fit, printability or physical function.']
for o in systems:
    rows=[]
    for (f,label),l in itertools.product(zip(families,familynames),range(2)):
        record=stress[o][f,l]
        sample=record['records'][0]
        archive=f+'-'+str(l)+'.zip'
        with zipfile.ZipFile(path('families',o)/archive) as z:
            require(z.namelist()==[f+'.step'] and z.getinfo(f+'.step').file_size==sample['bytes'],archive)
        info=', '.join(k.replace('_',' ')+' '+str(v) for k,v in sample['parameters'].items() if k not in ('linear_deflection_mm','peak_strain'))
        rows.append(['['+label+']('+rlink('families',o,archive)+')',info,sample['bodies'],*summary(record['control_ms'],record['reuse_ms']),num(record['edited']['ms'])])
    lines+=['','## '+o]+table(['STEP','Parameters','Bodies','New','Repeat','Saved','Edited once'],rows)+['[Raw results]('+rlink('families',o,'families.json')+')']
publish('families.md',lines)

for o in systems:
    for ph in ('new','edit'):
        with zipfile.ZipFile(path('combined',o)/(ph+'.zip')) as z:
            require(set(z.namelist())=={str(i)+'.step' for i in ids},ph)
    for i in (0,1):
        for rec in use(o,10,i):
            require(rec['preview_sag_mm']<.25 and rec['final_sag_mm']<.01,'preview')
        for s in use(o,13,i):
            require(s['max_sag_mm']<.004,'radial sag')
    for s in combined[o]:
        require([v['reused'] for v in s['layouts']]==[i>=5-s['reused'] for i in range(5)],'cache hit identity')
def describe(fn):
    return ' and '.join(pct(*fn(o))+' on '+s for o,s in zip(systems,['Windows','Linux']))
phases=['new','repeat','edit']
lines=['# Experimental Run E2 · Speed at the same checked outcome','',
       '[Full matrix and time budgets](matrix.md) · [15 optimisation tests](techniques.md) · [Ten design families](families.md) · [Model audit](verification.md) · [Thread discrepancy](threads.md) · [Protocol and reproduction](../../e2/README.md) · [E1 results](../53174702687-1/README.md)','',
       '**Start with the CAD workflow.** With NumPy held constant, constructing the holes in the profile, using two workers and reusing unchanged STEP data saved '+describe(lambda o:workflow(o,'new'))+' for new layouts. Repeating the request saved '+describe(lambda o:workflow(o,'repeat'))+'. Changing one layout saved '+describe(lambda o:workflow(o,'edit'))+'. Each comparison includes a fresh numerical search and verification of every STEP file.',
       '', 'Both systems reproduced E1’s '+str(len(e1data['feasible']))+' feasible designs, '+str(len(e1data['pareto']))+' Pareto candidates and five selected IDs ('+', '.join(map(str,ids))+'). All 30 implementation and geometry pairs ran on each system. CAD and mesh routes have separate accuracy criteria. The 15 experiments run where their operations apply. The 150-component edit and the ten design families are separate tests.',
       '','## Same process, same five checked STEP layouts','',
       'Each time is a median in ms over three measured trials after one warm-up. Each run screens 1,000 designs. A repeat keeps all five outputs. An edit changes both lower-link bores on the first design from 5 to 6 mm diameter and keeps four outputs. The original arm rebuilds all five every time. Savings use each row’s own original time.']
for o in systems:
    rows=[]
    for k,label in zip(langs,labels):
        rows.append([label,*[v for phase in phases for v in summary(*workflow(o,phase,k))]])
    lines+=['','### '+o]+table(['Implementation',*[p.title()+' '+v for p in phases for v in ['base','combined','saved']]],rows)
    lines+=['[Raw data]('+rlink('combined',o,'combined.json')+') · [Five initial STEP files]('+rlink('combined',o,'new.zip')+') · [Five edited STEP files]('+rlink('combined',o,'edit.zip')+')']
lines+=['','## Which changes helped with NumPy?','',
        'The profile arm extrudes a sketch with both holes. Serial reuse adds a cache. The combined arm adds a two-process pool. The initial observation is shown separately. It may include worker startup for the first configuration using the pool. It excludes environment setup, imports and compilation.']
rows=[]
for o,arm in itertools.product(systems,('original','profile','serial-reuse','pool-reuse')):
    sel=subset(combined[o],lang='numpy',arm=arm,phase='new')
    rows.append([o,arm,num(subset(sel,round=0)[0]['ms']),*[num(times('numpy',o,arm,p)) for p in phases],num(cad(o,arm))])
lines+=table(['System','Method','First observation','New','Repeat','Edit','New CAD stage'],rows)
targets=[('New CAD stage',30,assemble),('Full repeat',80,lambda o:workflow(o,'repeat')),('Full one-layout edit',90,lambda o:workflow(o,'edit')),
         ('150-component edit with checks',60,lambda o:measure(o,3)),('STEP exchange with checks',30,lambda o:measure(o,8)),
         ('Preview mesh creation',70,pre),('Peak sampled process RSS',25,peak)]
lines+=['## What happens when the worker pool starts?','',
    'The first pooled request starts two workers. Each host has only one such observation. The timing includes selection and all five STEP checks. The warm comparison is the same configuration with an empty geometry cache and workers already alive. Keep workers running across requests if using this approach. For one-off work the serial profile deserves preference.']
rows=[]
for o in systems:
    first=next(s for s in combined[o] if s['arm']=='pool-reuse')
    require(first['phase']=='new' and first['round']==0,'startup order')
    k=first['lang']
    rows.append([o,labels[langs.index(k)],num(first['ms']),num(times(k,o)),num(times(k,o,'original'))])
lines+=table(['System','First pooled method','Worker startup included (ms)','Warm workers (ms)','Original serial (ms)'],rows)
lines+=['## How much did the numerical implementation change the result?','',
    'The ranges show the minimum and maximum of three measured runs for the combined fresh build. The last columns compare with the original Xel control using the original CAD steps. These ratios reflect changes to both numerical work and CAD. Use the tables above to isolate the CAD improvement.']
rows=[]
for k,label in zip(langs,labels):
    entry=[label]
    for o in systems:
        obs=[s['ms'] for s in subset(combined[o],arm='pool-reuse',lang=k,phase='new') if s['round']]
        entry.extend([num(min(obs))+' to '+num(max(obs)),f"{times('xel',o,'original')/median(obs):.2f}×"])
    rows.append(entry)
lines+=table(['Combined method','Win range (ms)','Win speedup','Linux range (ms)','Linux speedup'],rows)
lines+=['## Performance goals','',
        'These thresholds apply to the named workload. The first three rows hold the NumPy front end fixed. The remaining rows use the larger paired fixtures. A goal passes only when both systems meet it.']
rows=[]
for label,goal,fn in targets:
    achieved=[saving(*fn(o)) for o in systems]
    rows.append([label,str(goal)+'%',*[f'{x:.1f}%' for x in achieved],'Met' if min(achieved)>=goal else 'Missed'])
lines+=table(['Measure','Target saving','Windows','Linux','Both'],rows)
lines+=['## When does reuse help least?','',
    'A cached STEP still needs verification. The figures below isolate the cost of reopening and checking the larger vent panel on a repeat. The geometry is unchanged.']
rows=[]
for o in systems:
    s=stress[o]['vent',1]
    checktime=med(s['records'],'check_ms',cached=True)
    rows.append([o,*summary(s['control_ms'],s['reuse_ms']),num(checktime)])
lines+=table(['1,000 holes','Fresh (ms)','Repeat (ms)','Saved','Repeat check (ms)'],rows)
lines+=['## Verification and limits','',
        '**The default volume estimate failed the cross-platform tolerance on the three-turn screw and nut.** The [thread review](threads.md) shows the default values, remeasurement of the two systems’ files and results from rebuilding both pitch variants with adaptive integration. This follow-up kept the original comparison threshold and added a check per body. The family timing data retain the original measurement cost.',
        '', 'The audit recomputed the tables from the raw records, checked '+str(files)+' file digests and opened '+str(zips)+' ZIP or 3MF containers including samples. It confirmed the E1 choices, the analytical volume of each combined layout, the exact cache invalidation pattern and the body counts and volumes across systems for 20 family cases and their edits.',
        '', 'The comparison uses two logical CPUs per job. Timings are local to each hosted runner. Small differences between languages can be runner noise. Memory in the combined records describes the parent, excluding pool workers. The separate memory trial measures a child directly. The frozen source was checked for changes. This benchmark does not exercise every plugin feature or certify a physical design.',
        '', '## Raw data and run history','',
        'Failed attempts are included for diagnosis and excluded from timing tables. The initial matrix run stopped because the spacing test was missing a math import. The corrected run repeated all cells.']
hosts=[]
for lane in ('matrix','techniques','combined','families','threads'):
    for o in systems:
        h=records(lane,o,'host')
        hosts.append(['['+lane+']('+rlink(lane,o,'host.json')+')',o,h['cpu'],h['py'].split()[0],num(h['ram_gib'])])
lines+=table(['Job','Platform','CPU as reported by OS','Python','Host RAM (GiB)'],hosts)
lines+=table(['Run and attempt','Test','Result','Archive','Actions'],history)
lines+=['[Probe outputs](probe.json) · [Geometry dependency smoke test](https://github.com/ManethonSega/Xel-3D-Studio-Experimental/actions/runs/53181307967) · [Report generator](../../e2/report.py)']
publish('summary.md',lines)
print('Verified',len(history),'archives,',files,'file digests,',zips,'ZIP/3MF containers')
print('Both platforms: 30 matrix cells, 6 E1 reruns, tests 01 through 15, 20 CAD fixtures and 20 edits each.')
