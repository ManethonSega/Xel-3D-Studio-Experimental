"""Publish tables only after revalidating all successful archives."""
from statistics import median
import csv
from audit import *
# The frozen native tree also contains surfaces.py. Use the E3 namespace for this report.
sys.path.insert(0,str(ROOT))
from e3.diagrams import svg
from e3.surfaces import compare_meshes
from e3.recheck import inputs

NAMES=['Xel control','Python','NumPy','Go','Rust','Blood']
BRIEFS=dict(motion='Linkage',arm='Arm',vessel='Vessel')
HOSTS=['Windows','Linux']
KINDS={'delivery':'Fixed priorities','cover':'Mixed priorities'}
def fmt(i):return f'{i:.2f}'
def table(header,records):
    return ['','| '+' | '.join(header)+' |','|'+'---|'*len(header)]+['| '+' | '.join(map(str,row))+' |' for row in records]+['']
def save_md(name,lines):
    (OUT3/(name+'.md')).write_text('\n'.join(lines)+'\n',encoding='utf8')
def counts(left,right):
    delta=np.round(np.array(left)-np.array(right),10)
    return [int((delta<0).sum()),int((delta==0).sum()),int((delta>0).sum())]
def combine(items):return np.sum(items,axis=0).tolist()
def median3(s,field='ms'):
    vals=[r[field] for r in s]
    check(len(vals)==3 and min(vals)>0,(len(vals),field))
    return median(vals)
def files(l,o,filename):
    return (paths[l]/(l+'-'+o)/filename).relative_to(OUT3).as_posix()
def listed(kind,task,o=SYS[0]):
    s=comps[o]['trials'] if kind=='delivery' else covers[o]
    return one(s,task=task,mode='adaptive',seed=SEEDS[0],**({'lang':'numpy'} if kind=='delivery' else {}))
def source(l,o,filename,label):
    return '['+label+']('+files(l,o,filename)+')'

def outcomes():
    summary=[];byseed=[];mixed=[];test=[];new=[]
    for task in TASKS:
        t=[]
        for seed in SEEDS:
            rg,ad=[one(comps[SYS[0]]['trials'],task=task,lang='numpy',mode=m,seed=seed) for m in ['random','adaptive']]
            raw=one(comps[SYS[0]]['quality'],task=task,seed=seed)
            frontier=[raw[k] for k in ('wins','ties','losses')]
            def five(x):return np.round((PANEL@(np.array(x['costs'])/SCALE[task]).T).min(axis=1),10)
            short=counts(five(ad),five(rg))
            t.append(frontier+short)
            byseed.append([BRIEFS[task],seed,rg['feasible'],ad['feasible'],rg['pareto'],ad['pareto'],*frontier,*short])
            revised,control=[one(covers[SYS[0]],task=task,seed=seed,mode=m) for m in ('adaptive','random')]
            mixed.append(revised)
            test.append(counts(revised['coverage'],control['coverage']))
            new.append(counts(revised['fixed'],control['fixed']))
        summary.append([BRIEFS[task],*combine(t)])
    total=combine([e[1:] for e in summary])
    gap=sum(v['coverage_gap'] for v in mixed)/sum(v['fixed_gap'] for v in mixed)
    lines=['# Search quality and shortlist quality','',
       'A preference profile assigns weights to four engineering objectives. A win means the best available option scored better for that profile. A tie means the two scores agreed to ten decimal places. The same 64 profiles were applied to three seeds and three briefs. These are paired comparisons, not 576 independent product tests.',
       '', '## Adaptive versus uniform random sampling','',
       'Both methods start with the same 1,024 candidates and reach 4,096 unique candidates per search. Adaptive search spends most of its remaining budget on descendants of feasible, non-dominated designs. Random sampling continues without that feedback. The first three result columns use every non-dominated option. The last three allow just the five fixed-priority choices.']
    lines+=table(['Brief','All wins','Ties','Losses','Five wins','Ties','Losses'],summary+[['Total',*total]])
    lines+=table(['Brief','Seed','Feasible random','Feasible adaptive','Front random','Front adaptive','All wins','Ties','Losses','Five wins','Ties','Losses'],byseed)
    lines+=['## Follow-up with a new test set','',
        'The first results motivated a second selection method. It keeps the balanced choice, then adds four designs to minimise the average difference from the best score available on the full frontier. It uses 256 training profiles. A fresh panel of 256 profiles tests both selectors on the same saved candidates. Each panel mixes broad preferences with more concentrated priorities.',
        '', 'The gap is the mean extra weighted score incurred by showing five options. A smaller gap is better. The percentages below describe the reduction in that gap, not an increase in strength or a reduction in print time.']
    results=[]
    for task in [*TASKS,None]:
        group=rows(mixed,task=task) if task else mixed
        a,b=[np.mean([r[k] for r in group]) for k in ('fixed_gap','coverage_gap')]
        results.append([BRIEFS.get(task,'All'),f'{a:.6f}',f'{b:.6f}',f'{100*(1-b/a):.1f}%',*[sum(r[k] for r in group) for k in ('better','equal','worse')]])
    lines+=table(['Adaptive designs','Fixed gap','Mixed gap','Gap reduction','Mixed wins','Ties','Losses'],results)
    lines+=['### Equal search budgets on the new panel','',
            'Here both search methods use the same selector within each row. Neither the 64-profile panel nor the fresh 256-profile panel participated in breeding. Both operating systems are counted once together because they agreed on the choices.']
    lines+=table(['Adaptive versus random','Wins','Ties','Losses'],[['Fixed priorities',*combine(new)],['Mixed priorities',*combine(test)]])
    lines+=['The rankings cover bounded parametric design spaces. Winning a comparison does not imply a global optimum. Closely related priorities can select very similar designs. The coverage follow-up is exploratory and has not been tested on new product briefs.','','[Methods](../../e3/README.md) · [Finalists](finalists.md) · [Overview](summary.md)']
    save_md('quality',lines)
    return total,100*(1-gap),results[-1][4:],combine(test)

