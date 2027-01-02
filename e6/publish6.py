"""Publish measured E6 outcomes, galleries and complete per-design records."""
from core6 import *
from designs import picture
from PIL import ImageDraw,ImageFont
from statistics import median,mean
import csv,secrets

LABELS=dict(zip(LANGS,['Original Xel','Scalar Python','NumPy','Go','Rust','Blood']))
INK='#142d39'
TEAL='#137169'
PAPER='#f3f6f5'
def label(d,xy,s,size=18,ink=INK):
    d.text(xy,s,fill=ink,font=ImageFont.load_default(size=size))

def art(links,code,role,view=0):
    with Image.open(OUT/'models'/links[code][role]/f'view{view}.png') as im:return im.copy()

def blind(cases,links):
    # Store only the anonymous labels on the sheet. Reveal roles separately after review.
    rng=secrets.SystemRandom()
    items=[c.code for c in cases if not c.control]
    rng.shuffle(items)
    reveal=[]
    for page in range(2):
        im=Image.new('RGB',(1080,1100),'white')
        d=ImageDraw.Draw(im)
        label(d,(24,16),'XEL    /    E6      Visual comparison     '+str(page+1)+' of 2',25)
        for col in (0,1):
            for col2,name in enumerate(('A','B')):
                label(d,(168+col*536+col2*218,60),name,19,TEAL)
        for j in range(8):
            x,y=16+536*(j%2),92+248*(j//2)
            num=page*8+j+1
            code=items[num-1]
            roles=['before','after']
            rng.shuffle(roles)
            label(d,(x,y+90),str(num).zfill(2),22)
            for i,role in enumerate(roles):im.paste(art(links,code,role),(x+50+218*i,y))
            reveal.append(dict(pair=num,case=code,A=roles[0],B=roles[1]))
        im.save(OUT/f'blind-{page+1}.png')
    save('key',reveal)

def gallery(cases,links,traces):
    for family in ['Dial','Vent','Vessel']:
        subset=[c for c in cases if c.family==family]
        im=Image.new('RGB',(1184,165+236*len(subset)),'white')
        d=ImageDraw.Draw(im)
        label(d,(26,18),f'XEL   /   E6      {family} studies',30)
        label(d,(27,61),'New camera angle on reopened CAD. Orange marks extra material. Blue marks missing material in the search view.',18)
        for x,s in [(26,'Case'),(206,'Initial'),(448,'Revised'),(690,'Brief or mirror'),(930,'Residual mismatch')]:
            label(d,(x,106),s,19,TEAL)
        for i,c in enumerate(subset):
            y=144+236*i
            r=traces[c.code,'critic']
            label(d,(26,y+20),c.code,25)
            label(d,(26,y+61),'Control' if c.control else ('Image brief' if c.art else 'Balance'),17)
            label(d,(26,y+107),'Search score',15,TEAL)
            label(d,(26,y+132),f"{r['initial']['score']:.3f} to {r['final']['score']:.3f}",16)
            for x,role in [(206,'before'),(448,'after')]:im.paste(art(links,c.code,role),(x,y))
            comp=art(links,c.code,'target') if c.art else ImageOps.mirror(art(links,c.code,'after'))
            im.paste(comp,(690,y))
            b=picture(family,r['final']['q'])
            a=picture(family,c.art) if c.art else np.fliplr(b)
            diff=np.full((180,180,3),[243,246,245],dtype=np.uint8)
            diff[a&b]=[96,122,127]
            diff[b&~a]=[233,108,32]
            diff[a&~b]=[37,92,198]
            im.paste(Image.fromarray(diff).resize((210,210),Image.Resampling.NEAREST),(932,y))
        im.save(OUT/(family+'.png'))

def table(header,records):
    return ['','| '+' | '.join(header)+' |','|'+'---|'*len(header)]+[
            '| '+' | '.join(map(str,row))+' |' for row in records]+['']

def writecsv(file,fields,rows):
    with (OUT/file).open('w',encoding='utf8',newline='') as f:
        writer=csv.writer(f)
        writer.writerow(fields)
        writer.writerows(rows)

def reason(trace):
    init=trace['initial']
    if init['q']==trace['final']['q']:return 'No edit selected'
    changes=[f"{t['feature']} {t['old']} to {t['new']}" for r in trace['rounds'] for t in r['actions']]
    return (f"{init['issue'].capitalize()} at row {init['row']}, column {init['column']}. "
            +', '.join(changes))

def publish(cases,traces,times,metadata,links,rows,n_masks,solids,run):
    blind(cases,links)
    gallery(cases,links,traces)
    counts=[]
    result=[]
    total={}
    lines=['# Experimental Run E6','',
       'Windows Server 2025 only. All six adapters were checked against an independent pixel counter. The test compares directed revisions with random proposals on the same initial geometry. The camera angles used for the final measurement were unavailable during search.','',
       '[Unlabelled pairs 1 to 8](blind-1.png) · [Pairs 9 to 16](blind-2.png) · [Reveal](key.json) · [Design table](designs.csv) · [Critiques](critiques.md) · [STEP and STL](models/) · [Raw search](../'+run+'/)',
       '','## Held-out CAD views','',
       'Lower contour distance is better. The value is the average nearest-boundary distance in pixels in both directions, averaged over two new 420 by 420 masks. For mirror cases the comparison uses the reflection of the current view. Here a win requires more than 0.000001 pixel difference.']
    for group in ('brief','mirror','combined'):
        subset=[r for r in rows if not r['control'] and (group=='combined' or r['mode']==group)]
        a,b,c=[np.array([r['error'][role] for r in subset]) for role in ['before','after','random']]
        win=int((a-b>1.e-6).sum())
        loss=int((b-a>1.e-6).sum())
        random_win=int((c-b>1.e-6).sum())
        total[group]=dict(cases=len(subset),before=float(a.mean()),after=float(b.mean()),random=float(c.mean()),
                          improved=win,worse=loss,tie=len(a)-win-loss,beat_random=random_win,
                          lost_to_random=int((b-c>1.e-6).sum()),reduction_pct=float(100*(1-b.mean()/a.mean())))
        counts.append([group,len(a),f'{a.mean():.3f}',f'{b.mean():.3f}',f'{c.mean():.3f}',win,loss,random_win])
    lines+=table(['Task','Cases','Initial px','Revised px','Random px','Improved','Worse','Beat random'],counts)
    total['controls']=sum(c.control for c in cases)
    lines+=['All five clean controls retained their original parameters, including intentionally asymmetric image briefs. Controls are excluded from the improvement counts. All six implementations agreed on the complete candidate traces. The same 16 revision tasks are counted once.','',
            '**Scope.** These metrics measure adherence to a silhouette brief or a requested symmetry. They do not measure human preference, style originality, appearance in a real room or print quality.','',
            '## Windows timing','',
            'Median milliseconds over four measured passes after warm-up. Each pass covers all 21 cases, each with 45 proposals plus the start. Identical settings within a case reuse the first score. The full search includes preview drawing, scoring, localisation and revision decisions. Model export, high-resolution views, independent replay and compilation are separate.']
    speed=[]
    timing_rows=[]
    totals={}
    for k,name in LABELS.items():
        visit=[r for r in times if r['kernel']==k]
        ms=[r['ms'] for r in visit]
        score=[r['score_ms'] for r in visit]
        counts=[sum(r['unique'] for r in v['cases']) for v in visit]
        totals[k]=dict(median_ms=median(ms),score_ms=median(score),min_ms=min(ms),max_ms=max(ms),unique=counts[0])
        speed.append([name,f'{median(ms):,.2f}',f'{median(score):,.2f}',f'{min(ms):,.2f} to {max(ms):,.2f}',counts[0]])
        for r in visit:
            for c in r['cases']:
                timing_rows.append([name,r['turn'],c['case'],c['ms'],c['score_ms'],c['unique'],c['sha']])
    lines+=table(['Implementation','Search ms','Scoring ms','Search range ms','Unique scores'],speed)
    lines+=['[Timings by brief](timings.csv). These are six back ends for one search. The original Xel path uses its existing mask operations and ranking. Scalar Python, NumPy, Go, Rust and Blood evaluate the three pixel operations through their respective adapters. The rendering and search logic are shared. Input conversion and regional reduction count in scoring time.','',
            '## Models and critique','',
            '[Clock faces](Dial.png) · [Vent covers](Vent.png) · [Vessels](Vessel.png) · [All view scores](assessment.json) · [Geometry checks](solids.json)']
    details=['# Local criticism and revision trail','',
             'The first discrepant tile is the worst of 16 equal regions, counted from the upper left. Actions show the accepted edits in order, in integer design ticks. A control or a stalled case can have no accepted edit. The score is a search signal. The separate view errors are measured from reopened solids.']
    for case,r in zip(cases,rows,strict=True):
        name=case.code
        trace=traces[name,'critic']
        before,after=trace['initial'],trace['final']
        rand=traces[name,'random']['final']
        result.append([name,case.family,case.mode,int(case.control),*before['q'],*after['q'],
                       before['score'],after['score'],rand['score'],r['error']['before'],r['error']['after'],
                       r['error']['random'],links[name]['before'],links[name]['after'],links[name]['random'],links[name].get('target','')])
        details+=['','## '+name+' · '+case.family,'',reason(trace)+'.','',
                  f"Initial score {before['score']:.5f}. Final score {after['score']:.5f}. Held-out distance {r['error']['before']:.4f} to {r['error']['after']:.4f} px.",'',
                  ' · '.join(f'[{role.capitalize()} STEP](models/{value}/solid.step)' for role,value in links[name].items())]
    lines+=table(['Case','Mode','Initial px','Revised px','Random px','Revised STL'],
        [[r['case'],'control' if r['control'] else r['mode']]+[f"{r['error'][key]:.4f}" for key in ('before','after','random')]+
         [f"[Model](models/{links[r['case']]['after']}/solid.stl)"] for r in rows])
    lines+=['## Reproducibility','',
            f'Independent replay checked {len(cases)*2*len(LANGS)} traces, {n_masks} distinct masks and {len(solids)} distinct models. Every stored parameter set maps to a reopened solid with checked dimensions and volume. See [the method](../../../e6/README.md) and [input attempts](inputs.json).']
    writecsv('designs.csv',['case','family','mode','control','a','b','c','d','final_a','final_b','final_c','final_d',
             'initial_score','final_score','random_score','initial_px','final_px','random_px','initial_model','final_model','random_model','brief_model'],result)
    writecsv('timings.csv',['implementation','round','case','search_ms','score_ms','unique','trace'],timing_rows)
    save('inputs',metadata)
    save('metrics',dict(search_run=run,groups=total,times=totals,models=len(solids),masks=n_masks))
    (OUT/'summary.md').write_text('\n'.join(lines)+'\n',encoding='utf8')
    (OUT/'critiques.md').write_text('\n'.join(details)+'\n',encoding='utf8')
    print(total,totals,flush=True)
