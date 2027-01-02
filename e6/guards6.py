"""Check CAD extremes and deliberately wrong geometry independently from the search."""
import cadquery as cq
from core6 import *
from designs import accepted
from models6 import model,inspect,build
def main():
    save('host',host())
    rejects=[]
    results=[]
    for fam,colour in [('Dial','#bc643f'),('Vent','#217876'),('Vessel','#4c6d9c')]:
        for suffix,q in [('low',(-10,-10,-10,-10)),('high',(10,10,10,9 if fam=='Vessel' else 10))]:
            dest=OUT/(fam+'-'+suffix)
            meta,views=model(fam,q,colour,dest)
            results.append(meta)
            print(fam,suffix,meta['triangles'],flush=True)
            obj=cq.importers.importStep(str(dest/'solid.step')).val()
            wrong=(0,0,0,0)
            try:
                # Supply the correct volume so only a dimension/feature check can catch this.
                inspect(obj,fam,wrong,meta['analytic_mm3'])
            except ValueError as err:rejects.append(dict(design=dest.name,reason=str(err)))
            else:raise ValueError('accepted stale model')
    check(not accepted('Vessel',(0,0,0,10)),'infeasible vessel neck')
    check(len(rejects)==6,'negative controls')
    save('guards',dict(models=results,rejected=rejects,invalid_neck_rejected=True))
if __name__=='__main__':main()