def speed():
    lines=['# E3 timings','',
      'The first table in each section uses a single brief and seed 3101, with one warm-up and three measured trials. New delivery is search, independent finalist checks and creation, export and reimport of five STEP results on two warm workers. Each edit changes one design. Repeats and edits reuse the existing shortlist without rerunning the optimiser. The full-catalogue audit and common slicing pass are outside these times.',
      '', 'The other tables compare the numerical evaluations with whole searches over three different seeds. Language changes affect the numerical kernels. Generation, feasibility checks, ranking and CAD use common code. All elapsed times are milliseconds. Small differences between three samples on shared runners are inconclusive.']
    totals={}
    for o,hostlabel in zip(SYS,HOSTS):
        lines+=['','## '+hostlabel,'','### Time for the same five verified STEP results per brief']
        data=[];capture=[];numrows=[];phases=[]
        for k,name in zip(LANGS,NAMES):
            totals[o,k]=[]
            allrows=rows(deliveries[o],lang=k)
            for turn in (1,2,3):
                totals[o,k].append(sum(one(allrows,task=t,phase='new',round=turn)['ms'] for t in TASKS))
            a=[r for r in allrows if r['round']!=0]
            vals=totals[o,k]
            data.append([name,*[fmt(median3(rows(a,task=t,phase='new'))) for t in TASKS],fmt(median(vals)),fmt(min(vals))+' to '+fmt(max(vals))])
            phases.append([name,*[fmt(median3(rows(a,task=t,phase=p))) for t in TASKS for p in ('repeat','edit')]])
            trials=rows(comps[o]['trials'],lang=k)
            numrows.append([name,*[fmt(median3(rows(trials,task=t,mode='adaptive'),m)) for t in TASKS for m in ('calc_ms','ms')]])
            capture.append([name,*[fmt(median3(rows(trials,task=t,mode=m))) for t in TASKS for m in ('random','adaptive')]])
        lines+=table(['Method','Linkage','Arm','Vessel','All three','Range of totals'],data)
        lines+=['All three is the median of each round’s summed times. No requests ran concurrently with one another. The first five-file request used already-started workers.']
        lines+=['','### Reissue and edit on warm workers']+table(['Method',*[BRIEFS[t]+' '+phase for t in TASKS for phase in ('repeat','edit')]],phases)
        lines+=['### Adaptive search in isolation']+table(['Method',*[BRIEFS[t]+' '+label for t in TASKS for label in ('numerical','search')]],numrows)
        lines+=['### Equal number of candidates, different search strategies']+table(['Method',*[BRIEFS[t]+' '+label for t in TASKS for label in ('random','adaptive')]],capture)
        lines+=['Faster evaluation can leave ranking as the main expense. A method that keeps more feasible solutions may spend more time comparing them. Equal evaluation budgets do not imply equal time budgets.','',
            source('compare',o,'compare.json','Search data')+' · '+source('delivery',o,'delivery.json','Timing data')+' · '+source('delivery',o,'startup.json','Pool startup and 15 warm-up builds')+' · '+source('delivery',o,'rejected.json','Rejected stale models')]
    save_md('speed',lines)
    return [[label,*[fmt(median(totals[o,k])) for o in SYS]] for label,k in zip(NAMES,LANGS)]

