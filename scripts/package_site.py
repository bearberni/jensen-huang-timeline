#!/usr/bin/env python3
"""Package exactly the tested files; exclude inbox, raw collection and tooling."""
import hashlib, json, shutil
from pathlib import Path
from quality import ROOT, Page
out=ROOT/'site-dist'
if out.exists(): shutil.rmtree(out)
out.mkdir()
paths={'index.html','tldr.html','.nojekyll'}
for name in ('index.html','tldr.html'):
    from urllib.parse import urlsplit
    p=Page((ROOT/name).read_text())
    for link in p.links+p.assets:
        u=urlsplit(link)
        if not u.scheme and u.path and (ROOT/u.path).is_file(): paths.add(u.path)
for path in (ROOT/'assets').iterdir():
    if path.is_file() and path.suffix.lower() in ('.png','.jpg','.jpeg','.svg','.css','.js','.webp'): paths.add(path.relative_to(ROOT).as_posix())
for record in json.loads((ROOT/'data/social-engagement.json').read_text())['primary_records']:
    if record['source'].get('raw_file'): paths.add(record['source']['raw_file'])
for rel in sorted(paths):
    dest=out/rel; dest.parent.mkdir(parents=True,exist_ok=True); shutil.copyfile(ROOT/rel,dest)
manifest={p.relative_to(out).as_posix():hashlib.sha256(p.read_bytes()).hexdigest() for p in out.rglob('*') if p.is_file()}
(out/'release-manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
print(f'Packaged {len(manifest)} tested files')
