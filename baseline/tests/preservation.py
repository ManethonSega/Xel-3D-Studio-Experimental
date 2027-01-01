"""Run 13. Exercise actual STEP bore checks and a default captive build via Xel."""
import os, tempfile, math
from assembly_check import Server, invoke, setup

def verify(s):
    setup(s)
    for profile in ("round","teardrop","diamond"):
        recipe=f'''body=cq.Workplane("XY").box(38,10,20)
cut=printHole("{profile}",4,14).translate((0,-7,0))
part=body.cut(cut)'''
        r=s.call("cad_part",action="build",engine="cadquery",title="Axle guide",program=recipe,
                 checks=[dict(metric="bore",axis="y",center=[0,0],target=8,wall=1)])["structuredContent"]
        assert r["saved"]==r["passed"]==(profile=="round"),str(r)[:300]
        if profile=="round":
            prior=r["project"]
        else:
            changed=s.call("cad_part",action="build",project=prior,base=1,program=recipe,
                           checks=[dict(metric="width",target=38)])["structuredContent"]
            assert not changed["saved"] and len(changed["history"][0]["results"])==2
        print("PASS horizontal Ø8 bore check",profile,r["passed"])
    for kind in ("car","vise"):
        a=invoke(s,action="correct",kind=kind)["structuredContent"]
        assert a.get("saved"),str(a)[:300]
        if kind=="car":
            rejected=invoke(s,action="prepare",project=a["project"],base=1,bridgeLimit=22)["structuredContent"]
            assert not rejected.get("saved") and "exceeds" in rejected["reason"],str(rejected)[:200]
        b=invoke(s,action="prepare",project=a["project"],base=1)["structuredContent"]
        assert b.get("saved") and b["revision"]==2,str(b)[:350]
        m=b["mechanism"]
        d=m["dfam"]
        assert d["profile"]["adapt"] is False and d["profile"]["bridgeLimit"]==30
        def volumes(x):return {c["name"]:c["volume"] for c in x["mechanism"]["components"]}
        old,new=volumes(a),volumes(b)
        assert old.keys()==new.keys() and all(math.isclose(old[n],new[n],rel_tol=1e-7) for n in old)
        if kind=="car":
            assert m["axleBores"]["count"]==2 and m["axleBores"]["profile"]=="round"
            assert m["rotation"]==360 and d["after"]["bearingHits"]==0 and d["bridgeSpan"]==25.6
        else:
            assert d["thread"]["depth"]==1.8 and m["poses"]==113
        assert d["after"]["supportMM3"]>0 and d["warnings"]
        print("PASS preserved",kind,len(old),"components, support mm3",d["after"]["supportMM3"],d["warnings"])

if __name__=="__main__":
    with tempfile.TemporaryDirectory() as td:
        os.environ["LOCALAPPDATA"]=td
        s=Server()
        try:verify(s)
        finally:s.close()
