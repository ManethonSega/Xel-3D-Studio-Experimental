"""Cross-language exploration, comparison with random sampling and negative controls."""
from search import *
import random, traceback

def independent_front(metrics):
    # Full all-pairs dominance. No sorting, running skyline or parent information.
    rows=metrics.round(6)
    ids=np.flatnonzero(np.min(rows[:,4:],axis=1)>=0)
    cost=rows[ids,:4]
    keep=[]
    for i in range(0,len(ids),160):
        block=cost[i:i+160]
        le=np.ones((len(block),len(ids)),bool)
        lt=np.zeros_like(le)
        for j in (3,1,0,2):
            le&=cost[:,j]<=block[:,j,None]
            lt|=cost[:,j]<block[:,j,None]
        keep.extend(ids[i:i+160][~(le & lt).any(1)])
    return np.array(keep,dtype=int)

def agree(test,gold):
    for i,reason in [(0,'genes'),(2,'feasible'),(3,'Pareto'),(4,'shortlist')]:
        check(np.array_equal(test[i],gold[i]),reason+' drift')
    error=np.max(np.abs(test[1]-gold[1]),axis=0)
    check(float(max(error))<1e-7,('objective or constraint drift',error))
    return error.tolist()

def guards():
    # Equal objectives must survive, dominated rows and infeasible winners must not.
    costs=np.array([[0,3,1,0],[1,1,1,1],[1,1,1,1],[1,1,2,1],[3,0,0,1],[0,0,0,0]])
    valid=np.array([1,1,1,1,1,0],bool)
    check(frontier(costs,valid).tolist()==[0,1,2,4],'dominance negative control')
    check(np.array_equal(independent_front(np.c_[costs,valid*2-1]),[0,1,2,4]),'reference control')
    for task in TASKS:
        ref=search(task,'ref',None,SEEDS[0])
        for pos in range(5):
            bad=list(ref);bad[pos]=np.array(ref[pos],copy=True)
            bad[pos].flat[0]+=1
            try: agree(bad,ref)
            except ValueError: continue
            raise AssertionError(('undetected change',task,pos))
    return 17

def quality(task,a,b):
    # The preference panel is held out from breeding and finalist selection.
    def scores(r):
        return np.round((PANEL@(r[1][r[3],:4]/SCALE[task]).T).min(axis=1),10)
    av,bv=scores(a),scores(b)
    return dict(wins=int((av<bv).sum()),ties=int((av==bv).sum()),losses=int((av>bv).sum()),
                mean_advantage=float(np.mean(bv-av)),panel_adaptive=av.tolist(),panel_random=bv.tolist())

def main():
    save('host',host())
    methods={k:method(k) for k in LANGS}
    summary=dict(controls=guards(),trials=[],quality=[],warmup=[])
    save('compare',summary)
    for task in TASKS:
        print(task,'warming all adapters',flush=True)
        for k in LANGS:
            res,t=timer(lambda:search(task,k,methods[k],3199))
            summary['warmup'].append(dict(task=task,lang=k,**t,**verified(task,res)))
        for i,seed in enumerate(SEEDS):
            golds={}
            for mode in ('random','adaptive'):
                gold=search(task,'ref',None,seed,mode)
                verified(task,gold)
                check(np.array_equal(gold[3],independent_front(gold[1])),'reference skyline')
                golds[mode]=gold
                data=dict(genes=gold[0],reference=gold[1],valid=gold[2],pareto=gold[3],picks=gold[4])
                order=list(LANGS)
                random.Random(seed+TASKS.index(task)*101+(mode=='adaptive')*11).shuffle(order)
                for k in order:
                    r,t=timer(lambda:search(task,k,methods[k],seed,mode))
                    err=agree(r,gold)
                    audit=verified(task,r)
                    summary['trials'].append(dict(lang=k,task=task,seed=seed,mode=mode,errors=err,**t,**audit))
                    data[k]=r[1]
                    print(task,seed,mode,k,round(t['ms'],3),'ms',r[4],flush=True)
                np.savez_compressed(OUT/f'{task}-{seed}-{mode}.npz',**data)
                save('compare',summary)
            a,b=golds['adaptive'],golds['random']
            check(np.array_equal(a[0][:BATCH],b[0][:BATCH]) and not np.array_equal(a[0],b[0]),'paired inputs')
            summary['quality'].append(dict(task=task,seed=seed,**quality(task,a,b)))
            save('compare',summary)
    check(len(summary['trials'])==108 and len(summary['quality'])==9,'coverage')
    print('All 108 trials and 17 controls passed')
if __name__=='__main__': main()
