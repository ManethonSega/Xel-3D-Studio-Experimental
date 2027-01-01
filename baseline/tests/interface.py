"""Reproduce the v0.6 interface review on a clean local project."""
from playwright.sync_api import expect
from design import cmd
from jobs import start

def exercise(page,ui,initial,server,saved):
    page.set_default_timeout(10000)
    def loc(k):return ui.locator('#'+k)
    def click(k,error=''):
        loc(k).click()
        expect(ui.locator('#designer[data-working]')).to_have_count(0,timeout=30000)
        note=loc('note').inner_text()
        if error:assert error in note,note
        else:assert not ui.locator('#note.error').count(),note
    def fill(k,n):loc(k).fill(str(n))
    def read():return cmd(server,'open',project=initial['structuredContent']['project'])
    def size(w):
        page.set_viewport_size(dict(width=w+16,height=940))
        page.wait_for_timeout(120)
        assert loc('root').evaluate("e=>e.scrollWidth<=e.clientWidth"),w
        assert loc('tools').evaluate("e=>[...e.children].every(c=>c.hidden||c.scrollWidth<=c.clientWidth+1)"),w
    def image(k='solidView'):
        page.wait_for_timeout(160)
        return loc(k).evaluate('c=>c.toDataURL()')
    expect(loc('rev')).to_have_text('R1')
    s=image();loc('solidView').press('ArrowUp');assert image()!=s
    s=image();loc('solidView').press('Shift+ArrowLeft');assert image()!=s
    click('fitView');assert image()==s
    click('pan');assert loc('pan').get_attribute('aria-pressed')=='true';click('pan')
    for k in ('zoomIn','zoomOut','front','right','upper','homeView'):
        s=image();click(k);assert image()!=s,k
    loc('faces').select_option(index=1);assert loc('guardFace').is_enabled()
    fill('mm-width',180);fill('mm-depth',180);click('publish')
    fill('mm-width',600);fill('mm-depth',400)
    expect(loc('fitTitle')).to_have_text('Fit needs recheck')
    click('previewModel')
    expect(loc('fitTitle')).to_contain_text('Draft · No envelope fit')
    expect(loc('fitReasons')).to_contain_text('600 × 400 × 8')
    click('resetDraft');click('prepareTab')
    loc('printer').locator('summary').first.click()
    fill('pr-x',160);click('checkFit');click('publish')
    assert read()['printer']['x']==160 and loc('pr-x').input_value()=='160'
    fill('pr-nozzle',0);click('publish','above 0')
    assert loc('pr-nozzle').evaluate("e=>e===document.activeElement && e.getAttribute('aria-invalid')==='true'")
    expect(ui.locator('.fieldError')).to_be_in_viewport()
    fill('pr-nozzle',.4);fill('pr-x',220);click('designTab')
    fill('mm-width',161);click('files');click('refreshModel','Draft kept')
    assert loc('mm-width').input_value()=='161'
    fill('mm-width',600);fill('mm-depth',400);click('publish')
    assert read()['printer']['x']==220 and read()['dimensions']['width']==600
    print('PASS keyboard, pan, view controls, preview, combined save, focus and refresh protection',flush=True)
    click('prepareTab');click('suggest')
    expect(loc('splitTitle')).to_contain_text('6 sections')
    for k in ['setupLabel','pr-grade','reserves','split-seam','commandTitle','caption']:
        assert loc(k).evaluate('e=>e.labels.length>0'),k
    # Pick a rendered non-selected piece at an actual opaque pixel.
    pt=loc('cutView').evaluate("""c=>{
      const w=c.width,h=c.height,d=c.getContext('2d').getImageData(0,0,w,h).data;
      for(let y=10;y<h;y+=2)for(let x=10;x<w;x+=2){
        const i=4*(y*w+x);if(d[i+3]&&d[i+1]>d[i]&&[-4,4,-4*w,4*w].every(o=>d[i+o*4+3]))
         return {x:x*c.clientWidth/w,y:y*c.clientHeight/h}
      }}""")
    loc('cutView').click(position=pt)
    assert loc('partPick').input_value()!='0'
    ui.locator('#pieceList button').nth(1).click()
    expect(loc('selectedSize')).to_contain_text('S2')
    click('singlePiece');expect(loc('singlePiece')).to_have_text('Show all');click('singlePiece')
    loc('stockPick').select_option('PETG');click('applyStock')
    assert read()['printer']['pieces']=={'S2':'PETG'}
    expect(loc('selectedSize')).to_contain_text('PETG')
    for w in [1100,740,480,375,320]:
        size(w)
        if w==375:loc('root').screenshot(path=str(saved.parent/'narrow.png'))
    click('exportTab');click('pack')
    for w in [320,375,480,740,1100]:size(w)
    click('backAssembly');expect(loc('cutView')).to_be_visible();click('showLayout')
    click('designTab')
    for w in [320,375,480,740,1100]:size(w)
    print('PASS six labels, direct pick, linked materials, isolation, plate switch and five widths',flush=True)
