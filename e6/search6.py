"""Reproducible, image-only scoring and autonomous geometric revisions."""
from core6 import *
from designs import briefs,picture,accepted,NAMES
from dataclasses import asdict
from collections import Counter
import random,zipfile,io

STEPS=(7,5,3,2,1)
def location(a,b,errors):
    i=int(np.argmax(errors))
    y,x=divmod(i,4)
    s=np.s_[45*y:45*y+45,45*x:45*x+45]
    extra=int((b[s]&~a[s]).sum())
    absent=int((a[s]&~b[s]).sum())
    reason='misplaced material' if min(extra,absent)>.4*max(extra,absent) else (
        'excess material' if extra>absent else 'missing material')
    return dict(row=y+1,column=x+1,extra=extra,absent=absent,
                issue=reason if max(extra,absent)>0 else 'no discrepancy')

def trial(family,initial,target,scorer,method,seed,images=None):
    rng=random.Random(seed)
    # Neck +10 would give a 11.9 / 14 slope above the declared 0.82 limit.
    upper=(10,10,10,9 if family=='Vessel' else 10)
    rows=[]
    cache={}
    start=now()
    score_ns=0
    def observe(q):
        nonlocal score_ns
        if q not in cache:
            b=picture(family,q)
            a=target if target is not None else np.fliplr(b)
            t=now()
            iou,tiles,value=scorer(a,b)
            score_ns+=now()-t
            cache[q]=dict(q=list(q),overlap=iou,errors=tiles,score=value,mask=key(b),**location(a,b,tiles))
            if images is not None:images[key(b)]=np.packbits(b).tobytes()
        return cache[q]
    best=observe(initial)
    for step in STEPS:
        current=tuple(best['q'])
        options=[]
        def add(q):
            q=tuple(map(int,q))
            check(accepted(family,q),'invalid candidate')
            candidate=observe(q)
            options.append(candidate)
            return candidate
        if method=='critic':
            move=list(current)
            for i in range(4):
                candidates=[best]
                for sign in (-1,1):
                    q=list(current)
                    q[i]=max(-10,min(upper[i],q[i]+step*sign))
                    candidates.append(add(q))
                move[i]=max(candidates,key=lambda u:u['score'])['q'][i]
            add(move)
        else:
            for _ in range(9):add([rng.randint(-10,limit) for limit in upper])
        chosen=max([best]+options,key=lambda u:u['score'])
        edits=[dict(feature=label,old=x,new=y) for label,x,y in zip(NAMES[family],current,chosen['q']) if x!=y]
        rows.append(dict(step=step,before=best['mask'],attempts=[v['q'] for v in options],
                         after=chosen['mask'],winner=chosen['q'],actions=edits))
        best=chosen
    result=dict(initial=cache[initial],final=best,rounds=rows,all=list(cache.values()))
    ms=elapsed(start)
    return result,dict(ms=ms,score_ms=score_ns/1e6,unique=len(cache))

def checks(methods):
    rng=np.random.default_rng(6004)
    a=rng.random((180,180))>.6
    probes=[(a,a),(a,~a),(a,np.zeros_like(a)),(a,np.flipud(a))]
    for j in range(16):
        b=a.copy()
        y,x=divmod(j,4)
        b[y*45:y*45+45,x*45:x*45+45]^=True
        probes.append((a,b))
    checks=[]
    for i,(a,b) in enumerate(probes):
        ref=original(a,b)
        if i>=4:check(int(np.argmax(ref[1]))==i-4 and ref[1][i-4]==1.,'region probe')
        for k,fn in methods.items():
            value=fn(a,b)
            check(value==ref,('probe',k,i))
            checks.append(dict(probe=i,kernel=k,value=value))
    return checks

def main():
    save('host',host())
    register()
    methods=adapters()
    save('probes',checks(methods))
    cases=list(briefs())
    targets={c.code:picture(c.family,c.art) if c.art else None for c in cases}
    save('briefs',[asdict(c) for c in cases])
    images={key(v):np.packbits(v).tobytes() for v in targets.values() if v is not None}
    for c in cases:
        check(accepted(c.family,c.initial) and (not c.art or accepted(c.family,c.art)),c.code)
    # Capture traces and all exact previews outside the measured repetitions.
    paths={}
    manifest={}
    with zipfile.ZipFile(OUT/'traces.zip','w',zipfile.ZIP_DEFLATED) as z:
        for i,c in enumerate(cases):
            for mode in ('critic','random'):
                for k,fn in methods.items():
                    result,clk=trial(c.family,c.initial,targets[c.code],fn,mode,61000+i,images)
                    blob=json.dumps(result,sort_keys=True,separators=(',',':'),allow_nan=False).encode()
                    h=sha(blob)
                    if h not in paths:
                        paths[h]=True
                        z.writestr(h+'.json',blob)
                    manifest[c.code,mode,k]=h
                    if k!='xel':check(manifest[c.code,mode,'xel']==h,('trace drift',c.code,k))
                    if c.control:check(tuple(result['final']['q'])==c.initial,'control changed')
            print(c.code,'traces matched',flush=True)
    save('map',[dict(case=c,mode=m,kernel=k,sha=h) for (c,m,k),h in manifest.items()])
    with zipfile.ZipFile(OUT/'masks.zip','w',zipfile.ZIP_DEFLATED) as z:
        for h,blob in images.items():z.writestr(h+'.bin',blob)
    # Each timed run gets its own fresh search. Capture above warms every adapter.
    timings=[]
    for turn in range(4):
        order=list(LANGS)
        random.Random(6031+turn).shuffle(order)
        for k in order:
            batch=[]
            for i,c in enumerate(cases):
                result,clk=trial(c.family,c.initial,targets[c.code],methods[k],'critic',61000+i)
                blob=json.dumps(result,sort_keys=True,separators=(',',':'),allow_nan=False).encode()
                h=sha(blob)
                check(h==manifest[c.code,'critic',k],'timed trace')
                batch.append(dict(case=c.code,sha=h,**clk))
            row=dict(turn=turn,kernel=k,ms=sum(r['ms'] for r in batch),
                     score_ms=sum(r['score_ms'] for r in batch),cases=batch)
            timings.append(row)
            save('timings',timings)
            print(turn,k,round(row['ms'],3),round(row['score_ms'],3),flush=True)
    save('summary',dict(traces=len(manifest),masks=len(images),unique_traces=len(paths),timings=len(timings)))

if __name__=='__main__':main()
