"""New GPT-authored test inputs after a86be60c. Same client and production tools for each."""
import json,sys
from pathlib import Path
from assembly_check import invoke,setup,files,asset,OUT
from outside_check import slot,block
from workflow import Server
from zipfile import ZipFile

def test(s,name):
    setup(s)
    r=json.loads(Path(__file__).with_suffix('.json').read_text())[name]
    task=r['brief']
    rows=r['rail']
    shape=dict(type='skin',sections=rows,frame='XY')
    mount=dict(name='Contour',op='new',part='Shell',shape=shape,color='#377873')
    dimension=dict(name='Width',source='design',unit='mm',targets=[['Contour',['sections',1,3]]],range=r['range'])
    b=dict(mode='Invent',request=task,keep=[r['protect']],explore=[r['cue']],freedom='high',
           goals=[dict(control='Width',phrase=r['cue'],direction='increase')])
    plan=dict(intent=task,minimum=.32,bounds=r['bounds'],forms=[mount],
              direction=dict(cues=[r['protect'],r['cue']],views=[],design=dict(scale='millimetres',variables=[dimension],brief=b)),
              sculpt=dict(source='user',section=r['section'],effect=r['cue'],evidence='Side, plan and horizontal section',uncertainty='Physical retention pending',
                          edits=[dict(name='Contour',set=r['edit'])],probes=r['probes']))
    # Include the stationary structure in the exterior projection.
    for i,(part,op,profile) in enumerate(r['features']):
        if op=='new':
            plan['forms'].append(dict(block('Fixed'+str(i),profile),part=part,op=op))
    a=invoke(s,action='study' ,outside=json.dumps(plan))['structuredContent']
    assert a.get('passed'),str(a)[:520]
    features=[slot(f) for f in plan['forms']]
    for part,op,profile in r['features']:
        if op!='new': features.append(dict(block('Tool',profile)['shape'],part=part,op=op))
    art=dict(brief=task,eye=[1,-1.7,1.3],aspect=1.5,instructions=r['instructions'],
             concepts=[dict(name='Study',features=features,colors={k:'#347478' for k in set(f['part'] for f in features)})])
    if 'revolutes' in r:art['revolutes']=r['revolutes']
    m=invoke(s,action='correct',kind='form',title=name,studioRender=True,art=json.dumps(art),envelope=a['envelope'],decision=r['protect'])['structuredContent']
    assert m.get('saved') and m['passed'],str(m)[:680]
    files(s,m)
    machine=m['mechanism']
    if art.get('revolutes'):
        assert machine['sweepCheck']['poses']==121
    g=machine['outside']['direction']['geometry']
    assert g['checks'] and g['step']==m['asset']
    dest=OUT/f'Run31-{name}.zip'
    dest.write_bytes(b''.join(asset(s,key) for key in machine['archive']))
    with ZipFile(dest) as z:
        assert z.read('Geometry.png')==asset(s,g['image'])
        (OUT/f'Run31-{name}.png').write_bytes(z.read('Geometry.png'))
    print(name,g['checks'],g['solids'],g['step'])
    # Negative controls are outside the trial count. They exercise the same live server.
    import copy
    assert len(g['samples'])==3 and g['review']=='pending'
    def reject_study(p,expected):
        row=invoke(s,action='study',outside=json.dumps(p))['structuredContent']
        assert not row.get('passed') and expected in row.get('reason',''),str(row)[:380]
        print('REJECT',row['reason'],flush=True)
    t=copy.deepcopy(plan)
    t['sculpt']['evidence']=''
    reject_study(t,'evidence')
    t=copy.deepcopy(plan)
    t['sculpt']['edits'][0]['set']={'color':'#125868'}
    reject_study(t,'Unsupported surface property')
    def blocked(envelope,expected):
        row=invoke(s,action='correct',kind='form',title='Negative control',studioRender=True,art=json.dumps(art),envelope=envelope,decision=r['protect'])['structuredContent']
        assert not row.get('saved') and not row.get('passed') and expected in str(row),str(row)[:520]
        print('REJECT',row.get('reason'),flush=True)
    if art.get('revolutes'):
        # Place a stop clear of the starting pose but inside the swept region.
        features.append(dict(block('Stop','circle(2).extrude(10).translate((0,24,0))')['shape'],part='Dial',op='add'))
        blocked(a['envelope'],'Interference at pose')
    for probe in plan['sculpt']['probes']:
        if probe['mode']=='wall':
            probe['min']=35
            bad=invoke(s,action='study',outside=json.dumps(plan))['structuredContent']
            assert bad.get('passed')
            blocked(bad['envelope'],'Failed fitted wall probe')
    assert asset(s,m['asset'])[:15].startswith(b'ISO-10303-21')
if __name__=='__main__':
    s=Server()
    try:test(s,sys.argv[1])
    finally:s.close()
