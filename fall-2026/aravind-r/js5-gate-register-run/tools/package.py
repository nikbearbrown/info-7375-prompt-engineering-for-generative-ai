#!/usr/bin/env python3
"""Package clean committed source; no state, Git database or private input files."""
import hashlib,json,subprocess,zipfile
from pathlib import Path
root=Path(__file__).resolve().parent.parent
run=lambda *args:subprocess.check_output(['git','-C',str(root),*args],text=True).strip()
if run('status','--porcelain'):
 raise SystemExit('Commit reviewed changes first; package requires a clean local tree.')
files=run('ls-files').splitlines()
for f in files:
 parts=Path(f).parts
 if any(p in {'.git','state','node_modules','__pycache__','.DS_Store'} for p in parts) or Path(f).name.startswith('.env') or (root/f).is_symlink():
  raise SystemExit(f'Forbidden file: {f}')
archive=root.parent/'Ravi_Aravind_INFO7375_JS5.zip'
manifest=[]
with zipfile.ZipFile(archive,'w',zipfile.ZIP_DEFLATED) as z:
 for f in files:
  data=(root/f).read_bytes();z.writestr(root.name+'/'+f,data)
  manifest.append({'path':f,'sha256':hashlib.sha256(data).hexdigest(),'bytes':len(data)})
with zipfile.ZipFile(archive) as z:
 assert z.testzip() is None
 for row in manifest:assert hashlib.sha256(z.read(root.name+'/'+row['path'])).hexdigest()==row['sha256']
info={'archive':archive.name,'archive_sha256':hashlib.sha256(archive.read_bytes()).hexdigest(),'local_commit':run('rev-parse','HEAD'),'remote_submission_commit':None,'remote_status':'verify remote commit separately','file_count':len(files),'files':manifest,'checked':'every ZIP entry matches clean tracked source bytes; no runtime state/Git database/caches'}
(root.parent/'JS5-package-manifest.json').write_text(json.dumps(info,indent=2)+'\n')
(root.parent/'JS5-DELIVERY.txt').write_text(f"Archive: {archive.name}\nSHA-256: {info['archive_sha256']}\nLocal source commit: {info['local_commit']}\nFiles: {len(files)}\nFor the remote revision, use the separately verified Canvas delivery note.\nSee SIGNOFF.md for approval scope.\n")
print(json.dumps({k:v for k,v in info.items() if k!='files'},indent=2))
