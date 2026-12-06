#!/usr/bin/env bash
# The commands behind "Claude's check" in VERIFY.md. Run them from fall-2026/mayank-b/. Read-only, offline.
set -euo pipefail
R=js3-filter-tool-score/runs/2026-11-26T02-20-27Z-content
python3 -I - <<'EOF'
import collections, json, re, sys
sys.path.insert(0, 'js3-filter-tool-score/src')
from jsa import boards
from jsa3 import filter as F
R = 'js3-filter-tool-score/runs/2026-11-26T02-20-27Z-content/raw/'
cfg = json.load(open('js3-filter-tool-score/config/filter-v0.2.json'))
gh = boards.parse('greenhouse', open(R + 'greenhouse__anthropic__a1__200.json', 'rb').read())
print('C1  postings containing "We do sponsor visas":', sum('We do sponsor visas' in (j['text'] or '') for j in gh), 'of', len(gh))
for ats, f in [('greenhouse', 'greenhouse__anthropic__a1__200.json'), ('greenhouse', 'greenhouse__hubspotjobs__a1__200.json'), ('ashby', 'ashby__notion__a1__200.json')]:
    js = boards.parse(ats, open(R + f, 'rb').read())
    print('C3 ', f, dict(collections.Counter(F.evaluate(j, cfg)['verdict'] for j in js)))
print('C5 ', repr(re.search(r'Annual Salary:.{0,40}', gh[0]['text'], re.S).group(0)), '| apostrophe decoded:', "aren't" in gh[0]['text'])
a = json.load(open(R + 'ashby__notion__a1__200.json'))
print('C10', collections.Counter((j.get('isRemote'), j.get('workplaceType')) for j in a['jobs']))
EOF
echo "C13 trace fields that hold a wall clock:"; grep -o '"\(time\|at\|ts\|utc\)"' $R/trace.jsonl | sort -u || echo "  none"
