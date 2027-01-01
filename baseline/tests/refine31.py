"""Recorded ChatGPT input for the five existing fixtures. No solids or scoring rules."""
import json
from pathlib import Path
from assembly_check import asset,OUT
from zipfile import ZipFile

def prepare(plan,name,condition):
    row=json.loads(Path(__file__).with_name('briefs31.json').read_text())[name]
    task=dict(source='observed',uncertainty='Hidden surfaces and physical fit need confirmation.',**row)
    plan['sculpt']=task
    if condition!='R':
        b=plan['direction']['design']['brief']
        b.pop('alternatives',None)
        b.pop('reshape',None)
    if condition=='S':
        task.update(edits=[],scalar=True)

def verify(s,m,name,condition):
    g=m['mechanism']['outside']['direction']['geometry']
    assert g['step']==m['asset'] and g['sectionSegments']>0 and g['solids']>0
    assert any(o['edited'] for o in g['features'])==(condition!='S')
    with ZipFile(OUT/f'Fidelity-{name}.zip') as z:
        assert z.read('Geometry.png')==asset(s,g['image'])
        (OUT/f'Run31-{name}-{condition}.png').write_bytes(z.read('Geometry.png'))
        (OUT/f'Run31-{name}-{condition}.json').write_text(json.dumps(g,indent=2))
