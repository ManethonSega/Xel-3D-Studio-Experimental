"""Publish tables and portable CSV results from validated, pinned E5 attempts."""
import csv,os,json
from figure import draw
from verify5 import (e,p,np,Path,BASE,HOSTS,RUNS,validate,digest,fit,specimens)
ID=os.getenv('GITHUB_RUN_ID','local')+'-'+os.getenv('GITHUB_RUN_ATTEMPT','1')
DEST=BASE/'reports'/ID
NAME=dict(zip(e.LANGS,['Original Xel','Scalar Python','NumPy','Go','Rust','Blood']))
OS=dict(zip(HOSTS,['Windows','Linux']))

def table(header,records):
    return ['','| '+' | '.join(header)+' |','|'+'---|'*len(header)]+[
            '| '+' | '.join(map(str,row))+' |' for row in records]+['']

def md(name,lines):
    (DEST/(name+'.md')).write_text('\n'.join(lines)+'\n',encoding='utf8')

def save(name,header,rows):
    with (DEST/(name+'.csv')).open('w',newline='',encoding='utf8') as f:
        writer=csv.writer(f,lineterminator='\n')
        writer.writerow(header)
        writer.writerows(rows)

def speed(data):
    lines=['# Paired speed test','',
      'Each pair is a fresh E4 run and a fresh E5 run on the same host, with a warm two-process CAD pool. Within each implementation, run order alternates. Round 0 warms both paths. The table shows medians of rounds 1 to 6. The last column counts individual E5 wins, with no tolerance applied.','',
      'Every timed round searches 12,288 designs, checks 25 finalists across 1,089 scenarios, computes the 100 baseline coupon predictions and creates and verifies 15 fresh STEP files. E5 also computes the revised arm estimates, capacity bias intervals and 40 first-reading estimates. No generated STEP files or prior search results are reused between timed rounds.','',
      'Timing covers the full call through the last STEP inspection. Independent reference solves, model fitting, startup, output archiving, audit, repeat and edit tests are outside the clock. E5 overlaps CAD and numerical work, so individual stage times need not sum to elapsed time. The archival E4 timings are historical context only.','',
      '[Paired times](timings.csv) · [Per-brief stages](stages.csv)']
    raw=[]
    stages=[]
    metrics={}
    for host,label in OS.items():
        d=data[host]
        lines+=['','## '+label,'',d['host']['os']+' · '+d['host']['cpu']]
        summary=[]
        for k,name in NAME.items():
            runs=[]
            for j in range(p.REPS+1):
                subset=[r for r in d['rows'] if r['lang']==k and r['turn']==j]
                a,b=[next(row['ms'] for row in subset if row['mode']==mode) for mode in p.VARIANTS]
                raw.append([label,k,j,subset[0]['mode'],a,b,100*(1-b/a),int(b<a)])
                for row in subset:
                    for t,cell in row['tasks'].items():
                        stages.append([label,k,j,row['mode'],t,cell['search_ms'],cell['kernel_ms'],
                                       cell['verify_ms'],cell['scenarios_ms'],cell['npz'],cell.get('repeat',{}).get('ms',''),
                                       cell.get('edit',{}).get('ms','')])
                if j:runs.append((a,b))
            old,new=np.array(runs).T
            a,b=np.median(old),np.median(new)
            saving=100*(1-b/a)
            wins=int((new<old).sum())
            metrics[host,k]=dict(E4_ms=float(a),E5_ms=float(b),saved_pct=float(saving),wins=wins)
            summary.append([name,f'{a:,.2f}',f'{b:,.2f}',f'{saving:.1f}%',
                            f'{new.min():.2f} to {new.max():.2f}',f'{wins}/{p.REPS}'])
        lines+=table(['Implementation','E4 ms','E5 ms','Time saved','E5 range ms','Pairs won'],summary)
    lines+=['Short series on shared runners do not prove a guaranteed latency or a durable ranking between closely matched languages. Compare each row with its own E4 control. The change combines scheduling and numerical improvements.']
    save('timings',['platform','implementation','round','first','E4_ms','E5_ms','saved_pct','E5_faster'],raw)
    save('stages',['platform','implementation','round','version','brief','search_ms','kernel_subset_ms',
                   'verification_ms','scenario_ms','NPZ_sha256','repeat_ms','edit_ms'],stages)
    md('speed',lines)
    return metrics

