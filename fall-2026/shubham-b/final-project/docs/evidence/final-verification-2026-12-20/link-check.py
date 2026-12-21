import re, os, sys
def slug(h):
    h = h.strip().lower()
    h = re.sub(r'[^\w\- ]', '', h)
    return h.replace(' ', '-')
def anchors(p):
    out=set()
    for l in open(p, encoding='utf-8'):
        m = re.match(r'^#{1,6} (.*)', l)
        if m: out.add(slug(re.sub(r'`','',m.group(1))))
    return out
bad=0; n=0
for f in sys.argv[1:]:
    d=os.path.dirname(f)
    for m in re.finditer(r'\]\(([^)\s]+)\)', open(f,encoding='utf-8').read()):
        u=m.group(1)
        if u.startswith('http'): continue
        path,_,frag=u.partition('#')
        tgt=os.path.normpath(os.path.join(d,path)) if path else f
        n+=1
        if not os.path.exists(tgt): print('MISSING', f, u); bad+=1; continue
        if frag and os.path.isfile(tgt) and tgt.endswith('.md') and frag not in anchors(tgt):
            print('NOANCHOR', f, u); bad+=1
print(f'{n} relative links checked, {bad} broken')