def fmt_time(t):
    return f'{t//3600:d}h {t//60%60:02d}m {t%60:02d}s'
def finalists():
    lines=['# E3 finalist catalogue','',
       'Each row identifies a design within seed 3101 and its brief. Five options appear for each selector. The same ID can appear in both. Each ZIP contains the STEP files, separate STL meshes, 3MF build plates and slicer summaries. The numbered folders follow the displayed order starting at zero.',
       '', 'Estimated print times and material use come from PrusaSlicer 2.8.1. Material-only cost assumes 1.24 g/cm³ and €20/kg. The strength model uses homogeneous solids. Slicing uses 15% infill. Slicer output cannot validate the predicted deflection, strength or liquid retention. The linkage consists of the three moving links and excludes the base and pins.',
       '', '[All values for each platform as CSV](finalists.csv) · [Search quality](quality.md) · [Overview](summary.md)']
    top=[];csvrows=[]
    for variant,label in KINDS.items():
        data={task:listed(variant,task) for task in TASKS}
        diagram=svg(data,variant)
        ET.fromstring(diagram)
        (OUT3/(variant+'.svg')).write_text(diagram,encoding='utf8')
        lines+=['','## '+label,'','![Model comparisons]('+variant+'.svg)']
        for task in TASKS:
            row=data[task]
            lines+=['','### '+BRIEFS[task]+' · '+label,'',' · '.join(source(variant,o,task+'-models.zip',h+' model ZIP') for o,h in zip(SYS,HOSTS))]
            if variant=='delivery':lines+=['',' · '.join(source(variant,o,task+'-edit.zip',h+' edited STEP set') for o,h in zip(SYS,HOSTS))]
            chart=[]
            headers=dict(motion=['Crank deflection (mm)','Gap (mm)','Travel (mm)'],arm=['Vertical (mm)','Lateral (mm)','Peak strain (%)'],vessel=['Height (mm)','Diameter (mm)','Foot radius (mm)'])[task]
            for i,ident in enumerate(row['picks']):
                q=row['params'][i]
                vol,a,b,c=row['costs'][i]
                if task=='motion':
                    values=[f'{a:.4f}',fmt(-b),fmt(-c)]
                    dims=', '.join(f'{v/10:g}' for v in q)
                elif task=='arm':
                    values=[f'{a:.4f}',f'{b:.4f}',f'{100*c:.4f}']
                    dims=TYPES[q[0]]+' '+', '.join(f'{v/5:g}' for v in (q[1:] if q[0] else q[1:3]))
                else:
                    values=[fmt(a),fmt(b),fmt(-c)]
                    dims=', '.join(f'{v/10:g}' for v in q)
                note=(PREFER[task][i] if variant=='delivery' else ('balanced' if i==0 else f'option {i+1}'))
                pair=[]
                for o,h in zip(SYS,HOSTS):
                    r=one(slices[o,variant],task=task,index=i)
                    pair.append(r)
                    csvrows.append([label,task,h,i,ident,note,dims,*[fmt(vol),*values],r['seconds'],f"{r['grams']:.4f}",f"{r['material_eur']:.5f}",r['supportMM3'],r['layers']])
                chart.append([ident,note,fmt(vol/1000),*values,*[fmt_time(p['seconds']) for p in pair],fmt(pair[0]['grams']),f"€{pair[0]['material_eur']:.3f}"])
            lines+=table(['ID','Priority','Solid cm³',*headers,'Win print','Linux print','Win g','Win cost'],chart)
            lines+=['The CSV includes grams, material price, layers and support volume for both platforms. Priorities are weighted preferences. A priority label does not guarantee the best individual value.']
            for o,h in zip(SYS,HOSTS):
                options=rows(slices[o,variant],task=task)
                fast=min(options,key=lambda r:r['seconds'])
                light=min(options,key=lambda r:r['grams'])
                top.append([label,BRIEFS[task],h,fast['id'],fmt_time(fast['seconds']),light['id'],fmt(light['grams'])])
    lines+=['','## If print time or filament is decisive','',
        'Only the finalists were sliced. These minima apply to five options at a time. They can differ from the lowest CAD volume and the most balanced design.']
    lines+=table(['Selector','Brief','OS','Fastest ID','Time','Lightest ID','Grams'],top)
    lines+=['CSV dimensions are in mm. Linkage order is ground, crank, connecting rod, follower, width and thickness. Arms give section, width, height and wall parameter when applicable. Vessels give the four free inner radii followed implicitly by the 16 mm rim radius. The three metric columns follow each brief’s table from left to right.']
    with (OUT3/'finalists.csv').open('w',encoding='utf8',newline='') as f:
        writer=csv.writer(f);writer.writerow(['selector','brief','os','folder','candidate_id','priority','dimensions_mm','solid_mm3','metric_1','metric_2','metric_3','seconds','grams','material_eur','support_mm3','layers'])
        writer.writerows(csvrows)
    save_md('finalists',lines)

