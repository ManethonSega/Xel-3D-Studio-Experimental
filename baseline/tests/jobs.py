"""Run 5, through the actual packaged UI. Read outgoing meshes independently."""
import io
import lib3mf
import json
import zipfile
import xml.etree.ElementTree as ET
from collections import Counter
from playwright.sync_api import expect
from design import cmd,measure

filename=''

def start(server):
    return server.call('design_model',action='create',kind='panel',title='Build test',printer={'material':'PLA'})

def parse(data):
    model3mf=lib3mf.get_wrapper().CreateModel()
    reader=model3mf.QueryReader("3mf")
    reader.SetStrictModeActive(True)
    reader.ReadFromBuffer(data)
    assert reader.GetWarningCount()==0
    iterator=model3mf.GetMeshObjects()
    assert iterator.Count()>0
    while iterator.MoveNext():
        assert iterator.GetCurrentMeshObject().IsManifoldAndOriented()
    with zipfile.ZipFile(io.BytesIO(data)) as archive:
        assert archive.testzip() is None
        for path in ('_rels/.rels','[Content_Types].xml'):
            ET.fromstring(archive.read(path))
        model=ET.fromstring(archive.read('3D/3dmodel.model'))
    assert model.attrib['unit']=='millimeter'
    meshes={}
    for obj in model.findall('.//{*}object'):
        pts=[tuple(float(v.attrib[k]) for k in 'xyz') for v in obj.findall('.//{*}vertex')]
        edges=Counter()
        for t in obj.findall('.//{*}triangle'):
            a,b,c=[int(t.attrib[k]) for k in ('v1','v2','v3')]
            assert max(a,b,c)<len(pts)
            edges.update([(a,b),(b,c),(c,a)])
        assert edges and all(n==1 and a!=b and edges[b,a]==1 for (a,b),n in edges.items())
        meshes[obj.attrib['id']]=(obj.attrib['name'].split()[1],[(min(v),max(v)) for v in zip(*pts)])
    return dict(meshes[i.attrib['objectid']] for i in model.findall('.//{*}item'))

def exercise(page,ui,initial,server,saved):
    page.set_default_timeout(10000)
    project=initial['structuredContent']['project']
    def loc(k):return ui.locator('#'+k)
    def wait():expect(ui.locator('#designer[data-working]')).to_have_count(0,timeout=50000)
    def click(k,error=''):
        loc(k).click();wait()
        note=loc('note').inner_text()
        if error:assert error in note,note
        else:assert not ui.locator('#note.error').count(),note
    def fill(k,n):loc(k).fill(str(n))
    def select(k,v):loc(k).select_option(str(v))
    def expand(k):
        if not loc(k).evaluate('e=>e.open'):loc(k).locator('summary').first.click()
    def grab(k):
        saved.unlink(missing_ok=True)
        click(k)
        return saved.read_bytes()
    def manifest():return json.loads(grab('manifestFile'))
    def check(count,total):
        m=manifest()
        assert len(m['pieces'])==total and len(m['plates'])==count,m
        assert len({r['id'] for r in m['pieces']})==total
        return m
    def grid(n):
        click('resetCuts');select('split-mode','grid');fill('countX',n);click('buildSplit')
    def snap(name):
        page.wait_for_timeout(160)
        loc('root').screenshot(path=str(saved.parent/(name+'.png')))
    expect(loc('rev')).to_have_text('R1')
    snap('design5')
    click('prepareTab');expand('splitLab')
    grid(3);snap('prepare5')
    a=grab('downloadPiece');name=filename;measure(a,(200,200,8))
    grid(6);b=grab('downloadPiece');measure(b,(100,200,8))
    assert name!=filename and '3x2x1' in name and '6x2x1' in filename
    grid(3);click('commitSplit');click('exportTab');click('pack')
    m=check(6,6)
    snap('export5')
    print('PASS 3 x 2, unique filenames',flush=True)
    with zipfile.ZipFile(io.BytesIO(grab('jobZip'))) as z:
        assert json.loads(z.read('manifest.json'))==m
        assert z.namelist().count("Xel.3mf")==1 and len(z.namelist())==2
        data=z.read("Xel.3mf")
        f=parse(data)
        assert set(f)=={r["id"] for r in m["pieces"]}
        assert all(box==[(5,205),(15,215),(0,8)] for box in f.values())
        with zipfile.ZipFile(io.BytesIO(data)) as archive:
            groups=ET.fromstring(archive.read("Metadata/model_settings.config")).findall("plate")
            assert [len(g.findall("model_instance")) for g in groups]==[1]*6
            items=ET.fromstring(archive.read("3D/3dmodel.model")).findall(".//{*}item")
            assert {tuple(map(float,it.get("transform").split()[9:])) for it in items}=={(264*x,-264*y,0) for x in range(3) for y in range(2)}
        (saved.parent/"Xel-six.3mf").write_bytes(data)
    click('prepareTab');grid(6);click('publish');click('exportTab');click('pack')
    check(6,12)
    full=parse(grab('plateFile'))
    assert sorted(s[0] for s in full.values())==[(5,105)]*6+[(110,210)]*6
    replacement=parse(grab('reprint'))
    assert len(replacement)==1 and replacement.items()<=full.items()
    check(6,12)
    print('PASS 6 x 2, independent 3MF and reprint',flush=True)
    fill('copies',2);loc('solo').check()
    loc('pack').click()
    expect(loc('pausePack')).to_be_visible()
    loc('pausePack').click();wait()
    expect(loc('jobStatus')).to_contain_text('Paused')
    click('files');click('refreshModel')
    expect(loc('jobStatus')).to_contain_text('Paused');click('resumePack')
    check(24,24)
    click('files');click('refreshModel');check(24,24)
    server.call('design_asset',bad=True,plan=project,revision=3,generation=0,checkpoint='{}')
    server.call('design_asset',bad=True,plan='../invalid',revision=3)
    print('PASS interrupt, reopen and resume 24 plates',flush=True)
    click('prepareTab');grid(3);click('commitSplit')
    expand('printer');fill('pr-x',420);fill('pr-y',420);click('publish')
    click('exportTab');click('pack')
    m=check(2,6)
    assert Counter(r['plate'] for r in m['pieces'])=={1:4,2:2}
    assert [r['name'] for r in m['pieces']]==['S'+str(i) for i in range(1,7)]
    expand('placement');fill('sheetNumber',9);loc('locked').check();click('move')
    check(3,6)
    click('pack');m=check(2,6)
    assert any(r['plate']==9 and r['locked'] and r['x']==r['y']==5 and r['name']=='S1' for r in m['pieces'])
    print('PASS two plates, move and lock',flush=True)
