"""Generate E4 reports only from archived inputs and verified raw results."""
import csv, os, statistics, json
from audit import BASE,HOSTS,validate,digest,read,check
from protocol import np, e, ROOT
from experiment import specimens

RUNS={'experiment':'53282551259-1','elastic':'53282716034-1'}
NAMES=dict(zip(e.LANGS,['Original Xel','Scalar Python','NumPy','Go','Rust','Blood']))
OS=dict(zip(HOSTS,['Windows','Linux']))
LABEL={'motion':'Linkage','arm':'Arm','vessel':'Vessel'}
ID=os.getenv('GITHUB_RUN_ID','local')+'-'+os.getenv('GITHUB_RUN_ATTEMPT','1')
DEST=BASE/'reports'/ID

def table(header,records):
    return ['','| '+' | '.join(header)+' |','|'+'---|'*len(header)]+[
            '| '+' | '.join(map(str,row))+' |' for row in records]+['']

def md(name,lines):
    (DEST/(name+'.md')).write_text('\n'.join(lines)+'\n',encoding='utf8')

def csv_file(name,header,rows):
    with (DEST/(name+'.csv')).open('w',newline='',encoding='utf8') as f:
        writer=csv.writer(f,lineterminator='\n')
        writer.writerow(header)
        writer.writerows(rows)

def speed(data):
    fields=['total','search_and_select','nominal_checks','stress','coupons','new_cad','repeat_cad','edit_cad']
    lines=['# Equal-output times in milliseconds','',
           'One round searches 12,288 designs, evaluates both selectors, checks all 25 finalists, runs 1,089 tolerance and load cases, makes 100 coupon predictions and delivers 15 reopened STEP files. Each brief returns the E3 mixed set. The stress screen flags weak designs without silently replacing them.','',
           'Round 0 warms up each implementation. Times below are medians of the next three rounds, with the three full totals shown individually. Short, shuffled hosted trials can suggest differences but cannot establish a winner between near ties. Compare implementations within a host. The two hosts use different processors.','',
           'Fresh total sums search, nominal verification, stress screening, coupon prediction and fresh CAD. Repeat and edit are separate CAD-only timings. Timing excludes compilation, process startup, the external archive audit, model storage, fitting coupon coefficients, shared finite element analysis and slicing. A sum of median stage times need not equal the median total.','']
    raw=[]
    med={}
    for system,platform in OS.items():
        h=data[system]['host']
        lines+=['## '+platform,'',h['os']+' · '+h['cpu'],'']
        summary=[]
        details=[]
        for k,name in NAMES.items():
            rounds=[]
            for j in range(4):
                group=[]
                for t in e.TASKS:
                    r,=[r for r in data[system]['trials'] if (r['lang'],r['task'],r['round'])==(k,t,j)]
                    values=[r['ms'],r['search_ms'],r['check_ms'],r['sweep']['ms'],r['coupon_ms']]+[
                            r['cad'][p]['clock']['ms'] for p in ['new','repeat','edit']]
                    group.append(values)
                    raw.append([platform,k,j,t]+values)
                rounds.append(np.sum(group,axis=0))
            a=np.array(rounds[1:])
            vals=np.median(a,axis=0)
            med[system,k]=vals[0]
            summary.append([name]+[f'{v:.2f}' for v in [*a[:,0],vals[0]]]+[f'{(1-vals[0]/med[system,"xel"])*100:.1f}%'])
            details.append([name]+[f'{v:.2f}' for v in vals[1:]])
        lines+=table(['Implementation','1','2','3','Median','Time saved vs Xel'],summary)
        lines+=table(['Implementation','Search + select','Nominal checks','Stress','Coupons','Fresh CAD','Repeat CAD','Edit CAD'],details)
    lines+=['[All phase and brief times, including warm-up](timings.csv)']
    md('speed',lines)
    csv_file('timings',['platform','implementation','round','brief']+[x+'_ms' for x in fields],raw)
    return [[name]+[f'{med[host,k]:,.2f}' for host in HOSTS]+
            [f'{(1-med[host,k]/med[host,"xel"])*100:.1f}%' for host in HOSTS] for k,name in NAMES.items()]

