"""Run 2 integration checks. The model-side client and the panel use separate processes."""
import base64
import io
import math
import struct
import zipfile
from playwright.sync_api import expect
from collections import Counter
from workflow import OUT,Server

def cmd(client,action,**kw):
    return client.call("design_model",action=action,**kw)["structuredContent"]

def start(server):
    return server.call("design_model",action="create",kind="camera",title="Measured camera",
                       dimensions=dict(width=64,depth=38,height=48,clearance=0.5,wall=4,pivot=25,hole=6))

def fixtures(stl):
    mesh=b"""v 0 0 0
v 10 0 0
v 0 15 0
v 0 0 20
f 1 3 2
f 1 2 4
f 1 4 3
f 2 3 4
"""
    data=io.BytesIO()
    with zipfile.ZipFile(data,'w',zipfile.ZIP_DEFLATED) as z:
        z.writestr("3D/3dmodel.model",'''<model xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02" unit="centimeter">
<resources><object id="1" type="model"><mesh><vertices>
<vertex x="0" y="0" z="0"/><vertex x="1" y="0" z="0"/><vertex x="0" y="2" z="0"/><vertex x="0" y="0" z="3"/>
</vertices><triangles><triangle v1="0" v2="2" v3="1"/><triangle v1="0" v2="1" v3="3"/>
<triangle v1="0" v2="3" v3="2"/><triangle v1="1" v2="2" v3="3"/></triangles></mesh></object>
<object id="2" type="model"><components><component objectid="1"/></components></object></resources>
<build><item objectid="2"/><item objectid="1" transform="1 0 0 0 1 0 0 0 1 3 0 0"/></build></model>''')
    svg=b'<svg xmlns="http://www.w3.org/2000/svg"><rect x="0" y="0" width="70mm" height="35mm"/></svg>'
    dxf=b'0\nSECTION\n2\nENTITIES\n0\nLWPOLYLINE\n90\n4\n70\n1\n10\n0\n20\n0\n10\n55\n20\n0\n10\n55\n20\n21\n10\n0\n20\n21\n0\nENDSEC\n0\nEOF\n'
    return [('obj',mesh,'Mesh',(10,15,20)),('3mf',data.getvalue(),'Mesh',(40,20,30)),('svg',svg,'Extruded drawing',(70,35,4)),('dxf',dxf,'Extruded drawing',(55,21,4)),('stl',stl,'Mesh',(73,38,52)),('step',(OUT/'plate-8.step').read_bytes(),'STEP solid source',(80,50,6))]

def measure(data,expected):
    n=struct.unpack_from('<I',data,80)[0]
    assert len(data)==84+50*n and n>=4
    pts=[p for record in struct.iter_unpack('<3f3f3f3fH',data[84:]) for p in (record[3:6],record[6:9],record[9:12])]
    spans=tuple(max(a)-min(a) for a in zip(*pts))
    assert all(math.isclose(x,y,abs_tol=1e-4) for x,y in zip(spans,expected)),(spans,expected)
    return pts

def exercise(page,ui,initial,server,saved):
    chat=Server()
    try:
        verify(page,ui,initial,server,saved,chat)
    finally:
        chat.close()