def exchanges():
    lines=['# Cross-platform verification','',
      'The audit recomputes feasible sets, Pareto fronts, weighted choices, profile comparisons and coverage selections from the saved numerical archives. It compares all six numerical result matrices between systems and against the analytical reference. Every retained plate is checked against its STEP geometry, STL triangles and 3MF mesh. Changed STEP files are remeasured, and unchanged files must retain their bytes. Both execution jobs also challenge the cache with mismatched geometry in each direction.',
      '',f'{count} archived files matched their recorded SHA-256 digests, including failed attempts. Metrics below use successful runs only.','',
      '## PrusaSlicer estimates','',
      'A shared model can receive a different time estimate on different platforms. The table shows every nonzero time difference. The XML comparison uses the uncompressed 3D model entry, so ZIP creation time is irrelevant. For surface distance we project points from one mesh onto the nearest triangle of the other mesh with VTK, then reverse direction. This avoids comparing unrelated triangles by their file position. These times are estimates, not physical measurements.']
    table_rows=[];deltas=[];unique=set()
    for kind in KINDS:
        for task in TASKS:
            pair=[zipfile.ZipFile(OUT3/files(kind,o,task+'-models.zip')) for o in SYS]
            with pair[0] as w,pair[1] as l:
                for i in range(5):
                    a,b=[one(slices[o,kind],task=task,index=i) for o in SYS]
                    check(a['id']==b['id'],'cross-platform plate')
                    unique.add((task,a['id']))
                    def xml(z):
                        with zipfile.ZipFile(io.BytesIO(z.read(f'{i}/{task}-{i}.3mf'))) as archive:
                            return archive.read('3D/3dmodel.model')
                    match=xml(w)==xml(l)
                    disp=0.
                    for j in range(a['solids']):
                        x,y=[z.read(f'{i}/part{j}.stl') for z in pair]
                        disp=max(disp,compare_meshes(x,y,stl_read))
                    dt=abs(a['seconds']-b['seconds'])
                    dm=abs(a['grams']-b['grams'])
                    deltas.append((dt,dm,match,disp))
                    if dt:
                        table_rows.append([KINDS[kind],BRIEFS[task],a['id'],a['seconds'],b['seconds'],dt,
                                           'same' if match else 'different',f'{disp:.4g}' if disp is not None else 'different count',f'{dm:.6f}'])
    lines+=table(['Selector','Brief','ID','Win s','Linux s','Delta s','3MF XML','Surface sample (mm)','Mass delta (g)'],table_rows)
    worst=max(v[3] for v in deltas)
    lines+=['Across all 30 paired plates, the largest sampled surface distance was '+f'{worst:.7g}'+' mm. This samples vertices, edge midpoints and triangle centres in both directions. It is not a continuous upper bound.','',
        '## Reslicing the same bytes','',
        'We sent each affected vessel file to both systems twice. Input hashes must match the archived 3MF data, including its ZIP container. Each cell reports the two independent slicer estimates in seconds. A difference within a row cannot be explained by changing the model file. Differences between rows for the same design may reflect how a reader processes the mesh.']
    tests={o:read(OUT3/files('recheck',o,'recheck.json')) for o in SYS}
    cases=inputs()
    check(all(len(tests[o])==2*len(cases) for o in SYS),'reslice coverage')
    results=[];host_delta=[];repeat_delta=[]
    for ident,origin,initial,blob in cases:
        values=[]
        for o in SYS:
            both=[one(tests[o],id=ident,origin=origin,repeat=r) for r in range(2)]
            check(all(t['plate_hash']==hashlib.sha256(blob).hexdigest() and t['original_s']==initial for t in both),'changed plate')
            values.append([t['seconds'] for t in both])
            repeat_delta.append(abs(values[-1][0]-values[-1][1]))
        host_delta.append(abs(median(values[0])-median(values[1])))
        results.append([ident,origin,initial,*[' / '.join(map(str,v)) for v in values]])
    lines+=table(['Vessel','3MF source','Original (s)','Windows reruns (s)','Linux reruns (s)'],results)
    lines+=['Largest difference between repeat estimates on a single system was '+str(max(repeat_delta))+' s. The largest difference between platform medians on identical input was '+fmt(max(host_delta))+' s.','',
        ' · '.join(source('recheck',o,'recheck.json',label+' reruns') for o,label in zip(SYS,HOSTS)),'']
    if max(host_delta)==max(repeat_delta)==0 and all(r['original_s']==r['seconds'] for records in tests.values() for r in records):
        lines+=['For these plates, the timing difference followed the generated 3MF. Both systems reproduced each file’s original estimate exactly. This isolates an input-file effect. The test does not determine which detail of the tessellation or toolpath changed the estimate.','']
    lines+=['## Run history','',
            'A name collision between E1 and the frozen native build script interrupted the original slicer invocation. The corrected workflow resolves the E1 module explicitly. Both the failed run and its successful replacement remain accessible. A [follow-up report check](https://github.com/ManethonSega/Xel-3D-Studio-Experimental/actions/runs/53216286547) also found a duplicate module name for the mesh comparison helper. The report now imports E3 helpers by their qualified module names.']
    data=[]
    for h in history:
        run=h['GITHUB_RUN_ID'];attempt=h['GITHUB_RUN_ATTEMPT']
        data.append([h['LANE'],h['STATUS'],'['+run+'](https://github.com/ManethonSega/Xel-3D-Studio-Experimental/actions/runs/'+run+')','[Data]('+run+'-'+attempt+'/)',h['GITHUB_SHA'][:10]])
    lines+=table(['Job','Status','Actions','Archive','Revision'],data)
    lines+=['## Host records']
    data=[]
    for lane in ('compare','delivery','cover','recheck'):
        for o in SYS:
            host=read(OUT3/files(lane,o,'host.json'))
            data.append([lane,source(lane,o,'host.json',o),host['cpu'],host['py'].split()[0],source(lane,o,'packages.txt','Packages')])
    lines+=table(['Job','Platform','CPU','Python','Dependencies'],data)
    lines+=['[Audit source](../../e3/audit.py) · [Methods](../../e3/README.md) · [Overview](summary.md)']
    save_md('verification',lines)
    return len(unique),max(v[0] for v in deltas),sum(v[2] for v in deltas)

