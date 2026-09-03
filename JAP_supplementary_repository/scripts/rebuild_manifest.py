"""Rebuild the SHA-256 inventory after an authorized release edit."""
from hashlib import sha256
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
EXCLUDE={'.git','__pycache__','node_modules','.ipynb_checkpoints'}
files=[]
for path in ROOT.rglob('*'):
    rel=path.relative_to(ROOT)
    if not path.is_file() or path.name=='MANIFEST.sha256' or any(part in EXCLUDE for part in path.parts):
        continue
    # Experimental figure assets are release-controlled separately from code.
    # The public code release excludes the complete figures/ tree.
    if rel.parts and rel.parts[0]=='figures':
        continue
    files.append(path)
lines=[f"{sha256(p.read_bytes()).hexdigest()}  {p.relative_to(ROOT).as_posix()}" for p in sorted(files)]
(ROOT/'MANIFEST.sha256').write_text('\n'.join(lines)+'\n',encoding='utf-8')
print(f'manifest files={len(lines)}')
