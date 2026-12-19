#!/usr/bin/env python3
"""Open all current packet Markdown targets; historical partial archives excluded."""
import json,re,sys
from pathlib import Path
from urllib.parse import unquote
root=Path(__file__).resolve().parent.parent
files=sorted(root.glob('*.md'))+sorted((root/'packet').glob('*.md'))+[root/'prior/LINEAGE.md']
opened=[];failures=[];external=[]
for doc in files:
 for label,target in re.findall(r'\[([^\]]*)\]\(([^)]+)\)',doc.read_text()):
  if target.startswith(('https://','http://')):
   external.append({'document':str(doc.relative_to(root)),'label':label,'url':target,'checked':'source consultation only; no generic external crawl'});continue
  if target.startswith('#'):continue
  target=unquote(target.split('#')[0].strip('<>'))
  p=(doc.parent/target).resolve()
  try:
   p.relative_to(root)
   if p.is_symlink():raise ValueError('symlink forbidden')
   content=p.read_text()
   if not content.strip():raise ValueError('empty target')
   opened.append({'document':str(doc.relative_to(root)),'label':label,'target':str(p.relative_to(root)),'opened':True})
  except (ValueError,OSError,UnicodeError) as e:failures.append({'document':str(doc.relative_to(root)),'target':target,'error':str(e)})
r={'scope':'current root Markdown, ten packet documents and lineage; archived historical links explicitly excluded','documents':len(files),'opened_targets':opened,'external_references':external,'failures':failures,'ok':not failures,'semantic_checks':'tools/verify-evidence.py verifies numerical/source assertions separately; opening targets alone is not semantic certification'}
(root/'evidence/link-check.json').write_text(json.dumps(r,indent=2)+'\n')
print(json.dumps({'ok':r['ok'],'documents':r['documents'],'opened_targets':len(opened),'failures':failures},indent=2));sys.exit(0 if r['ok'] else 1)