def verify(page,ui,initial,server,saved,chat):
    page.set_default_timeout(7000)
    def loc(key):return ui.locator('#'+key)
    def press(key):
        loc(key).click()
        expect(ui.locator('#designer[data-working]')).to_have_count(0,timeout=30000)
        assert not ui.locator('#note.error').count(),loc('note').inner_text()
    def rev(n):expect(loc('rev')).to_have_text('R'+str(n))
    def export():
        saved.unlink(missing_ok=True)
        press('exportTab');press('exportMesh');press('designTab')
        return saved.read_bytes()
    def span():return tuple(float(loc('mm-'+k).input_value()) for k in ('width','depth','height'))
    project=initial['structuredContent']['project']
    def fetch():return cmd(chat,'open',project=project)
    rev(1)
    assert span()==(64,38,48)
    cmd(chat,'edit',project=project,base=1,dimensions={'width':68})
    press('files');press('refreshModel')
    rev(2)
    assert span()==(68,38,48)
    loc('mm-depth').fill('42')
    press('previewModel')
    assert fetch()['revision']==2
    press('publish')
    rev(3)
    assert fetch()['dimensions']==dict(width=68,depth=42,height=48,hole=6,wall=4,clearance=.5,pivot=25)
    for args in [dict(base=2,dimensions={'width':52}),dict(base=3,dimensions={'pivot':49}),dict(base=3,dimensions={'wall':0}),dict(base=3,protected=['hole-2'])]:
        chat.call('design_model',bad=True,action='edit',project=project,**args)
    assert fetch()['revision']==3
    loc('past').select_option('1');press('compare')
    assert '64 → 68' in loc('changes').inner_text() and '38 → 42' in loc('changes').inner_text()
    press('restore')
    rev(4)
    assert fetch()['dimensions']==initial['structuredContent']['dimensions'] and fetch()['source']==1
    assert cmd(chat,'open',project=project,revision=3)['dimensions']['depth']==42
    print('PASS same project across model tool and hand edits, preview, comparison, stale edits, restoration',flush=True)
    loc('actions').locator('summary').click()
    loc('commandTitle').fill('Measured fit');press('remember')
    loc('mm-height').fill('51');press('publish')
    press('applyPreset');rev(7)
    assert span()==(64,38,48)
    cam=export()
    pts=measure(cam,(73,38,52))
    edges=Counter()
    volume=0
    for i in range(0,len(pts),3):
        a,b,c=pts[i:i+3]
        edges.update([(a,b),(b,c),(c,a)])
        volume+=sum(a[j]*(b[(j+1)%3]*c[(j+2)%3]-b[(j+2)%3]*c[(j+1)%3]) for j in range(3))/6
    wrong=[(a,b) for (a,b),n in edges.items() if n!=1 or edges[b,a]!=1 or a==b]
    assert not wrong,(len(wrong),wrong[:3])
    expected=73*38*4+2*48*38*4-3*math.pi*3**2*4
    assert math.isclose(volume,expected,rel_tol=.0001),(volume,expected)
    print("PASS single holder STL, directed edges and volume",volume,flush=True)
    assert min(math.hypot(x,y) for x,y,z in pts if z==-26)>2.99
    loc('designer').screenshot(path=str(OUT/'camera.png'))
    def snap():return loc('solidView').evaluate('c=>c.toDataURL()')
    def slider(name,value):
        loc(name).evaluate('(el,v)=>{el.value=v;el.dispatchEvent(new Event("input"))}',value)
        page.wait_for_timeout(160)
    home=snap()
    slider('spread',80)
    assert snap()!=home
    exploded=snap()
    loc('sectionAxis').select_option('0');slider('sectionAt',55)
    assert snap()!=exploded
    assert export()==cam
    loc('sectionAxis').select_option('-1');slider('spread',0)
    press('planView');page.wait_for_timeout(180)
    loc('solidView').scroll_into_view_if_needed()
    r=loc('solidView').bounding_box()
    page.mouse.click(r['x']+r['width']*.60,r['y']+r['height']*.5)
    press('faceEdit')
    assert loc('mm-height').evaluate('e=>document.activeElement===e')
    press('guardFace');press('publish');assert fetch()['protected'][0].startswith('face-')
    print('PASS reusable command, 3 bodies, inspected STL spans, section, explode, selected face',flush=True)
    loc('refs').locator('summary').click()
    press('capture')
    loc('photoFile').set_input_files(str(OUT/'plate-8.png'))
    expect(ui.locator('#designer[data-working]')).to_have_count(0)
    def sketch(tool,points):
        loc('pen').select_option(tool)
        loc('paper').scroll_into_view_if_needed()
        box=loc('paper').bounding_box()
        for i,(x,y) in enumerate(points):
            page.mouse.move(box['x']+box['width']*x,box['y']+box['height']*y,steps=1 if not i else 5)
            if not i:page.mouse.down()
        page.mouse.up()
    sketch('circle',[(.2,.25),(.7,.75)]);sketch('pin',[(.49,.5)])
    loc('missing').select_option('hole')
    loc('caption').fill('1. Confirm pivot diameter');press('attach')
    assert len(fetch()['views'])==1
    press('blank');loc('gallery').locator('button').click()
    expect(ui.locator('#designer[data-working]')).to_have_count(0)
    assert loc('caption').input_value().startswith('1.')
    loc('measurement').fill('7.5');press('answerView')
    assert fetch()['dimensions']['hole']==7.5 and fetch()['views'][0]['value']==7.5
    press('blank');sketch('ink',[(.2,.2),(.7,.2),(.7,.7),(.2,.7),(.2,.2)]);press('trace')
    expect(loc('modelTag')).to_contain_text('Sketch profile')
    measure(export(),span())
    print('PASS photo, circled note, numbered pin, reopening the view, freehand profile extrusion',flush=True)
    press('files');press('newDesign');loc('typePick').select_option('panel');press('createModel');rev(1)
    assert span()==(600,400,8)
    for name in ['hole-1','hole-4','edge-left','edge-back']:loc(name).check()
    press('publish');rev(2)
    panel=next(d for d in cmd(chat,'list')['designs'] if d['kind']=='panel')
    m=cmd(chat,'open',project=panel['project'])
    assert m['protected']==['hole-1','hole-4','edge-left','edge-back']
    measure(export(),(600,400,8))
    print('PASS full-size 600 x 400 x 8 panel, persistent hole and edge protection',flush=True)
    def bring(name,data):
        loc('modelFile').set_input_files({'name':name,'mimeType':'application/octet-stream','buffer':data})
        expect(ui.locator('#designer[data-working]')).to_have_count(0,timeout=30000)
    for fmt,data,label,expected in fixtures(cam):
        bring('example.'+fmt,data)
        assert label in loc('modelTag').inner_text() and loc('designName').input_value()=='example.'+fmt,loc('note').inner_text()
        assert span()==expected,(fmt,span())
        measure(export(),expected)
        loc('mm-width').fill('97');press('publish');rev(2)
        press('files');press('refreshModel')
        measure(export(),(97,*expected[1:]))
        print('PASS import, classification, dimensions, resize, reload and STL',fmt,flush=True)
    for name,data in [('bad.svg',b'<svg><script>alert(1)</script></svg>'),('bad.stl',b'bad'),('bad.obj',b'# no mesh'),('bad.step',b'not step')]:
        bring(name,data);assert ui.locator('#note.error').count(),name
        assert loc('designName').input_value()=='example.step'
    loc('files').click();press('listModels');loc('designList').select_option(panel['project']);press('loadDesign')
    assert span()==(600,400,8) and loc('hole-4').is_checked()
    press('plateMode');press('designMode')
    page.set_viewport_size({'width':375,'height':750})
    assert loc('root').evaluate("e=>e.scrollWidth<=e.clientWidth")
    print('PASS invalid input isolation, project switch and narrow panel')
