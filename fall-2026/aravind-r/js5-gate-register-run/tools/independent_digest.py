#!/usr/bin/env python3
"""Independent byte-fingerprint check, not an approval or source-truth check.
The JS5 proposal schema uses integers, strings, booleans, null and JSON containers.
Unicode object keys are restricted to ASCII to avoid JS/Python sort differences.
"""
import hashlib,json,sys
from pathlib import Path

def validate(x):
    if x is None or isinstance(x,(str,bool)): return
    if isinstance(x,int) and abs(x)<=9007199254740991: return
    # JS JSON number rendering differs from Python's floats. JS5 fingerprint
    # proposals use integer score millionths rather than floating point scores.
    if isinstance(x,list):
        for v in x: validate(v)
        return
    if isinstance(x,dict):
        for k,v in x.items():
            if not k.isascii(): raise ValueError('ASCII keys required by independent canonical profile')
            validate(v)
        return
    raise ValueError('independent checker requires safe integers, no floats')

def check(proposal,approval):
    validate(proposal)
    raw=json.dumps(proposal,sort_keys=True,separators=(',',':'),ensure_ascii=False,allow_nan=False).encode('utf8')
    digest=hashlib.sha256(raw).hexdigest()
    return {'check':'independent-python-fingerprint','fingerprint':digest,'matches':digest==approval.get('fingerprint'),'scope':'digest only; not human authorization'}

if __name__=='__main__':
    try:
        p,a=(json.loads(Path(f).read_text()) for f in sys.argv[1:3])
        r=check(p,a);print(json.dumps(r,indent=2));sys.exit(0 if r['matches'] else 2)
    except (ValueError,OSError,TypeError) as e:
        print(json.dumps({'matches':False,'error':str(e)}));sys.exit(2)