def tolerance(prior,refs):
    reason={'motion':['deflection','strain','clearance','travel'],'arm':['vertical','lateral','strain'],
            'vessel':['low fill','high fill','height','slope','foot']}
    inputs={'motion':['ground','crank','rod','follower','width','thickness'],
            'arm':['kind','width','height','wall','modulus_MPa','load_ratio'],
            'vessel':['radius_bias','height_bias','inner_height']+['r'+str(i) for i in range(17)]}
    outputs={'motion':['deflection','strain','gap','travel'],'arm':['vertical','lateral','strain_v','strain_l'],
             'vessel':['fill_mL']}
    lines=['# Which E3 designs held up?','',
           'All 25 met their original nominal checks. Each design below is counted once, even when both selectors chose it. A pass requires every signed margin to be at least negative 0.0000001. The scenarios are deterministic sensitivity checks. Their frequencies do not estimate manufacturing yield.','',
           'All six implementations on each system returned the same decisions. The downloadable rows use the numerical reference, with each implementation’s own arrays preserved in the raw archives.']
    overview=[]
    allrows=[]
    for t in e.TASKS:
        ref=refs[t]
        a=prior[t]
        n=len(a['ids'])
        cases=len(ref['values'])//n
        margins=ref['margins'].reshape(n,cases,-1)
        passes=margins.min(axis=2)>=-1.e-7
        check(passes[:,0].all(),'nominal rejected')
        rows=[]
        cases_out=[]
        for j,i in enumerate(a['ids']):
            flags=[x for x in ['fixed','mixed'] if i in a[x]]
            failed=[name for name,margin in zip(reason[t],margins[j].min(axis=0)) if margin< -1e-7]
            rows.append([i,', '.join(flags),f'{passes[j].sum()}/{cases}',', '.join(failed) or 'None'])
            allrows.append([t,i,' '.join(flags),' '.join(map(str,a['params'][j])),cases,int(passes[j].sum()),' '.join(failed)])
            for f in range(cases):
                idx=j*cases+f
                cases_out.append([i,f,int(passes[j,f]),*ref['inputs'][idx],*ref['values'][idx],*margins[j,f]])
        csv_file(t,['id','case','pass']+inputs[t]+outputs[t]+['margin_'+z for z in reason[t]],cases_out)
        good=passes.all(1)
        ids=np.array(a['ids'])[good].tolist()
        overview.append([LABEL[t],n,cases,int(good.sum()),', '.join(map(str,ids)) or 'None'])
        lines+=['','## '+LABEL[t],'',f'[All {n*cases} cases]({t}.csv)']+table(['ID','Selector','Passed','Failed criteria'],rows)
    csv_file('finalists',['task','design_id','selectors','E3_ticks','cases','passes','failed_criteria'],allrows)
    lines+=['### How sensitive is the fill target?','',
            'Uniform interior radius error changes capacity even if the height is exact. The last two columns give the radius changes that would take an otherwise exact part to 85 or 85.5 mL. They are calculated by integrating the four conical segments at the fixed designed height. They are specific to capacity, with no allowance for height error.']
    rows=[]
    for i,block in zip(prior['vessel']['ids'],np.array_split(refs['vessel']['inputs'],8)):
        h=block[0,2]
        r=block[0,3::4]
        a,b=r[:-1],r[1:]
        vol=lambda dr:float(np.pi*h/12000*np.sum((a+dr)**2+(a+dr)*(b+dr)+(b+dr)**2))
        def root(goal):
            lo,hi=-1.,1.
            for _ in range(55):
                mid=(lo+hi)/2
                if vol(mid)<goal:lo=mid
                else:hi=mid
            check(abs(vol(mid)-goal)<1.e-8,'volume inversion')
            return mid
        rows.append([i]+[f'{x:.4f}' for x in [vol(0),vol(-.1),vol(.1),root(85),root(85.5)]])
    lines+=table(['ID','Nominal mL','At -0.10 mm','At +0.10 mm','Lower bias mm','Upper bias mm'],rows)
    lines+=['The full 0.5 mL band is narrower than the capacity shift across the tested radial biases for every vessel. Recentring the nominal fill alone cannot cover that spread. Test the printer’s actual dimensional bias and scatter before treating the capacity as achieved.']
    md('tolerances',lines)
    return overview

