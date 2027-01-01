"""Generate and validate the adapters on the host. No writes in baseline/."""
from pathlib import Path
import sys, shutil, zipfile, tarfile, hashlib, subprocess, traceback
from kernels import LIB,SUFFIX,source,engine,OPS,np,os,ROOT

WIN=os.name=='nt'
def run(*cmd,cwd=LIB):
    print('>',*map(str,cmd),flush=True)
    subprocess.run(list(map(str,cmd)),cwd=cwd,check=True)
def download(url,digest,path):
    run('curl','-fLsS','--retry','4',url,'-o',path)
    assert hashlib.sha256(path.read_bytes()).hexdigest()==digest

def blood():
    archive='blood-0.0.30-'+('windows-x86_64.zip' if WIN else 'linux-x86_64.tar.gz')
    dest=LIB/archive
    download('https://github.com/anomalyco/blood/releases/download/v0.0.30/'+archive,
        'cd2afe5aeeb4a63d72cf7800b27bb349a99b069ddbae7592852778dbf9fddbec' if WIN else
        '634709a5df3dcea0b6922ad6d48c426cfe92987f1457c4a13e678ab4915cf1ab',dest)
    tool=LIB/'toolchain'
    if WIN:
        with zipfile.ZipFile(dest) as z: z.extractall(tool)
    else:
        with tarfile.open(dest) as z: z.extractall(tool,filter='data')
    exe=next(p for p in tool.rglob('blood.exe' if WIN else 'blood') if p.is_file())
    run(exe,'--version')
    work=LIB/'eone'
    work.mkdir(exist_ok=True)
    (work/'package.blood').write_text('Package {\n    name: "eone"\n    ffi: Ffi { symbols: ["e1_*"] }\n}\n')
    (work/'eone.blood').write_text(source('blood'))
    run(exe,'build','eone','--release','--emit','cdylib','--emit-header',LIB/'e1.h','-o',LIB/('blood'+SUFFIX),cwd=work)
    print((LIB/'e1.h').read_text()[-1500:])

def build():
    LIB.mkdir(exist_ok=True)
    (LIB/'engine.go').write_text(source('go'))
    (LIB/'engine.rs').write_text(source('rust'))
    (LIB/'scalar.py').write_text(source('python'))
    (LIB/'cuda.cu').write_text(source('cuda'))
    failed=[]
    for lang in ['rust','go','blood','python']:
        try:
            if lang=='go':
                run('go','version')
                os.environ['CGO_ENABLED']='1'
                run('go','build','-buildmode=c-shared','-o','go'+SUFFIX,'engine.go')
            if lang=='rust':
                run('rustc','--version')
                run('rustc','--edition=2021','-O','--crate-type=cdylib','engine.rs','-o','rust'+SUFFIX)
            if lang=='blood': blood()
            run(sys.executable,Path(__file__).resolve(),lang)
        except Exception:
            failed.append(lang)
            traceback.print_exc()
    if failed: raise RuntimeError(f'Failed adapters: {failed}')

def smoke(lang):
    call=engine(lang)
    for name,(ins,_,outs) in OPS.items():
        s=np.arange(1.,1+5*len(ins)).reshape(5,-1)
        if name=='motion': s[:]=[65,20,60,55,0.8,0.6]
        d=np.full((5,len(outs)),np.nan)
        ref=d.copy()
        engine('python')(name,s,ref)
        call(name,s,d)
        assert np.isfinite(d).all()
        np.testing.assert_allclose(d,ref,rtol=1.e-12,atol=1.e-12)
    print(lang,'passed',list(OPS),flush=True)

if __name__=='__main__':
    if len(sys.argv)==1: build()
    else: smoke(sys.argv[1])
