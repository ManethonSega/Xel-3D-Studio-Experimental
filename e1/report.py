"""Standard library only. Compare the archived evidence from two independent hosts."""
from pathlib import Path
import math,json,os,statistics,sys,traceback,hashlib
root=Path(sys.argv[1])
engines=['xel','python','go','rust','blood']
med=statistics.median
def read(p): return json.loads(p.read_text(encoding='utf8'))
def save():
    (root/'README.md').write_text('\n'.join(lines)+'\n',encoding='utf8')
    (root/'SHA256SUMS').write_text(''.join(f'{hashlib.sha256(p.read_bytes()).hexdigest()}  {p.relative_to(root)}\n'
        for p in sorted(root.glob('**/*')) if p.is_file() and p.name!='SHA256SUMS'))
lines=['# E1 measurements','',f'Run [{root.name}](https://github.com/ManethonSega/Xel-3D-Studio-Experimental/actions/runs/{root.name.split("-")[0]}) on commit `{os.getenv("GITHUB_SHA")}`. The two measurement jobs reported **{os.getenv("MEASURE_STATUS")}**.','']
def table(title,rows):
    lines.extend(['',title,'','| '+' | '.join(rows[0])+' |','|'+('---|'*len(rows[0]))])
    for row in rows[1:]: lines.append('| '+' | '.join(map(str,row))+' |')
    lines.append('')
try:
    parity=[]
    hosts=[]
    for osname in ['ubuntu-24.04','windows-2025']:
        p=root/('E1-'+osname)
        host=read(p/'host.json')
        hosts.append(host)
        lines.extend(['## '+osname,'',host['cpu']+', '+str(host['logical_cores'])+' logical CPUs. '+('CUDA detected.' if host['cuda_device'] else 'No CUDA device reported. GPU timing unavailable.'),''])
        x={k:read(p/(k+'.json')) for k in engines}
        times=lambda k,n,op:x[k]['times'][str(n)][op]['median_ms']
        rows=[['Engine','10 designs (ms)','100 (ms)','1,000 (ms)','Speed vs Xel at 1,000','Time saved','Peak process tree MiB']]
        for k,r in x.items():
            ratio=times('xel',1000,'shared')/times(k,1000,'shared')
            rows.append([k,*[f'{times(k,n,"shared"):.4f}' for n in (10,100,1000)],f'{ratio:.2f}x',f'{100*(1-1/ratio):.1f}%',f'{r["resources"]["peak_tree_rss_mib"]:.1f}'])
        table('### Same three outputs, motion, clearance and beam response',rows)
        lines.append('Xel runs its general routines per design. The four E1 paths batch a fixed topology and specialize the beam. The difference includes both algorithm specialization and language effects.')
        rows=[['1,000 designs (ms)','Vertices','Motion','Clearance','Beam','All four','Max motion error (mm)','Max gap error (mm)']]
        for k in engines[1:]:
            r=x[k]
            rows.append([k,*[f'{times(k,1000,v):.5f}' for v in ['geometry','motion','clearance','beam','all']],
                         *[f'{r["max_abs_error"][v]:.3g}' for v in ['motion','clearance']]])
        table('### Same equations in each implementation',rows)
        rows=[['Engine','Verified in 50 ms','Pass screen','To 0.01 mm (ms)','1 process (ms)','2 processes (ms)','Parallel speedup']]
        for k in engines[1:]:
            r=x[k]
            pp=[r['parallel'][i]['median_ms'] for i in ['1','2']]
            rows.append([k,*[med(t[v] for t in r['equal_time']) for v in ['completed','passing']],f'{r["equal_accuracy"]["timing"]["median_ms"]:.4f}',*[f'{s:.3f}' for s in pp],f'{pp[0]/pp[1]:.2f}x'])
            parity.append((r['ranking'],r['equal_accuracy']['samples'][-1][0]))
        table('### Fixed time, fixed accuracy and two-worker scaling',rows)
        rank=parity[-1][0]
        lines.append(f'{len(rank["feasible"])} of 1,000 passed the numerical screen. {len(rank["pareto"])} non-dominated. Diverse selection by zero-based ID {rank["selected"]}.')
        audit=read(p/'audit.json')
        assert len(audit['negative_controls'])==5
        assert all(audit['volume'][k]==0 for k in engines[1:])
        trials=read(p/'shortlist.json')
        rows=[['Engine','Screen (ms)','Review (ms)','CAD (ms)','Total (ms)','Speed vs Xel','Time saved']]
        for k in ['xel','python','numpy','go','rust','blood']:
            subset=[t for t in trials if t['engine']==k and t['round']>0]
            assert len(subset)==3 and all(t['selected']==rank['selected'] for t in subset)
            vals=[med(t[field] for t in subset) for field in ('kernels_ms','review_ms','cad_ms','wall_ms')]
            if k=='xel': first=vals[-1]
            rows.append([k,*[f'{v:.2f}' for v in vals],f'{first/vals[-1]:.3f}x',f'{100*(1-vals[-1]/first):.1f}%'])
        table('### Same 1,000 designs to five selected and reopened STEP layouts',rows)
        lines.append(f'[Five STEP layouts]({p.name}/five-layouts.zip) · [Selected parameters]({p.name}/selection.json) · [All repetitions]({p.name}/shortlist.json)')
        lines.append('Each column reports its own median. For Xel, the three frozen numerical routines are paired with the NumPy blank geometry control. All paths share the ranking and CAD code.')
        pipe=read(p/'pipeline.json')
        rows=[['Engine','Median (ms)','Speed vs Xel','Time saved','Individual trials (ms)']]
        for k in engines:
            vals=[r['wall_ms'] for r in pipe if not r['warmup'] and r['engine']==k]
            assert len(vals)==3
            if k=='xel': baseline=med(vals)
            rows.append([k,f'{med(vals):.1f}',f'{baseline/med(vals):.3f}x',f'{100*(1-med(vals)/baseline):.2f}%',', '.join(f'{v:.1f}' for v in vals)])
        table('### Run 35 capacity workflow with the volume integral replaced',rows)
        lines.append(f'[Full records]({p.name}/pipeline.json) · [Preview]({p.name}/capacity.png) · [Checked Xel product]({p.name}/winning-product.zip)')
    assert hosts[0]['design_sha256']==hosts[1]['design_sha256']
    assert all(v==parity[0] for v in parity)
    left,right=[read(root/('E1-'+o)/'pipeline.json')[0]['product'] for o in ['ubuntu-24.04','windows-2025']]
    assert left['preferred']==right['preferred']
    for a,b in zip(left['candidates'],right['candidates']):
        assert abs(a['volume']-b['volume'])<.01 and abs(a['proof']['measuredML']-b['proof']['measuredML'])<.001
        assert max(abs(a['dimensions'][k]-b['dimensions'][k]) for k in a['dimensions'])<.001
    assert os.getenv('MEASURE_STATUS')=='success'
    lines.extend(['','## Cross-platform checks passed','','Matching inputs, feasibility decisions, Pareto frontier, selected IDs, accuracy refinement level and capacity design choice. All three reopened products agree within 0.001 mm in dimensions, 0.01 mm³ in volume and 0.001 mL in capacity.'])
except Exception:
    lines.extend(['','## Incomplete run','','See the job logs and retained partial results.','', '~~~',traceback.format_exc(),'~~~'])
    raise
finally:
    save()
