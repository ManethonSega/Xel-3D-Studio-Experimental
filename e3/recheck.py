"""Cross-slice byte-identical archived vessel plates on each OS, twice per file."""
from slicing import *
from random import Random

def inputs():
    cases={}
    for lane,run in [('delivery',53214834626),('cover',53214834585)]:
        base=ROOT/'results'/'E3'/f'{run}-1'
        for o in ('windows-2025','ubuntu-24.04'):
            directory=base/f'{lane}-{o}'
            for row in json.loads((directory/'slices.json').read_bytes()):
                if row['task']!='vessel':continue
                with zipfile.ZipFile(directory/'vessel-models.zip') as z:
                    i=row['index']
                    data=z.read(f'{i}/vessel-{i}.3mf')
                cases.setdefault(row['id'],{}).setdefault(o,(row['seconds'],data))
    return [(ident,origin,value[0],value[1]) for ident,d in cases.items()
            if len({v[0] for v in d.values()})>1 for origin,value in d.items()]

def main():
    save('host',host())
    exe=slicer_executable()
    pairs=inputs()
    check(len(pairs)>0 and len(pairs)%2==0,'missing pairs')
    result=[]
    for repeat in range(2):
        Random(931+repeat).shuffle(pairs)
        for ident,o,prior,blob in pairs:
            with tempfile.TemporaryDirectory() as w:
                file=Path(w)/'vessel.3mf'
                file.write_bytes(blob)
                result.append(dict(id=ident,origin=o,repeat=repeat,original_s=prior,
                    plate_hash=hashlib.sha256(blob).hexdigest(),**estimate(exe,file)))
                print(ident,o,prior,result[-1]['seconds'],flush=True)
                save('recheck',result)
if __name__=='__main__':main()
