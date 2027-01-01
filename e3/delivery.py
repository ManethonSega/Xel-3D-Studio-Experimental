"""One fixed seed. Full search to five STEP files, then reissue and one geometry edit."""
import tempfile, zipfile, random, multiprocessing as mp, concurrent.futures as cf
from models import *
from compare import agree

def ready(pause):
    time.sleep(pause)
    return os.getpid()

def sample(folder,task,phase):
    with zipfile.ZipFile(OUT/(task+'-'+phase+'.zip'),'w',zipfile.ZIP_DEFLATED) as z:
        for i in range(5):
            name=f'{task}-{i}.step'
            z.write(folder/name,name)

def main():
    save('host',host())
    methods={k:method(k) for k in LANGS}
    refs={task:search(task,'ref',None,SEEDS[0]) for task in TASKS}
    choices={k:verified(k,r)['params'] for k,r in refs.items()}
    for k in range(5):
        q=[k,80,90,9]
        inspect_part('arm',q,False,build('arm',q,False))
    rows=[]
    with tempfile.TemporaryDirectory() as work:
        folder=Path(work)
        rejected=negative_controls(folder,choices)
        check(len(rejected)==6,'stale geometry')
        save('rejected',rejected)
        start=now()
        with cf.ProcessPoolExecutor(2,mp_context=mp.get_context('spawn')) as pool:
            # One-time warm-up reported separately and excluded from every adapter time.
            pids=set(pool.map(ready,[.1]*6))
            for task in TASKS:
                render(pool,folder,task,choices[task],'new',{})
            save('startup',dict(workers=len(pids),elapsed_ms=elapsed(start),includes='process spawn, probes, 15 reference builds'))
            for turn in range(4):
                order=[(k,t) for k in LANGS for t in TASKS]
                random.Random(614+turn).shuffle(order)
                for k,task in order:
                    cache={}
                    start=now()
                    r=search(task,k,methods[k],SEEDS[0])
                    search_ms=elapsed(start)
                    audit=verified(task,r)
                    ref_ms=elapsed(start)-search_ms
                    # Audit equivalence against the entire independent catalogue off the clock.
                    agree(r,refs[task])
                    base=None
                    for phase in ('new','repeat','edit'):
                        records,clock=timer(lambda:render(pool,folder,task,audit['params'],phase,cache))
                        vols=[s['volume'] for s in records]
                        if phase=='new':
                            base=vols
                            np.testing.assert_allclose(vols,np.array(audit['costs'])[:,0],rtol=0,atol=.0001)
                        if phase=='repeat':np.testing.assert_allclose(vols,base,rtol=0,atol=.0001)
                        if phase=='edit':
                            check(abs(vols[0]-base[0])>1,'stale geometry')
                            np.testing.assert_allclose(vols[1:],base[1:],rtol=0,atol=.0001)
                        if k=='numpy' and phase!='repeat' and turn==1:sample(folder,task,phase)
                        rows.append(dict(lang=k,task=task,round=turn,phase=phase,layouts=records,
                            candidate_hash=audit['candidates'],picks=r[4],cad_ms=clock['ms'],
                            search_ms=search_ms if phase=='new' else 0,
                            finalist_check_ms=ref_ms if phase=='new' else 0,
                            ms=clock['ms']+(search_ms+ref_ms if phase=='new' else 0)))
                    print(turn,k,task,*[round(d['ms'],2) for d in rows[-3:]],flush=True)
                save('delivery',rows)
    check(len(rows)==216,'delivery trial coverage')

if __name__=='__main__':main()