def accuracy(data):
    detail=[]
    summary=[]
    lines=['# Deflection accuracy','',
       'The reference is displacement at the load point from a 3D continuum simulation. Higher resolution checks sensitivity to discretisation. Neither mesh is a physical test. Absolute percentage errors use the respective mesh displacement as the denominator. The 15 held-out sections were excluded from the coefficient fit. Each contributes separate vertical and lateral cases.','',
       '[Full prediction and mesh data](deflections.csv) · [All error metrics](metrics.csv)']
    qs=p.designs()
    for host,label in OS.items():
        for k,name in NAME.items():
            pred=data[host]['pred'][k]
            mesh=data[host]['fe']
            for level,col in [(4,2),(8,3)]:
                ref=mesh[:,col]
                err=100*np.abs(pred/ref-1)
                for j,version in enumerate(p.VARIANTS):
                    diff=pred[j]-ref
                    summary.append([label,name,level,version,err[j].mean(),err[j].max(),
                                    abs(diff).mean(),np.sqrt(np.mean(diff**2)),diff.mean()])
            for i,q in enumerate(qs):
                for axis,load in enumerate(['vertical','lateral']):
                    a,b=pred[:,i,axis]
                    detail.append([label,name,f'H{i:02}',e.TYPES[q[0]],*(np.array(q[1:])/5),load,a,b,
                            *mesh[i,:,axis],*[100*(x/mesh[i,level,axis]-1) for level in [2,3] for x in [a,b]]])
    save('metrics',['platform','implementation','level','model','MAPE_pct','max_abs_pct','MAE_mm','RMSE_mm','bias_mm'],summary)
    save('deflections',['platform','implementation','id','section','width_mm','height_mm','wall_parameter_mm','direction',
         'E4_mm','E5_mm','FE1_mm','FE2_mm','FE4_mm','FE8_mm','E4_vs_4_pct','E5_vs_4_pct','E4_vs_8_pct','E5_vs_8_pct'],detail)
    # Display each geometry once. All separate host and adapter values remain in the CSV.
    mesh=data[HOSTS[1]]['fe']
    pred=data[HOSTS[1]]['pred']['numpy']
    stats=[]
    by_family=[]
    errors=[]
    for level in [2,3]:
        ref=mesh[:,level]
        err=100*abs(pred/ref-1)
        errors.append(err)
        stats.append(dict(mean=err.mean(axis=(1,2)).tolist(),worst=err.max(axis=(1,2)).tolist(),
                     improved=int((err[1]<err[0]).sum()),worse=int((err[1]>err[0]).sum())))
    for kind,name in enumerate(e.TYPES):
        by_family.append([name]+[f'{x:.3f}%' for err in errors for x in
                          err[:,3*kind:3*kind+3].mean(axis=(1,2))])
    lines+=['','## Mean absolute percentage error by section','',
       'The primary comparison uses the full-domain level 4 mesh. The separate level 8 check doubles resolution in each direction and exploits section symmetry. These rows show the same 30 predictions on both reference grids. Values are displayed once using the Linux NumPy records. Both systems and all six implementations are checked individually.']
    lines+=table(['Section','E4 vs 4','E5 vs 4','E4 vs 8','E5 vs 8'],by_family)
    lines+=['## Individual predictions','','Deflections in mm. Positive error means overprediction. The two error columns use the level 4 reference.']
    rows=[]
    for i,q in enumerate(qs):
        for j,label in enumerate(['vertical','lateral']):
            a,b=pred[:,i,j]
            v,w=mesh[i,2:,j]
            rows.append([f'H{i:02}',label]+[f'{u:.5f}' for u in (a,b,v,w)]+[f'{100*(u/v-1):+.2f}%' for u in (a,b)])
    lines+=table(['ID','Load','E4','E5','Level 4','Level 8','E4 error','E5 error'],rows)
    max_change=100*abs(mesh[:,2]/mesh[:,3]-1).max()
    lines+=['## Interpretation','',
          f'The largest level 4 to level 8 change was {max_change:.3f}%. On the primary mesh the correction increased error for {stats[0]["worse"]} of the 30 responses. On the finer comparison it increased error for {stats[1]["worse"]}. Retain a detailed solve for small margins. The calibration applies to this span, end condition and material model. It does not validate printed-part behaviour.']
    # Development-only cross-validation. Leave both directions of a design out together.
    d=fit()
    x=np.array(d['features'])
    y=np.array(d['targets'])
    pred=np.einsum('ijk,ik->ij',x,np.array(d['leave_one_out']))
    err_old,err_loo=[100*abs((model-y)/(1+y)) for model in [0,pred]]
    save('development',['held_out_E4_id','direction','reference_over_beam','predicted_over_beam',
                        'baseline_abs_pct','cross_validated_abs_pct'],
         [[key,axis,1+y[i,j],1+pred[i,j],err_old[i,j],err_loo[i,j]] for i,key in enumerate(d['ids'])
           for j,axis in enumerate(['vertical','lateral'])])
    lines+=['','## Separate check on the original E4 arms','',
        'For each of the eight development arms, refit both coefficients on the other seven and predict both omitted directions. The choice of features used the E4 data, so this check is exploratory. The 15 new geometries above remain the primary test. [All 16 development responses](development.csv)']
    lines+=table(['Estimate on E4 designs','Mean error','Worst error'],[
        [label,f'{err.mean():.3f}%',f'{err.max():.3f}%'] for label,err in
        [('Original beam',err_old),('One design left out',err_loo)]])
    md('accuracy',lines)
    return stats

