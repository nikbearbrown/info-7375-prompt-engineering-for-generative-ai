#!/bin/bash
# C2 verification (Deepak chose "verified by running a count"): dataset sentences not found byte-for-byte in the raw body.
python3 -c "
import json
raw=open('runs/20261125T200226Z/raw/greenhouse_stripe_attempt1.body',encoding='utf-8').read()
n=b=0
for l in open('data/postings-20261125T200226Z.jsonl'):
    d=json.loads(l)
    if d['board']!='greenhouse:stripe': continue
    for s in d['sentences']:
        n+=1; b+= d['text'][s['start']:s['end']] not in raw
print('stripe dataset sentences:',n,'not found byte-for-byte in the raw body:',b)"
