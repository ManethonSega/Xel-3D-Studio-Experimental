"""Archive evidence on Windows with platform-independent manifest paths."""
import hashlib,sys,json,os
from pathlib import Path
assert sys.platform=='win32'
p=Path(sys.argv[1])
p.mkdir(parents=True,exist_ok=True)
(p/'run.json').write_text(json.dumps({k:os.getenv(k) for k in ('GITHUB_RUN_ID','GITHUB_RUN_ATTEMPT','GITHUB_SHA','LANE','STATUS')},indent=2)+'\n')
files=sorted((f for f in p.rglob('*') if f.is_file() and f.name!='SHA256SUMS'),key=lambda f:f.as_posix())
(p/'SHA256SUMS').write_text(''.join(f'{hashlib.sha256(f.read_bytes()).hexdigest()}  {f.relative_to(p).as_posix()}\n' for f in files),encoding='utf8')