def accuracy(refs,results,physical):
    fe=results[HOSTS[1]]['fe']
    stats=[]
    rows=[]
    largest=0.
    for r in fe:
        for j,label in enumerate(['vertical','lateral']):
            mesh=[s['tip_mm'][j] for s in r['meshes']]
            rows.append([r['id'],label]+[f'{v:.5f}' for v in [r['beam_mm'][j],*mesh]]+
                        [f"{r['change_pct'][j]:.2f}%",f"{r['beam_error_pct'][j]:+.2f}%"])
            largest=max(largest,abs(r['beam_error_pct'][j]))
    max_change=max(max(r['change_pct']) for r in fe)
    pose=results[HOSTS[1]]['motion']
    delta=max(float(abs(m[:,2]-pose['4097'][:,2]).max()) for m in pose.values())
    lines=['# Model accuracy and limits','','## Arm deflection','',
           'Deflection in mm at the load point. Each row represents a separate load direction. Signed bias is (beam / fine mesh minus 1) × 100. A negative value means that the fast calculation predicts less motion. The change between meshes is relative to the fine result.','',
           f'The largest absolute difference from the fine mesh was {largest:.2f}%. The largest change from the middle mesh to the fine mesh was {max_change:.2f}%. The mesh study is a numerical comparison, with no bound on error against an actual print. The table uses Linux, with Windows agreement checked at each resolution.']
    lines+=table(['ID','Load','Beam','Coarse','Middle','Fine','Last change','Beam bias'],rows)
    lines+=['## Motion resolution','',
            f'Across the 585 cases, the largest difference in sampled minimum gap between any of 65, 257 and 1,025 poses and the 4,097-pose check was {delta:.3g} mm. These checks cover joint-to-bar distances over the specified angle interval. They do not prove continuous collision freedom.','',
            '## External beam data','',
            '[Data source and scope](../../../../e4/source.md) · [All predictions](predictions.csv)','',
            'Ten specimens contribute five readings each. Fit one effective modulus per held-out specimen from the other four specimens of that same material, using only small-deflection readings. The ten readings above 10 mm are excluded from fitting and reported separately. MAPE is mean absolute percentage error. Bias is predicted minus measured.']
    ids,b,h,f,y,x,mod,_=specimens()
    pred=refs['arm']['coupons']
    csv_file('predictions',['specimen','b_mm','h_mm','F_N','measured_mm','primary','held_out_E_MPa','E3_mm','calibrated_mm'],
             zip(ids,b,h,f,y,y<=10,mod,pred[:,0],pred[:,1]))
    for label,idx in [('Primary',y<=10),('Virgin',np.char.startswith(ids,'V')&(y<=10)),
                      ('Recycled',np.char.startswith(ids,'R')&(y<=10)),('Extrapolation',y>10)]:
        for j,name in enumerate(['2,150 MPa','Held out']):
            diff=pred[idx,j]-y[idx]
            stats.append([label,name,len(diff),f'{diff.mean():+.3f}',f'{abs(diff).mean():.3f}',
                          f'{np.sqrt(np.mean(diff**2)):.3f}',f'{(abs(diff)/y[idx]).mean()*100:.2f}%'])
    lines+=table(['Subset','Model','Readings','Bias mm','MAE mm','RMSE mm','MAPE'],stats)
    lines+=['The primary set combines the next two material rows. The model was calibrated within one study. This result cannot be transferred directly to Xel geometry, a different print profile or another printer.','',
            '## Physical Xel observations','',
            f'{len(physical)} recorded comparisons. '+('See direct.json for source-linked results.' if physical else
            'Pending. The repo contains no direct test measurements of the Xel finalists. Sliced estimates, simulations and external coupons do not establish physical performance.')]
    (DEST/'direct.json').write_text(json.dumps(physical,indent=2)+'\n')
    md('accuracy',lines)
    return largest,max_change,stats[0][-1],stats[1][-1]

