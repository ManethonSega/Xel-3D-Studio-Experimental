"""Packaged tool guard tests. Use only a temporary Xel profile."""
import copy,json
from guard30 import profile,setup,invoke,Server

def test(s):
    setup(s)
    def run(p,ok):
        r=invoke(s,action="study",outside=json.dumps(p))['structuredContent']
        assert bool(r.get('passed'))==ok, str(r)[:500]
        if not ok:
            assert not r.get('envelope')
            print("REJECT",r.get('reason'),flush=True)
        return r
    p=profile('Contour')
    p['direction']['design']['brief']['reshape']=[]
    p['sculpt']=dict(effect='Open the centre',source='user',evidence='Plan and section',uncertainty='Unknown surface finish',section=15,
      edits=[dict(name='Contour',mode='cut',zone=[-7,-7,-2,7,7,52],tool=dict(type='profile31',origin=[0,0,-1],x=[1,0,0],normal=[0,0,1],height=52,start=[-4,-4],edges=[
        ['line',[4,-4]],['arc',[5,0],[4,4]],['bezier',[2,5],[-2,5],[-4,4]],['spline',[-5,0],[-4,-4]]]))])
    r=run(p,True)
    assert r['features'][0]['deltaMM3'] < -1000
    for patch in ('stale','cross','open','zone','lock','missing'):
        q=copy.deepcopy(p)
        e=q['sculpt']['edits'][0]
        if patch=='stale':e.update(id='unrelated')
        if patch=='cross':e['tool']['edges'][0][1]=[-6,4.2]
        if patch=='open':e['tool']['edges'].pop()
        if patch=='zone':e['zone'][3]=2
        if patch=='lock':q['sculpt']['locks']=[[-2,-2,1,2,2,8]]
        if patch=='missing':e['name']='Deleted'
        run(q,False)
    assert run(p,True)['concept']==r['concept']
    q=copy.deepcopy(p)
    q['parent']=r['envelope']
    d=q['sculpt']['dimensions']={
        'count':dict(value=4,unit='count',bounds=[2,10]),
        'width':dict(value=13,unit='mm',bounds=[1,15]),
        'span':dict(expr=['*','width','count'],unit='mm',bounds=[51,55])}
    q['sculpt']['edits'][0]['tool']['height']={'dim':'span'}
    q['sculpt']['critique']=dict(step="0"*64,image="1"*64,defect="Test receipt",prediction="Equivalent section")
    q['sculpt']['round']=1
    assert run(q,True)['concept']==r['concept']
    for k in ('units','bounds','cycle','pose','source','round'):
        t=copy.deepcopy(q)
        fields=t['sculpt']['dimensions']
        if k=='units':fields['width']['unit']='deg'
        if k=='bounds':fields['span']['bounds']=[40,50]
        if k=='cycle':fields['span']['expr'][1]='span'
        if k=='pose':t['eye']=[0,0,1]
        if k=='source':t['forms'][0]['shape']['sections'][1][3]+=1
        if k=='round':t['sculpt']['round']=4
        run(t,False)
    print('PASS replay and rejected edits')
if __name__=='__main__':
    s=Server()
    try:test(s)
    finally:s.close()