def publish():
    total,gap,decs,mixed=outcomes()
    times=speed()
    finalists()
    n,dt,identical=exchanges()
    a,b,c,d,e,f=total
    lines=['# E3 · Finding five alternatives worth comparing','',
        '[How the searches compare](quality.md) · [Six implementation timings](speed.md) · [Designs and downloads](finalists.md) · [Verification and runs](verification.md) · [Methods](../../e3/README.md)','',
        '**Adaptive search found better trade-offs on these three briefs.** Each method evaluated 4,096 unique candidates per brief and seed. All six implementations agreed on the candidate order, feasibility, non-dominated alternatives and selected IDs on Windows and Linux. Each system completed 108 measured searches, across two strategies and three seeds.',
        '',f'With every non-dominated design available, adaptive search beat uniform random sampling in {a} of 576 paired preference comparisons, tied {b} and lost {c}. Showing only five fixed-priority choices reduced the result to {d} wins, {e} ties and {f} losses.',
        '',f'**The selection method matters.** A follow-up kept the balanced design, then added four choices to cover different needs. It reduced the average score gap from the complete adaptive frontier by {gap:.1f}% on a new panel. It improved {decs[0]:,} comparisons, tied {decs[1]:,} and worsened {decs[2]:,}. With both search methods using that selector, adaptive search won {mixed[0]:,} of 2,304 comparisons, tied {mixed[1]} and lost {mixed[2]}. The two panels differ. Their counts cannot be combined.',
        '','![Mixed-priority finalists](cover.svg)','',
        '## Speed at identical output','',
        'Median elapsed milliseconds for all three briefs together, using the original five fixed priorities per brief. Each trial searches 12,288 designs and returns 15 reopened STEP results. E2 optimisations are common to every row, including the Xel control. The workers are already running. Slicing and the separate coverage follow-up are excluded.']
    lines+=table(['Numerical implementation','Windows (ms)','Linux (ms)'],times)
    lines+=['These are medians of three timed rounds per system. Small differences between compiled implementations fall within the observed timing variability. The [full table](speed.md) separates numerical work, search, warm reissue and one-model edits.',
        '','## What was validated','',
        f'The two sets of five per brief produced 30 plate evaluations per host covering {n} distinct brief and candidate pairs. The audit checked 60 retained plate packages across both hosts. {identical} of 30 paired 3MF model XML entries were byte-identical. Estimated print times differed by up to {dt} seconds between systems. Both estimates and the [identical-input retests](verification.md) are retained.',
        '', 'The design spaces are a three-moving-link mechanism, five cross-section types for a cantilever and an 85 mL vessel with variable radii. Results concern constrained parametric exploration. These are engineering screening models. No physical load test, print, leakage test or production deployment took place.',
        '','[Finalist data as CSV](finalists.csv) · [All code](../../e3/) · [Raw archives](./)']
    save_md('summary',lines)
    for md in [*OUT3.glob('*.md'),ROOT/'e3/README.md']:
        for link in re.findall(r'\]\(([^)]+)\)',md.read_text(encoding='utf8')):
            if not link.startswith('https://'):check((md.parent/link).exists(),(md,link))
    print('Digests',count,'paired observations',total,'coverage gap reduction',gap,'distinct finalists',n,'largest time delta',dt)

if __name__=='__main__':
    paths,history,count,comps,deliveries,covers,slices=load()
    publish()
