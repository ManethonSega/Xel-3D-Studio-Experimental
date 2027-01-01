"""Commit raw results even when a benchmark lane has failed."""
import json,os,sys,hashlib
from pathlib import Path
p=Path(sys.argv[1])
p.mkdir(exist_ok=True,parents=True)
(p/'run.json').write_text(json.dumps({k:os.getenv(k) for k in ('GITHUB_RUN_ID','GITHUB_RUN_ATTEMPT','GITHUB_SHA','LANE','STATUS')},indent=2)+'\n')
files=sorted(f for f in p.rglob('*') if f.is_file() and f.name!='SHA256SUMS')
(p/'SHA256SUMS').write_text(''.join(f'{hashlib.sha256(f.read_bytes()).hexdigest()}  {f.relative_to(p)}\n' for f in files))
