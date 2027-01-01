"""Independent CAD verification. CadQuery is a development-only test dependency."""
import math
from pathlib import Path
import cadquery as cq

for diameter in (8,12,2,40,9.375):
    file = Path(__file__).resolve().parents[1] / "build" / f"plate-{diameter}.step"
    part = cq.importers.importStep(str(file)).val()
    assert part.isValid() and len(part.Solids()) == 1
    solid = part.Solids()[0]
    box = solid.BoundingBox()
    assert all(abs(a-b)<1e-5 for a,b in zip([box.xlen,box.ylen,box.zlen],[80,50,6]))
    assert abs(solid.Volume() - (4000-math.pi*(diameter/2)**2)*6)<1e-4
    circular = [e for e in solid.Edges() if e.geomType()=="CIRCLE"]
    assert len(circular)==2 and all(abs(2*e.radius()-diameter)<1e-6 for e in circular)
    for z in (-2.99,0,2.99):
        assert not solid.isInside((0,0,z)) and solid.isInside((diameter/2+.1,0,z))
    print("OCCT PASS", file.name, round(solid.Volume(),5))

for d in (2,32,9.375,8):
    total=0
    for piece in ("left","right","part"):
        step=Path(__file__).resolve().parents[1]/"build"/f"pair-{d}-{piece}.step"
        obj=cq.importers.importStep(str(step)).val()
        assert obj.isValid() and len(obj.Solids())==1
        shape=obj.Solids()[0]
        bounds=shape.BoundingBox()
        xs=[-20,20] if piece=="part" else [0]
        assert all(abs(a-b)<1e-5 for a,b in zip((bounds.xlen,bounds.ylen,bounds.zlen),(40*len(xs),50,6)))
        for x in xs:
            edges=[e for e in shape.Edges() if e.geomType()=="CIRCLE" and abs(e.arcCenter().x-x)<1e-6]
            assert len(edges)==2 and all(abs(e.radius()*2-d)<1e-6 for e in edges)
            assert all(not shape.isInside((x,0,z)) for z in (-2.99,0,2.99))
            assert shape.isInside((x+d/2+.1,0,0))
        assert abs(shape.Volume()-(2000-math.pi*(d/2)**2)*6*len(xs))<1e-4
        if piece!="part":
            total+=shape.Volume()
        else:
            assert abs(total-shape.Volume())<1e-4
    print("OCCT PASS paired bores, two sections, full volume",d)