def publish(prior,refs,results,stats,physical):
    DEST.mkdir(parents=True,exist_ok=False)
    timings=speed(results)
    robust=tolerance(prior,refs)
    maximum,change,base,fit=accuracy(refs,results,physical)
    index=[]
    for lane,identifier in RUNS.items():
        path='../../'+identifier+'/'
        index.append([lane,f'[{identifier}]({path})',str(stats[lane]),f'[SHA256]({path}SHA256SUMS)']+
                     [f'[{OS[host]}]({path}{lane}-{host}/)' for host in HOSTS])
    evidence=['# Cross-platform verification','',
              'The two immutable measurement directories include the numerical trial matrices, generated sources, compiler and package records, execution logs, host data, STEP bytes, solver inputs and outputs, and manifests. The stored SHA-256 lists were recomputed from all files before this report was generated.']
    evidence+=table(['Run','Archive','Hashed files','Manifest','Windows','Linux'],index)
    evidence+=table(['Host','STEP results','Distinct STEP files reopened','Maximum numerical difference'],
                    [[OS[h],stats[h]['step_records'],stats[h]['unique_steps'],f"{stats[h]['max_difference']:.3g}"] for h in HOSTS])
    evidence+=['The count includes warm-up and intentionally reused files. Search was replayed against the pinned E3 finalists, with separate all-pairs dominance checks. Each of 144 numerical trial records was verified against its reference, including genes, objectives, margins, frontier and selections. Every model hash was matched to its input, phase and inspection results. Each distinct STEP file was reopened from the stored bytes. Repeats had to reuse all five exact files. Edits had to reuse four and change the first one.','',
               'The elastic solver passed five pure-bending controls per platform. All 24 arm meshes per system were checked for equilibrium and virtual work. Displacements were compared across the platforms and pose grids were checked against the 257-pose implementation results. The observation importer rejected seven invalid test cases.','',
               'Checks cover these numerical fixtures and the files listed here. They do not certify manufacturing accuracy, product safety or the production application.']
    md('verification',evidence)
    lines=['# Experimental Run E4','','[Speed by stage](speed.md) · [Design tolerances](tolerances.md) · [Accuracy](accuracy.md) · [Evidence and raw data](verification.md) · [Method](../../../../e4/README.md)','',
           '**The six implementations agreed on the choices and all tested pass/fail decisions.** The same CAD and search pipeline used each implementation’s numerical functions. Accuracy against physical Xel prints is '+('limited to the observations in direct.json.' if physical else '**pending**.'),'',
           '## Time to search, screen and return 15 checked models','',
           'Median milliseconds over three measured rounds per host. The timing includes E4 sensitivity tests. The more expensive shared 3D solver ran separately.']
    lines+=table(['Implementation','Windows ms','Linux ms','Windows saved','Linux saved'],timings)
    lines+=['Rust and Blood were close enough that their timing ranges overlap on each platform. NumPy offers a large improvement while retaining the existing language. Scalar Python was slower than the control.','',
            '## Designs passing every tested scenario','',
            'The test covers the union of E3’s fixed and mixed shortlists for seed 3101. All 25 designs were feasible at nominal dimensions. Each row counts distinct designs, with both operating systems checking the same cases.']
    lines+=table(['Brief','Designs','Cases each','Passed all','Passing E3 IDs'],robust)
    lines+=[f'The fast beam model differed from the fine 3D simulation by up to {maximum:.1f}%. The last mesh refinement changed deflection by at most {change:.2f}%. In the separate external PLA comparison, mean absolute percentage error was {base} at 2,150 MPa and {fit} with calibration from other specimens in the same material group.','',
            'Use sensitivity results when choosing designs. An efficient implementation cannot compensate for material assumptions or dimensions that the printer cannot reproduce.','',
            '[Finalist index](finalists.csv) · [All measured times](timings.csv) · [External coupon predictions](predictions.csv)']
    md('summary',lines)
    (DEST/'verification.json').write_text(json.dumps(dict(runs=RUNS,stats=stats,review=ID,commit=os.getenv('GITHUB_SHA')),indent=2)+'\n')
    files=sorted(DEST.iterdir())
    (DEST/'SHA256SUMS').write_text(''.join(f'{digest(f.read_bytes())}  {f.name}\n' for f in files))
    links=['# E4 evidence index','','[Full comparison](reports/'+ID+'/summary.md) · [Numerical audit](reports/'+ID+'/verification.md) · [Source and protocol](../../e4/README.md)','',
           'All archived attempts remain in their original directories. Each report identifies the input attempts used for that comparison.','']
    for p in sorted(BASE.iterdir()):
        if (p/'run.json').is_file():
            info=read(p/'run.json')
            links.append(f"* [{info['LANE']} {p.name}]({p.name}/) ({info['STATUS']})")
    links+=['','## Report history','']+[f'* [{p.name}](reports/{p.name}/summary.md)' for p in sorted(DEST.parent.iterdir()) if (p/'summary.md').exists()]
    (BASE/'summary.md').write_text('\n'.join(links)+'\n')

if __name__=='__main__':
    publish(*validate(RUNS))
