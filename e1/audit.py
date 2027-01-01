"""Regression controls for original pairwise summation and rejection of incorrect geometry."""
import sys,math,ast
import numpy as np
from bench import save
from cases import NATIVE,engine,fixtures,reference,verify,Batch,ranking,features
from selection import numpy_engine

def capacity():
    mods=ast.parse((NATIVE/'invent.py').read_text(encoding='utf8'))
    mods.body=[node for node in mods.body if isinstance(node,ast.FunctionDef) and node.name in ('shells','frustum','choose')]
    ns={'math':math,'np':np}
    exec(compile(mods,'invent.py','exec'),ns)
    original=ns['frustum']
    captured=[]
    def record(r,z):
        captured.append(np.column_stack([r,z]).reshape(-1))
        return original(r,z)
    def selected(method):
        ns['frustum']=method
        pools=ns['shells'](dict(volumeML=85.,opening=32.,maxHeight=95.),[220,220,250],dict(sampled=0,feasible=0))
        return np.array([s[2]['profile'] for s in ns['choose'](pools)][:3])
    profiles=selected(record)
    sample=np.array(captured)
    def sequential(r,z):
        return sum(float(v) for v in np.diff(z)*(r[:-1]**2+r[:-1]*r[1:]+r[1:]**2))*math.pi/3
    expected=np.array([original(row[::2],row[1::2]) for row in sample])
    seq=np.array([sequential(row[::2],row[1::2]) for row in sample])
    measures={'profiles':len(sample),'sequential_disagreements':int(np.count_nonzero(seq!=expected)),
        'max_sequential_volume_delta_mm3':float(abs(seq-expected).max()),
        'max_sequential_profile_delta_mm':float(abs(profiles-selected(sequential)).max())}
    for lang in ['rust','go','blood','python','numpy']:
        call=numpy_engine() if lang=='numpy' else engine(lang)
        out=np.empty((len(sample),1))
        call('frustum',sample,out)
        measures[lang]=float(np.max(abs(expected-out[:,0])))
        assert measures[lang]==0.,(lang,measures[lang])
    return measures

def controls():
    spec=fixtures()
    ref=reference(spec)
    result=Batch(numpy_engine(),spec).run()
    verify(result,ref)
    tests=[]
    for op,change in [('beam',1e-8),('motion',.002),('clearance',.01),('geometry',.001),('motion',np.nan)]:
        old=result[op][1,0]
        result[op][1,0]+=change
        try: verify(result,ref)
        except (ValueError,AssertionError): tests.append([op,str(change),'rejected'])
        else: raise AssertionError('bad result accepted')
        result[op][1,0]=old
    return tests
if __name__=='__main__':
    data=dict(negative_controls=controls(),volume=capacity())
    print(data)
    save('audit',data)
