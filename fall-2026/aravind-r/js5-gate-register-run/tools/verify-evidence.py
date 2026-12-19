#!/usr/bin/env python3
"""Offline recomputation from saved records. Does not assert employer truth."""
import hashlib,json,sys
from pathlib import Path
root=Path(__file__).resolve().parent.parent
read=lambda p:json.loads((root/p).read_text())
run=Path(read('evidence/run-index.json')['public_run'])
metrics=read('evidence/final/metrics.json')
scores=read(run/'scores.json')['scores']
raw=(root/run/'raw/gh-stripe.json').read_bytes()
body=json.loads(raw)
trace=[json.loads(x) for x in (root/run/'trace.jsonl').read_text().splitlines()]
proposal=read('evidence/final/proposal.json')
checks={
 'count_evaluated':metrics['counts']['evaluated']==len(scores)==len(body['jobs']),
 'count_skipped':metrics['counts']['skipped']==sum(s['decision']=='reject' for s in scores),
 'skip_fraction':metrics['skip_rate']==sum(s['decision']=='reject' for s in scores)/len(scores),
 'source_sha256':metrics['source_sha256']==hashlib.sha256(raw).hexdigest(),
 'listing_trace':len(next(t for t in trace if t.get('event')=='listing' and t.get('board')=='gh-stripe')['ids'])==len(scores),
 'no_model_calls':len(read(run/'claude-calls.json'))==0,
 'attention_limit':len(proposal['items'])==3 and [p['id'] for p in proposal['items']]==[s['id'] for s in scores if s['decision']=='keep'][:3],
 'no_real_approval':read('evidence/final/gate-result.json')['real_owner_approval'] is False,
}
live=read(run/'liveness.json')
checks['selected_single_posting_200']=all(any(l['id']==p['id'] and l['board']==p['board'] and l['http_status']==200 and l['endpoint']=='single-posting' for l in live) for p in proposal['items'])
checks['selected_in_source']=all(any(str(x['id'])==p['id'] and x['title']==p['title'] and x['absolute_url']==p['source_url'] for x in body['jobs']) and p['source_sha256']==hashlib.sha256(raw).hexdigest() for p in proposal['items'])
adversarial=read('evidence/adversarial-results.json')
checks['adversarial_recomputed']=adversarial['counts']['skipped']==sum(r['decision']=='skip' for r in adversarial['rows'])==6 and adversarial['counts']['evaluated']==len(adversarial['rows'])==12
checks['controlled_failure_rejected']=read('evidence/controlled-failure/record.json')['caught']['python']['exit']==2
cases=read('evidence/adversarial-input.json')['cases']
expected={c['posting']['id']:c['expected'] for c in cases}
checks['all_fixture_decisions']=len(expected)==12 and {r['id']:r['decision'] for r in adversarial['rows']}==expected
checks['overflow_ids']=metrics['overflow_ids']==[s['id'] for s in scores if s['decision']=='keep'][3:] and len(metrics['overflow_ids'])==metrics['overflow']
d=root/'evidence/controlled-failure'
checks['restored_bytes_and_check']=(d/'restored.json').read_bytes()==(d/'original.json').read_bytes() and read('evidence/controlled-failure/record.json')['recovered']['python']['exit']==0
suite=(root/'evidence/suite-final.txt').read_text()
checks['final_tests_pass']=all(line in suite for line in ['# tests 255','# pass 255','# fail 0'])
checks['actual_processes_distinct']=len({e['pid'] for e in read('evidence/two-process-memory/record.json')['events']})==2
checks['stale_merge_gone']=read('evidence/two-process-memory/record.json')['final']['postings']['gh-stripe:1']['status']=='gone'
r={'check':'independent-python-record-recomputation','checks':checks,'ok':all(checks.values()),'limitations':'Saved records can be forged by an operator; this checks consistency, not consent or current employer availability.'}
print(json.dumps(r,indent=2));sys.exit(0 if r['ok'] else 1)
