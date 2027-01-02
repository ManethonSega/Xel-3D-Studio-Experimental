"""Optional measurements of actual printed Xel parts. No imputed measurements."""
import hashlib, csv, io, math
from protocol import ROOT, e
HEADER='specimen,task,design_id,metric,unit,value,uncertainty,source,source_sha256'.split(',')
SLOTS={'motion':{'gap':2,'travel':3},'arm':{'vertical_12N':0,'lateral_6N':1},'vessel':{'capacity':0}}

def load_data(text,base,nominal):
    rows=csv.DictReader(io.StringIO(text))
    e.check(rows.fieldnames==HEADER,'measurement headings')
    seen=set()
    out=[]
    for row in rows:
        e.check(set(row)==set(HEADER) and all(value and value.strip() for value in row.values()),'required field')
        task,metric=row['task'],row['metric']
        key=(task,int(row['design_id']))
        e.check(key in nominal and metric in SLOTS[task],'unknown part or metric')
        expected='mL' if task=='vessel' else 'mm'
        e.check(row['unit']==expected,'units')
        ident=(key,metric,row['specimen'])
        e.check(ident not in seen,'duplicate observation')
        seen.add(ident)
        value,uncertainty=map(float,[row['value'],row['uncertainty']])
        e.check(math.isfinite(value) and math.isfinite(uncertainty) and value>0 and uncertainty>0,'range')
        source=(base/row['source']).resolve()
        e.check(source.is_relative_to(base.resolve()) and source.is_file(),'missing observation source')
        raw=source.read_bytes()
        e.check(len(raw)>0 and hashlib.sha256(raw).hexdigest()==row['source_sha256'],'source mismatch')
        estimate=float(nominal[key][SLOTS[task][metric]])
        out.append(dict(**row,predicted=estimate,error=estimate-value,absolute_pct=abs(estimate/value-1)*100))
    return out

def measurements(nominal):
    return load_data((ROOT/'e4/measurements.csv').read_text(),ROOT/'e4/observations',nominal)

def controls():
    # The control case is confined to a temporary directory and never added to observations.
    import tempfile
    from pathlib import Path
    with tempfile.TemporaryDirectory() as work:
        base=Path(work)
        path=base/'dummy'
        path.write_bytes(b'unit test only')
        sha=hashlib.sha256(path.read_bytes()).hexdigest()
        header=','.join(HEADER)+'\n'
        row='unit-test,vessel,0,capacity,mL,85.1,0.2,dummy,'+sha+'\n'
        read=lambda body:load_data(header+body,base,{('vessel',0):[85.2]})
        e.check(abs(read(row)[0]['error']-.1)<1e-10,'error sign')
        for bad in [row*2,row.replace('mL','L'),row.replace('85.1','nan'),row.replace('0.2','-1'),
                    row.replace('dummy','../dummy'),row.replace(sha,'0'*64),row.replace('vessel','arm')]:
            try:read(bad)
            except ValueError:continue
            raise AssertionError('bad measurement accepted')
    return 7
