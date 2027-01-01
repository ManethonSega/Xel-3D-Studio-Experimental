"""Material and joint compatibility, revision recovery and printer constraints."""
import json
from playwright.sync_api import expect
from design import cmd
from jobs import parse

def start(server):
    cmd(server,'create',kind='box',title='Small insert',dimensions={'width':20,'depth':20},printer={'material':'PETG'})
    return server.call('design_model',action='create',kind='panel',title='Keys',
        printer={'material':'PLA','pieces':{'S2':'PETG'},'orientation':'flat'},
        split={'mode':'grid','grid':[3,2,1],'style':'loose','seam':'J1'})

def exercise(page,ui,initial,server,saved):
    page.set_default_timeout(12000)
    def loc(k):return ui.locator('#'+k)
    def click(k,error=''):
        loc(k).click()
        expect(ui.locator('#designer[data-working]')).to_have_count(0,timeout=40000)
        if error:expect(loc('note')).to_contain_text(error)
        else:assert not ui.locator('#note.error').count(),loc('note').inner_text()
    def fill(k,v):loc(k).fill(str(v))
    def select(k,v):loc(k).select_option(str(v))
    def expand(k):
        if not loc(k).evaluate('e=>e.open'):loc(k).locator('summary').first.click()
    def grab(k):
        saved.unlink(missing_ok=True);click(k)
        return saved.read_bytes()
    def manifest():return json.loads(grab('manifestFile'))
    expect(loc('rev')).to_have_text('R1')
    expect(loc('splitTitle')).to_contain_text('1 separate key',timeout=30000)
    click('exportTab');expand('mix');click('findParts');click('addExtra');click('pack')
    m=manifest()
    assert len(m['pieces'])==8
    for plate in m['plates']:
        assert len({r['material'] for r in m['pieces'] if r['plate']==plate})==1
    assert {r['name'] for r in m['pieces']}=={'S1','S2','S3','S4','S5','S6','whole','K1'}
    first=parse(grab('reprint'))
    expand('placement');fill('placeX',900);click('move','Check placement')
    assert manifest()==m
    fill('placeX',5);select('turn','YXZ');click('move')
    assert manifest()['pieces'][0]['order']=='YXZ'
    print('PASS loose key, mixed parts, separate materials, manual turn and collision rejection',flush=True)
    click('prepareTab');expand('printer');fill('pr-x',420);fill('pr-y',420);click('publish')
    click('designTab');select('past',1);click('openPast')
    expect(loc('jobVersion')).to_contain_text('Earlier geometry')
    assert manifest()['pieces'][0]['order']=='YXZ' and list(parse(grab('reprint')))==list(first)
    assert loc('pack').is_disabled()
    click('files');click('refreshModel')
    assert loc('rev').inner_text()=='R2'
    print('PASS earlier revision, job reopening and reprint scope',flush=True)
    click('files');click('newDesign');select('typePick','box');click('createModel')
    fill('mm-width',80);fill('mm-depth',80)
    click('prepareTab');expand('printer');expand('advancedPrinter');select('pr-shape','circle')
    fill('pr-x',240);fill('pr-brim',2);fill('pr-support',1);fill('pr-raft',1)
    fill('exclude','0 0 42 42');click('publish');click('exportTab');click('pack')
    m=manifest();r=m['pieces'][0]
    assert r['reserved']==[86,86,13] and r['x']>=42 and r['y']>=42
    for x in (r['x'],r['x']+86):
        for y in (r['y'],r['y']+86):assert (x-120)**2+(y-120)**2<=115**2
    click('prepareTab');fill('pr-z',12);click('publish');click('exportTab');click('pack','cannot be placed')
    assert not loc('packed').is_visible()
    click('reviewCuts');expect(loc('splitLab')).to_have_attribute('open','')
    print('PASS circular bed, exclusions, reservations, raft failure and return to split planner',flush=True)
    click('files');click('newDesign');select('typePick','box');click('createModel')
    fill('mm-height',480);click('publish');click('prepareTab');click('suggest');click('publish')
    click('exportTab');click('pack')
    assert [r['reserved'][2] for r in manifest()['pieces']]==[240,240]
    print('PASS tall part, two vertical sections',flush=True)

    # This asymmetric closed profile leaves an empty corner at the origin.
    # An exclusion in the empty corner must not force another plate.
    irregular=cmd(server,'create',kind='profile',title='Corner',outline=[[0,0],[1,0],[1,.3],[.3,.3],[.3,1],[0,1]],
        dimensions={'width':100,'depth':100,'height':5},printer={'x':110,'y':110,'exclude':[[60,10,20,20]]})
    click('files');click('listModels');select('designList',irregular['project']);click('loadDesign')
    click('exportTab');click('pack');m=manifest()
    assert m['pieces'][0]['reserved']==[100,100,5]
    assert len(parse(grab('plateFile')))==1
    print('PASS irregular projected footprint around excluded corner',flush=True)
