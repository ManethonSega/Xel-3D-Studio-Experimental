"""Recompute the evidence checks from Git, using only the Python standard library."""
from pathlib import Path
from statistics import median
import csv,gzip,hashlib,io,json,math,sys,zipfile
root=Path(sys.argv[1])
def read(p): return json.loads(p.read_text(encoding='utf8'))
count=0
crlf=0
backup=root.with_name(root.name+'-original-text.zip')
restore={}
if backup.is_file():
    with zipfile.ZipFile(backup) as z:
        restore={name:z.read(name) for name in z.namelist()}
for line in (root/'SHA256SUMS').read_text().splitlines():
    digest,name=line.split('  ',1)
    p=root/name
    raw=p.read_bytes()
    if hashlib.sha256(raw).hexdigest()!=digest:
        # Verify the original byte stream as well as the normalized Git checkout.
        assert name.startswith('E1-windows-2025/') and b'\0' not in raw,name
        original=restore[name]
        assert hashlib.sha256(original).hexdigest()==digest,name
        assert original.replace(b'\r\n',b'\n')==raw,name
        crlf+=1
    count+=1
lines=['# E1 evidence review','',f'Verified {count} files against [the recorded hashes]({root.name}/SHA256SUMS). For {crlf} Windows text files, the [original byte streams]({root.name}-original-text.zip) also matched after normalizing line endings.','']
def table(title,rows):
    lines.extend(['',title,'','| '+' | '.join(rows[0])+' |','|'+('---|'*len(rows[0]))])
    for row in rows[1:]: lines.append('| '+' | '.join(map(str,row))+' |')
    lines.append('')
engines=['python','go','rust','blood']
ref=None
selection=None
all_designs=[]
for osname in ['windows-2025','ubuntu-24.04']:
    path=root/('E1-'+osname)
    lines.extend(['## '+osname,''])
    info=read(path/'host.json')
    assert info['run']==root.name.split('-')[0]
    reports={lang:read(path/(lang+'.json')) for lang in engines}
    rows=[['Operation','Batch','Language','Wall (ms)','CPU (ms)','Speed vs scalar Python','Time saved','CV']]
    for op in ['geometry','motion','clearance','beam','all']:
        for n in ('10','100','1000'):
            for lang,r in reports.items():
                m=r['times'][n][op]
                ms=median(t['wall_ms'] for t in m['samples'])
                assert len(m['samples'])==5 and ms==m['median_ms'] and ms>0
                cpu=median(t['cpu_ms'] for t in m['samples'])
                factor=reports['python']['times'][n][op]['median_ms']/ms
                rows.append([op,n,lang,f'{ms:.6f}',f'{cpu:.6f}',f'{factor:.2f}x',f'{100*(1-1/factor):.2f}%',f'{m["cv"]:.1%}'])
    table('### Same equations by batch size',rows)
    lines.append('CV is the standard deviation divided by the mean. CPU time measures the parent process and may round to zero for short operations. Timings include the calls from Python. They exclude one-time compilation, allocation of the input and result buffers, and independent verification.')
    per=[['Engine','Max vertex or volume error','Max motion error','Max clearance error','Max beam error','Final midpoint error (mm)','Max tree MiB']]
    for lang,r in reports.items():
        with gzip.open(path/(lang+'-catalogue.csv.gz'),'rt') as f:
            data=[list(map(float,row)) for row in csv.reader(f) if not row[0].startswith('#')]
        assert len(data)==1000 and [row[0] for row in data]==list(range(1000))
        if ref is None: ref=data
        for a,b in zip(ref,data):
            assert a[:7]==b[:7] and all(math.isclose(x,y,abs_tol=1e-10,rel_tol=1e-12) for x,y in zip(a[7:],b[7:]))
        good=[int(row[0]) for row in data if row[9]<.012 and row[8]<.20 and row[10]>=11.55 and row[11]>=19]
        assert good==r['ranking']['feasible']
        def dominates(a,b):
            a=[a[7],a[8],-a[10],-a[11]]
            b=[b[7],b[8],-b[10],-b[11]]
            return all(x<=y for x,y in zip(a,b)) and any(x<y for x,y in zip(a,b))
        front=[i for i in good if not any(dominates(data[j],data[i]) for j in good)]
        assert front==r['ranking']['pareto']
        samples=r['equal_accuracy']['samples']
        assert samples[-1][1]<=.01 and all(e>.01 for n,e in samples[:-1])
        if selection is None: selection=r['ranking']['selected']
        assert len(set(selection))==5 and selection==r['ranking']['selected'] and set(selection)<=set(front)
        err=r['max_abs_error']
        per.append([lang,*[f'{err[k]:.3g}' for k in ('geometry','motion','clearance','beam')],f'{samples[-1][1]:.6g}',f'{r["resources"]["peak_tree_rss_mib"]:.1f}'])
    table('### Numerical agreement',per)
    lines.append('Geometry combines coordinate errors in mm and blank volume errors in mm³. Beam combines displacement in mm and dimensionless strain. Full values are retained in the JSON files.')
    trials=read(path/'shortlist.json')
    assert len(trials)==24
    for t in trials:
        assert t['selected']==selection and len(t['layouts'])==5
        assert all(m['bores']==6 and m['error_mm3']<1e-5 for m in t['layouts'].values())
    with zipfile.ZipFile(path/'five-layouts.zip') as z:
        assert z.testzip() is None and set(z.namelist())=={f'{i}.step' for i in selection}
        for name in z.namelist(): assert b'ISO-10303-21;' in z.read(name)
    pipeline=read(path/'pipeline.json')
    assert len(pipeline)==20
    base=pipeline[0]['product']
    for case in pipeline:
        p=case['product']
        assert p['passed'] and p['preferred']==base['preferred'] and len(p['candidates'])==3
        for c,b in zip(p['candidates'],base['candidates']):
            assert c['proof']['profile']==b['proof']['profile']
            assert abs(c['proof']['measuredML']-85)<.01 and c['slicing']['supportMM3']<.01
    with zipfile.ZipFile(path/'winning-product.zip') as z:
        assert z.testzip() is None and 'Product.step' in z.namelist()
        proof=json.loads(z.read('Checks.json'))
        assert hashlib.sha256(z.read('Product.step')).hexdigest()==proof['stepHash']
        assert any(n.endswith('.stl') for n in z.namelist())
        plate=next(n for n in z.namelist() if n.endswith('.3mf'))
        with zipfile.ZipFile(io.BytesIO(z.read(plate))) as inner: assert inner.testzip() is None
    all_designs.append(base)
    lines.append('All 24 shortlist trials reopened five valid three-link layouts. All 20 capacity trials preserved the same three radial profiles and choice. The saved STEP, STL and 3MF archive passed integrity checks.')
for a,b in zip(*[d['candidates'] for d in all_designs]):
    assert abs(a['volume']-b['volume'])<.01
    assert abs(a['proof']['measuredML']-b['proof']['measuredML'])<.001
assert all_designs[0]['preferred']==all_designs[1]['preferred']
lines.extend(['','## Cross-platform review','',f'All 8,000 recorded candidate rows agree within the stated numerical tolerances. The independent screening and dominance checks found {len(good)} feasible candidates and {len(front)} non-dominated alternatives. All four implementations on both hosts selected {selection}.'])
print('\n'.join(lines))
