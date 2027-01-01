"""Exercise a separate tool client and the embedded printer panel."""
from playwright.sync_api import expect
from workflow import Server
from design import cmd

def start(server):
    return server.call('design_model',action='create',kind='panel',title='Full scale')

def exercise(page,ui,initial,server,saved):
    m=initial['structuredContent']
    assert not m['fit']['fits'] and m['fit']['usable']==[210,210,250]
    assert m['fit']['options'][0]['reasons']==['X exceeds by 390 mm','Y exceeds by 190 mm']
    def fit(size,**kwargs):
        return cmd(server,'fit',sizes=[size],printer=kwargs)['fits'][0]
    assert fit([210,210,250])['fits']
    assert fit([210,210,251])['options'][0]['reasons']==['Z exceeds by 1 mm']
    assert fit([80,80,200],raft=51)['options'][0]['reasons']==['Z exceeds by 1 mm']
    assert not fit([205,30,4],brim=2,support=1)['fits']
    assert fit([205,30,4],brim=2.5,spacing=15)['fits']
    assert fit([160,160,1],shape='circle')['options'][0]['reasons'][0].startswith('Corner outside')
    assert fit([120,160,1],shape='circle',x=210)['fits']
    assert not fit([200,200,10],exclude=[[100,100,20,20]])['fits']
    shifted=fit([50,80,5],exclude=[[90,80,40,60]])['options'][0]['origin']
    assert shifted[0]+50<=90 or shifted[0]>=130 or shifted[1]+80<=80 or shifted[1]>=140
    assert fit([190,100,1],x=120,y=220,orientation='flat')['selected']==1
    assert fit([215,110,40],orientation='any')['selected']>1
    assert not fit([215,110,40],orientation='flat')['fits']
    for p in [dict(nozzle=0),dict(margin=110),dict(exclude=[[0,0,500,40]]),dict(shape='oval'),dict(bridgeLimit=2),dict(bridgeLimit=81),dict(overhang=91),dict(shrink=-1),dict(density=0)]:
        server.call('design_model',bad=True,action='fit',sizes=[[1,1,1]],printer=p)
    print('PASS 1 mm height, corner, exclusion, translated placement, footprint, margins, rotations and allowances')
    project=m['project']
    def loc(k):return ui.locator('#'+k)
    def click(k):
        loc(k).click()
        expect(ui.locator('#designer[data-working]')).to_have_count(0)
        assert not ui.locator('#note.error').count(),loc('note').inner_text()
    click('prepareTab')
    loc('printer').locator('summary').first.click()
    loc('advancedPrinter').locator('summary').click()
    loc('setupLabel').locator('xpath=ancestor::details[1]/summary').click()
    expect(loc('fitReasons')).to_contain_text('390 mm')
    loc('pr-shape').select_option('circle')
    loc('pr-x').fill('810')
    loc('pr-material').fill('PETG')
    loc('pr-grade').fill('Test grade')
    for k,v in [('bridgeLimit',27),('overhang',44),('shrink',1.2),('density',1.25),('nozzle',5)]:loc('pr-'+k).fill(str(v))
    loc('pieceMaterials').fill('S1=PETG; S2=PLA')
    loc('printer').screenshot(path=saved.parent/'Printer-profile.png')
    click('checkFit');expect(loc('fitTitle')).to_contain_text('Envelope fits')
    expect(loc('screen')).to_contain_text('Thin nominal feature')
    loc('setupLabel').fill('Circular preset');click('saveSetup');click('applyPrinter')
    expect(loc('rev')).to_have_text('R2')
    new=cmd(server,'open',project=project)
    assert new['dimensions']==m['dimensions'] and new['printer']['pieces']=={'S1':'PETG','S2':'PLA'}
    assert new['printer']['bridgeLimit']==27
    assert new['printer']['density']==1.25 and new['printer']['y']==810
    loc('pr-material').fill('ASA');click('applyPrinter')
    after=cmd(server,'open',project=project)
    assert new['dimensions']==after['dimensions'] and new['fit']==after['fit']
    assert new['studyKey']!=after['studyKey'] and after['materialStudies'].startswith('Outdated')
    assert all(after['printer'][k] is None for k in ['density','shrink','overhang','bridgeLimit'])
    expect(loc('properties')).to_contain_text('unknown')
    click('allSetups');click('useSetup')
    assert loc('pr-material').input_value()=='PETG' and loc('pr-bridgeLimit').input_value()=='27'
    click('applyPrinter')
    client=Server()
    try:
        preset=cmd(client,'setups')['setups'][0]
        assert preset['label']=='Circular preset'
        box=cmd(client,'create',kind='box',setupId=preset['id'])
        assert box['printer']==new['printer']
        changed=cmd(client,'edit',project=box['project'],base=1,printer={'x':300})
        assert changed['printer']['x']==300 and cmd(client,'setups')['setups'][0]==preset
        assert cmd(client,'open',project=project)['printer']==new['printer']
    finally:client.close()
    print('PASS local profiles, properties, per-piece assignments, material invalidation, no resize or preset mutation')
