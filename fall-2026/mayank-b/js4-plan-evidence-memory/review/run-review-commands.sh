#!/usr/bin/env bash
# The review commands, for Mayank to run in his own terminal. They are offline: no network and no Claude calls.
# Usage, from js4-plan-evidence-memory/:
#   bash review/run-review-commands.sh 2>&1 | tee review/run-by-mayank.txt
set -uo pipefail
echo "== who / when / python"; date -u +%FT%TZ; python3 --version; git log -1 --format='HEAD %H %ad' --date=iso
echo; echo "== 1. offline tests"; python3 -I -m unittest discover -s tests 2>&1 | tail -3
echo; echo "== 2. the plan: acyclic, and runnable (probe skipped: offline)"; python3 -I js4.py plan-check --no-probe | python3 -c "import json,sys;d=json.load(sys.stdin);print('order',' '.join(d['order']));print('failures',d['failures'])"
echo; echo "== 3. S0 gate: the approved files unchanged since approval"; python3 -I -c "import sys;sys.path.insert(0,'src');from js4 import gate;print(gate.check('.'))"
for R in runs/2026-11-30T10-26-58Z-day1-replay runs/2026-11-30T10-28-55Z-day2-live-p1; do
  echo; echo "== 4. edges on $R"; python3 -I js4.py verify-run --run "$(basename $R)" | python3 -c "import json,sys;d=json.load(sys.stdin);print('pass',d['pass']);[print(' ',e['edge'],e['pass']) for e in d['edges']]"
  echo "== 5. summary check on $R (recomputed from the files)"; python3 -I js4.py summary-check --run "$(basename $R)" --summary "$R/summary.md" | python3 -c "import json,sys;d=json.load(sys.stdin);print('pass',d['pass'],'failed',d['failed'])"
done
echo; echo "== 6. the PLANTED summary (632 -> 699) must FAIL"; python3 -I js4.py summary-check --run 2026-11-30T10-28-55Z-day2-live-p1 --summary runs/planted/summary-PLANTED-632-to-699.md; echo "exit $? (1 = caught)"
echo; echo "== 7. two-day memory diff v2 -> v4"; python3 -I js4.py memory-diff 2 4 | python3 -c "import json,sys;d=json.load(sys.stdin);[print(' ',b,'new',x['added'],'gone',[c['key'].split('/')[-1]+' ('+c['source']+')' for c in x['status_changed']]) for b,x in d['boards'].items()]"
echo; echo "== 8. stale-write rejections"; cat state/rejections.jsonl
echo; echo "== 9. P1 sandbox outcome"; python3 -c "import json,glob;d=json.load(open(sorted(glob.glob('runs/*P1-SANDBOX/result.json'))[-1]));[print(' ',k,'final boards',d[k]['boards_in_memory']) for k in ('wrong-version-last-writer-wins','design-expected-version')]"
echo; echo "== 10. memory chain: each version's sha256_of_parent matches the parent file"; python3 -I -c "
import hashlib,json
for v in range(1,5):
    d=json.load(open(f'state/versions/memory.v{v:04d}.json')); p=open(f'state/versions/memory.v{v-1:04d}.json','rb').read()
    print(' v%d parent v%s by %s: %s'%(v,d['parent_version'],d['written_by'],'ok' if hashlib.sha256(p).hexdigest()==d['sha256_of_parent'] else 'BROKEN'))"