def scenarios(prior,gold,extra):
    rows=[]
    details=[]
    for task in e.TASKS:
        ref=gold[task]
        ids=prior[task]['ids']
        old=ref['margins']
        new=extra[task].get('corrected_margins',old)
        passes=[]
        for matrix in (old,new):
            passes.append((matrix.min(axis=1)>=-1.e-7).reshape(len(ids),-1))
        a,b=passes
        rows.append([task,len(ids),a.shape[1],int(a.all(1).sum()),int(b.all(1).sum()),int((a!=b).sum())])
        for i,key in enumerate(ids):
            details.append([task,key,a.shape[1],int(a[i].sum()),int(b[i].sum()),
                    ' '.join(map(str,np.flatnonzero(~b[i]))),*(' '.join(map(str,x)) for x in
                    [prior[task]['params'][i],old.reshape(len(ids),a.shape[1],-1)[i].min(0),
                     new.reshape(len(ids),a.shape[1],-1)[i].min(0)])])
    save('scenarios',['task','id','cases','E4_pass','E5_pass','failed_case_indices','parameters','E4_min_margins','E5_min_margins'],details)
    lines=['# Sensitivity checks','','[Design-level decisions](scenarios.csv) · [All arm scenarios](arms.csv)',
           '','The original design thresholds and scenario counts are unchanged. The new arm correction applies to deflection. Strain remains the E4 beam estimate. A design passes the full test only when all its scenarios meet all margins.']
    lines+=table(['Brief','Designs','Cases each','E4 pass all','E5 pass all','Changed case decisions'],rows)
    ids=prior['arm']['ids']
    save('arms',['id','case','section','w_mm','h_mm','t_mm','E_MPa','load_factor','E4_vertical_mm','E4_lateral_mm',
                 'E5_vertical_mm','E5_lateral_mm','strain_vertical','strain_lateral','E4_pass','E5_pass'],
         [[ids[i//54],i%54,*x,*gold['arm']['values'][i,:2],*extra['arm']['corrected'][i],
           int(gold['arm']['margins'][i].min()>=-1.e-7),int(extra['arm']['corrected_margins'][i].min()>=-1.e-7)]
          for i,x in enumerate(gold['arm']['inputs'])])
    v=extra['vessel']
    lines+=['## Capacity sensitivity','',
         'A uniform interior radius bias of ±0.10 mm at the exact design height already takes each vessel outside the 85 to 85.5 mL band. For a profile with volume V and maximum interior radius R, the capacity span between the two extremes is at least 0.4 V / R in mL when R is in mm. This follows by integrating the difference of squared radii and using r² ≤ Rr. The exact signed radius limits below assume zero height error.']
    lines+=table(['ID','Lower bias mm','Upper bias mm','Minimum span mL'],
          [[i,f'{a:.4f}',f'{b:.4f}',f'{c:.4f}'] for i,(a,b),c in zip(prior['vessel']['ids'],v['radial_band'],v['minimum_span_ml'])])
    lines+=['## External coupon check','',
        'Each specimen contributes one reading at 2.955 N to determine its own compliance. Compare the remaining loads only. The primary rows retain the original limit of 10 mm. This is a within-specimen check with extra information, separate from the unseen-geometry test. The measurements come from [the E4 source](../../../../e4/source.md).']
    ids,b,h,f,y,x,mod,_=specimens()
    ix=np.arange(len(y))%5!=0
    values=np.column_stack([gold['arm']['coupons'][ix],extra['arm']['first_reading'].ravel()])
    actual=y[ix]
    save('coupons',['id','F_N','measured_mm','primary','fixed_mm','other_specimens_mm','first_reading_mm'],
          [[name,force,val,int(val<=10),*est] for name,force,val,est in zip(ids[ix],f[ix],actual,values)])
    lines+=table(['Subset','Readings','Fixed modulus','Other specimens','First reading'],
          [[label,int(mask.sum())]+[f'{n:.3f}%' for n in 100*abs(values[mask]/actual[mask,None]-1).mean(0)]
           for label,mask in [('Primary',actual<=10),('Extrapolation',actual>10)]])
    lines+=['[All external estimates](coupons.csv). A measurement of the actual specimen is needed before the last method can be used. No new physical results for Xel designs are claimed.']
    md('scenarios',lines)

def publish(prior,gold,extra,data,info):
    DEST.mkdir(parents=True,exist_ok=False)
    times=speed(data)
    scores=accuracy(data)
    scenarios(prior,gold,extra)
    draw(DEST,NAME,OS,times,scores[0])
    rows=[]
    for key,meta in info.items():
        rows.append([meta['LANE'],f'[{key}](../../{key}/)',meta['STATUS'],meta['files'],
                     f'[Checksums](../../{key}/SHA256SUMS)',meta['GITHUB_SHA'][:10]])
    verification=['# E5 evidence and checks','',
        'The review verified every archive manifest and the source revisions. It replayed the search and both selectors. An independent all-pairs check confirmed the Pareto frontier. Every numerical array was matched to its trial and reference. Every distinct STEP file was reopened and checked, including the repeat and single-edit tests.']
    verification+=table(['Lane','Attempt','Status','Files hashed','Manifest','Source'],rows)
    verification+=table(['Host','STEP records','Distinct files reopened','NPZ objects','Largest numeric difference','Full vs quarter relative difference'],
        [[OS[host],v['stats']['records'],v['stats']['reopened'],v['stats']['arrays'],
          f"{v['stats']['max_difference']:.3g}",f"{v['domain_error']:.3g}"] for host,v in data.items()])
    verification+=['The first timing attempt loaded a different module with the same name and stopped before timing. Its logs are retained. The successful run selected the E5 module explicitly. Only successful inputs identified in verification.json enter the results.','',
          'The reviewer checked the fixed root, equilibrium residuals, tip reconstruction and nested mesh response. Full-domain and symmetry-reduced models had to agree at the common resolution within a relative tolerance of 0.0000001. Both systems were checked against one another.']
    verification+=['','## Linear scaling audit','',
          'On each platform and for each implementation, compare 256 additional direct and scaled responses with independent integrated bending expressions. The maximum below covers displacement and strain.']
    verification+=table(['System','Checks','Largest absolute difference'],[
        [OS[h],d['stats']['linearity']['count'],f"{d['stats']['linearity']['max_difference']:.3g}"] for h,d in data.items()])
    md('verification',verification)
    record=dict(runs=RUNS,attempts=info,report=ID,commit=os.getenv('GITHUB_SHA'),scores=scores,
                by_host={OS[h]:dict(stats=d['stats'],quarter_difference=d['domain_error'],
                                  timings={k:times[h,k] for k in e.LANGS}) for h,d in data.items()})
    (DEST/'verification.json').write_text(json.dumps(record,indent=2,allow_nan=False)+'\n')
    passed=sum(item['E5_ms']<=item['E4_ms'] for item in times.values())
    lines=['# Experimental Run E5','',
       '[Speed and raw timings](speed.md) · [Deflection accuracy](accuracy.md) · [Other checks](scenarios.md) · [Raw archives and verification](verification.md) · [Code and method](../../../../e5/README.md)','',
       f'E5 met the median speed target in **{passed} of 12** comparisons. The six implementations agreed on the candidate and shortlist IDs. The new arm correction is applied after search. The 3D reference is separate from the timed workload.','',
       '![Paired timing and model accuracy](comparison.svg)','',
       'The [first complete test](../53285682174-1/summary.md) recorded a 1.1% slowdown for original Xel on Windows. This follow-up includes the [linear response optimisation](../../../../e5/retest.md), leaving the calibration and test criteria unchanged. Earlier attempts remain in the evidence index.','',
       '## Matched wall time in milliseconds','',
       'Medians from six paired runs per host. A positive saving means E5 finished faster.']
    show=[]
    for k,name in NAME.items():
        row=[name]
        for host in HOSTS:
            a=times[host,k]
            row.extend([f"{a['E4_ms']:,.2f}",f"{a['E5_ms']:,.2f}",f"{a['saved_pct']:.1f}%"])
        show.append(row)
    lines+=table(['Implementation','Windows E4','Windows E5','Saved','Linux E4','Linux E5','Saved'],show)
    lines+=['## Accuracy on 15 new geometries','',
        'The test covers two load directions per arm. Errors are absolute percentages relative to a numerical reference. The same test cases are counted once across languages and operating systems.']
    lines+=table(['Reference','E4 mean','E5 mean','E4 worst','E5 worst','Improved'],
            [[label]+[f'{v:.2f}%' for v in s['mean']+s['worst']]+[f"{s['improved']}/30"]
             for label,s in zip(['Original resolution','Double resolution'],scores)])
    lines+=['The finer check confirms the direction of the overall change. Individual predictions can get worse. The correction does not establish accuracy on printed Xel parts. Use measurements before relying on a narrow tolerance. All eight vessels still miss their fill band in some scenarios.','',
           '[Full prediction table](deflections.csv) · [All timings](timings.csv) · [Machine-readable evidence](verification.json)']
    md('summary',lines)
    files=sorted(DEST.iterdir())
    (DEST/'SHA256SUMS').write_text(''.join(f'{digest(f.read_bytes())}  {f.name}\n' for f in files))
    index=['# E5 results and archives','',f'[Verified E5 report](reports/{ID}/summary.md) · [Protocol](../../e5/README.md)','',
           '## Measurement attempts','']
    index+=[f"* [{m['LANE']} {key}]({key}/) ({m['STATUS']})" for key,m in info.items()]
    index+=['','## Report history','']+[f'* [{d.name}](reports/{d.name}/summary.md)' for d in sorted(DEST.parent.iterdir()) if (d/'summary.md').exists()]
    (BASE/'summary.md').write_text('\n'.join(index)+'\n')

if __name__=='__main__':
    publish(*validate())
