"""Preserve original bytes for Windows text normalized by Git before results/** was marked binary."""
import hashlib,sys,zipfile
from pathlib import Path
root,stage=map(Path,sys.argv[1:])
changed={}
for line in (root/'SHA256SUMS').read_text().splitlines():
    digest,name=line.split('  ',1)
    raw=(root/name).read_bytes()
    if hashlib.sha256(raw).hexdigest()==digest: continue
    assert name.startswith('E1-windows-2025/') and b'\0' not in raw,name
    blob=(stage/name.split('/',1)[1]).read_bytes()
    assert hashlib.sha256(blob).hexdigest()==digest,name
    assert blob.replace(b'\r\n',b'\n')==raw,name
    changed[name]=blob
if changed:
    with zipfile.ZipFile(root.with_name(root.name+'-original-text.zip'),'w',zipfile.ZIP_DEFLATED) as z:
        for name,blob in sorted(changed.items()):
            z.writestr(name,blob)
print(root,'originals verified, differing line endings in',len(changed),'files')
