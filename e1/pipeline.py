"""E1 end-to-end capacity brief using the frozen Xel functions and PrusaSlicer."""
import sys,zipfile,subprocess,tempfile,os,traceback,random,hashlib,shutil
from pathlib import Path
from build import download,WIN,LIB
from bench import OUT,Monitor,ns,save,engine,np,time
import invent

def slicer():
    root='https://github.com/prusa3d/PrusaSlicer/releases/download/version_2.8.1/PrusaSlicer-2.8.1%2B'
    if WIN:
        arc=LIB/'slicer.zip'
        download(root+'win64-202409181359.zip','c75b640aaf5e1fab0b2d06425b538ea6e9631a6e7c76dc8c481bf410f13d6983',arc)
        with zipfile.ZipFile(arc) as z: z.extractall(LIB/'prusa')
        return next((LIB/'prusa').rglob('prusa-slicer-console.exe'))
    arc=LIB/'slicer.AppImage'
    download(root+'linux-x64-newer-distros-GTK3-202409181416.AppImage','565f2f4bd4dbb05904a459d54db1916b6932124709c1d17b5aacfe9f5f2f1b03',arc)
    arc.chmod(0o700)
    subprocess.run([arc,'--appimage-extract'],cwd=LIB,stdout=subprocess.DEVNULL,check=True)
    return LIB/'squashfs-root'/'AppRun'

def adapter(lang):
    call=engine(lang)
    scratch=np.empty((1,34))
    dst=np.empty((1,1))
    def volume(r,z):
        scratch[0,::2]=r
        scratch[0,1::2]=z
        call('frustum',scratch,dst)
        return float(dst[0,0])
    # Analytic independent cylinder, cone, and irregular profile checks.
    rng=np.random.default_rng(42)
    for r in [np.full(17,21.),np.linspace(0,40,17),*rng.uniform(1,45,(20,17))]:
        z=np.linspace(3,74,17)
        exact=float(np.pi*np.sum(np.diff(z)*(r[:-1]**2+4*((r[:-1]+r[1:])/2)**2+r[1:]**2)/6))
        assert abs(volume(r,z)-exact)<1e-7
    return volume

def metric(result):
    return [[c['volume'],*c['dimensions'].values(),c['proof']['measuredML'],c['slicing']['filamentMM'],
             c['slicing']['supportMM3'],c['rankCost'],*np.ravel(c['proof']['profile']).tolist()]
            for c in result['candidates']]

def main():
    sys.argv=[sys.argv[0],'batch',str(slicer())]
    original=invent.frustum
    methods={'xel':original,**{lang:adapter(lang) for lang in ('python','rust','go','blood')}}
    brief={'brief':'Contain 85 mL with a 32 mm mouth under 95 mm','bed':[220,220,250]}
    records=[]
    base=None
    home=os.getcwd()
    # Discard one full warmup per language. Rotate order to spread cache effects.
    for turn in range(4):
        order=list(methods)
        for lang in order[turn:]+order[:turn]:
            print('Manufacture',lang,turn,flush=True)
            invent.frustum=methods[lang]
            with tempfile.TemporaryDirectory() as work:
                os.chdir(work)
                try:
                    with Monitor() as mon:
                        begin=ns()
                        product=invent.main(brief)
                        ms=(ns()-begin)/1e6
                    assert product['passed'] and len(product['candidates'])==3
                    assert product['search']['sampled']==460
                    now=metric(product)
                    if base is None: base=now,product['preferred']
                    delta=np.abs(np.array(now)-np.array(base[0]))
                    print('Max deltas for volume, bounds, fill, filament, support, rank, profile',
                          [*delta[:,:8].max(axis=0).tolist(),float(delta[:,8:].max())],flush=True)
                    save('latest-product',product)
                    np.testing.assert_allclose(now,base[0],rtol=1.e-7,atol=.00001)
                    assert np.array_equal(np.array(now)[:,8:],np.array(base[0])[:,8:])
                    assert product['preferred']==base[1]
                    files={}
                    for index in range(3):
                        with zipfile.ZipFile(f'{index}.zip') as z:
                            assert z.testzip() is None
                            for ext in ('.step','.stl','.3mf'):
                                assert any(f.endswith(ext) for f in z.namelist())
                            for name in z.namelist():
                                files[f'{index}/{name}']=hashlib.sha256(z.read(name)).hexdigest()
                    records.append(dict(engine=lang,warmup=turn==0,round=turn,wall_ms=ms,
                        product=product,resources=mon.summary,files=files))
                    save('pipeline',records)
                    if turn==1 and lang=='xel':
                        shutil.copy('Review.png',OUT/'capacity.png')
                        shutil.copy(f"{product['preferred']}.zip",OUT/'winning-product.zip')
                finally:
                    os.chdir(home)
    invent.frustum=original
if __name__=='__main__': main()
