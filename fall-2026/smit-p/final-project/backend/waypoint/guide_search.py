"""Retrieval over the destination guide's sections (BM25, standard library only).
Returned passages carry page, revision, URL and retrieval date so answers can cite them."""
import math
import re
from collections import Counter

STOP = set("the a an and or of to in on for is are be by with at from as it this that you your can".split())


def _tok(s):
    return [w for w in re.findall(r"[a-z0-9]+", s.lower()) if w not in STOP]


def search(sections, query, k=3):
    docs = [_tok(s["heading"] + " " + s["heading"] + " " + s["text"]) for s in sections]
    if not docs:
        return []
    N, avg = len(docs), sum(map(len, docs)) / len(docs)
    df = Counter(w for d in docs for w in set(d))
    q = _tok(query)
    scored = []
    for s, d in zip(sections, docs):
        tf = Counter(d)
        sc = sum(math.log(1 + (N - df[w] + 0.5) / (df[w] + 0.5)) * tf[w] * 2.2 / (tf[w] + 1.2 * (0.25 + 0.75 * len(d) / avg))
                 for w in q if w in tf)
        if sc > 0:
            scored.append((sc, s))
    scored.sort(key=lambda x: -x[0])
    return [{**s, "score": round(sc, 2), "text": s["text"][:900]} for sc, s in scored[:k]]
