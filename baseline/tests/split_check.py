"""Run four through the packaged plugin. Independently inspect assembled STL coordinates."""
from collections import Counter
import math
from playwright.sync_api import expect
from design import cmd,measure

def start(server):
    return server.call('design_model',action='create',kind='panel',title='Assembly test',
                       protected=['hole-1','hole-4'],printer={'material':'PLA','pieces':{'S2':'PETG'}})

def exercise(page,ui,initial,server,saved):
    page.set_default_timeout(12000)
    def loc(key):return ui.locator('#'+key)
    def click(key,error=''):
        loc(key).click()
        expect(ui.locator('#designer[data-working]')).to_have_count(0,timeout=40000)
        note=loc('note').inner_text()
        if error:assert error in note,note
        else:assert not ui.locator('#note.error').count(),note
    def select(k,val):loc(k).select_option(str(val))
    def fill(k,v):loc(k).fill(str(v))
    def has(k,text):expect(loc(k)).to_contain_text(text)
    def piece(i,expected):
        select('partPick',i)
        saved.unlink(missing_ok=True)
        click('downloadPiece')
        pts=measure(saved.read_bytes(),expected)
        edges=Counter()
        for j in range(0,len(pts),3):
            a,b,c=pts[j:j+3]
            edges.update([(a,b),(b,c),(c,a)])
        assert all(n==1 and edges[b,a]==1 and a!=b for (a,b),n in edges.items())
        return pts
    def grid(x,y,z):
        select('split-mode','grid')
        for k,n in zip('XYZ',(x,y,z)):fill('count'+k,n)
        click('buildSplit')
    loc("printObservations").locator('summary').click()
    fill("feedbackNote","J1 socket too tight")
    fill("feedbackDelta",-.3)
    loc('feedbackPhoto').set_input_files(str(saved.parent/'plate-8.png'))
    click('recordFeedback')
    has('observations','R1 · J1 socket too tight')
    expect(loc('observations').locator('img')).to_have_count(1)
    loc("printObservations").locator('summary').click()
    click('prepareTab')
    loc('splitLab').locator('summary').first.click()
    loc('junctions').locator('summary').first.click()
    click('buildSplit')
    has('splitTitle','6 sections · 7 seams')
    has('fitLedger','S2 · PETG')
    has('audit','Assembled 600 × 400 × 8')
    has('audit','Unplanned void 0 mm³ · Interference 0')
    page.set_viewport_size({'width':990,'height':1000})
    page.wait_for_timeout(200)
    loc('cutView').screenshot(path=str(saved.parent/'seams.png'))
    # Six separate islands must be visible. Coplanar overlap used to hide two.
    count=loc('cutView').evaluate('''c=>{
      const w=c.width,h=c.height,d=c.getContext('2d').getImageData(0,0,w,h).data;
      const seen=new Uint8Array(w*h);let n=0;
      for(let i=0;i<seen.length;i++){
        if(seen[i]||!d[4*i+3])continue;
        const todo=[i];let area=0;
        while(todo.length){const j=todo.pop();if(seen[j]||!d[4*j+3])continue;seen[j]=1;area++;
          todo.push(j+1,j-1,j+w,j-w)}
        if(area>500)n++
      }
      return n
    }''')
    assert count==6,count
    # Recover all four original bores from six actual section exports.
    pts=[]
    for i in range(6):pts+=piece(i,(200,200,8))
    for cx in (-280,280):
        for cy in (-180,180):
            ring={(x,y) for x,y,z in pts if math.isclose(math.hypot(x-cx,y-cy),4,abs_tol=.0001)}
            assert len(ring)>=60
    assert [max(a)-min(a) for a in zip(*pts)]==[600,400,8]
    print('PASS 6 real STLs, 7 seams, directed edges, reassembled size and 4 bore centers',flush=True)
    click('resetCuts');grid(6,2,1);has('splitTitle','12 sections · 16 seams')
    assert loc('fitLedger').inner_text().count('100 × 200 × 8')==12
    assert ui.locator('#planes .cutAt').first.is_disabled()
    print('PASS locked 6 x 2 grid, 12 sections, 16 interfaces',flush=True)
    click('resetCuts');grid(3,2,1)
    select('split-style','keyed');fill('split-seam','J1');fill('split-length',12)
    click('buildSplit');has('fitLedger','212 × 200 × 8');has('splitState','X exceeds by 2 mm')
    assert loc('commitSplit').is_disabled() and loc('downloadPiece').is_disabled()
    loc('repairJoint').locator('summary').first.click()
    fill('minimumReach',11);click('repairSeam','No feasible joint')
    assert loc('split-length').input_value()=='12'
    fill('minimumReach',6);fill('measuredGap',-.1);fill('desiredGap',.2)
    click('repairSeam')
    has('repairResult','feasible');has('repairResult','Reprint S1, S2')
    assert float(loc('split-gap').input_value())==.5
    assert float(loc('split-length').input_value())==9 and loc('commitSplit').is_enabled()
    assert ui.locator('#planes .cutAt').first.is_disabled()
    print('PASS automatic fit repair, packing, original locked cuts and neighbor list',flush=True)
    fill('split-gap',.2);fill('split-length',6);click('buildSplit')
    has('audit','Joint material 108 mm³');has('audit','Unplanned void 0 mm³')
    has('splitState','All final envelopes fit')
    piece(0,(206,200,8))
    click('commitSplit')
    project=initial['structuredContent']['project']
    m=cmd(server,'open',project=project)
    obs=server.call('improve',action='history',project=project,base=1)['structuredContent']['records']
    assert len(obs)==1 and obs[0]['image'] and obs[0]['deviation']==-.3
    assert not server.call('improve',action='history',project=project,base=2)['structuredContent']['records']
    print('PASS failure image and measured deviation stay with printed revision',flush=True)
    assert m['split']['style']=='keyed' and m['split']['mode']=='manual' and m['revision']==2
    click('files');click('refreshModel');has('fitLedger','206 × 200 × 8')
    print('PASS 212 mm rejection, 206 mm key, matching socket, gap bookkeeping and saved regeneration',flush=True)
    select('split-style','pin');loc('split-reverse').check();click('buildSplit')
    has('mates','S2 / S1 · pin');piece(1,(206,200,8))
    select('split-style','loose');loc('split-late').check();click('buildSplit')
    has('splitState','trapped');assert loc('commitSplit').is_disabled()
    loc('split-late').uncheck();click('buildSplit')
    has('splitTitle','1 separate key');has('sequence','Seat K1')
    piece(6,(12,6,3))
    select('split-style','bolt');click('buildSplit');has('splitState','access is obstructed')
    print('PASS reverse insertion, loose connector export, trapped key and obstructed fastener',flush=True)
    click('resetCuts');click('plusCut')
    at=ui.locator('#planes .cutAt').first
    at.fill('20');click('buildSplit','crosses protected hole-1')
    ui.locator('#planes .dragCut').first.evaluate('(e)=>{e.value=60;e.dispatchEvent(new Event("input",{bubbles:true}))}')
    assert at.input_value()=='60'
    click('buildSplit');has('splitTitle','2 sections')
    loc('protectedRegions').locator('summary').click()
    fill('reserves','Thread=50 10 0 70 40 8');click('buildSplit','crosses protected Thread')
    click('resetCuts');click('generateCuts')
    assert ui.locator('#planes .cutAt').count()==3
    click('resetCuts');fill('reserves','Load path=197 100 0 203 150 8')
    click('buildSplit');has('splitState','All final envelopes fit')
    for row in ui.locator('#planes .cutRow').all():
        if row.locator('.cutAxis').input_value()=='X':
            assert not 197<=float(row.locator('.cutAt').input_value())<=203
    fill('reserves','Thread=185 100 0 215 150 8')
    click('buildSplit');has('splitState','All final envelopes fit')
    assert float(ui.locator('#planes .cutAt').first.input_value())<185
    click('resetCuts');select('split-mode','target');fill('split-target',6);click('buildSplit')
    has('splitTitle','6 sections')
    print('PASS manual shift, protected hole, named region, automatic avoidance and target count',flush=True)
    click('forgetSplit')
    assert 'split' not in cmd(server,'open',project=project)
    click('files');click('newDesign');select('typePick','box');click('createModel')
    fill('mm-height',480);click('publish');click('prepareTab');click('buildSplit')
    has('splitTitle','2 sections · 1 seam');has('fitLedger','80 × 40 × 240')
    assert ui.locator('#planes .cutAxis').first.input_value()=='Z'
    piece(0,(80,40,240));piece(1,(80,40,240))
    click('designTab');fill('mm-height',40);click('publish');click('prepareTab')
    grid(2,1,1);select('split-style','bolt');click('buildSplit')
    has('mates','Through bolt');has('splitState','All final envelopes fit')
    select('split-style','keyed');fill('split-width',60);click('buildSplit','insufficient wall')
    print('PASS tall Z split, accessible bolt, insufficient joint wall rejection',flush=True)
