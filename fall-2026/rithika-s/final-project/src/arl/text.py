"""Text normalisation shared by the leak rule (arl.leak_v3) and ARL Scout.

Moved unchanged from arl.leak_v3 so the Scout Verifier can use `content_tokens` without
importing arl.data, arl.llm or any policy (docs/scout/CONTRACT.md, section 8). Keep this
module dependency-free within arl.

Known limitation, kept on purpose: `stem` turns "does" into "doe". Fixing it would change
the committed M1/M2 leak results.
"""

from __future__ import annotations

import re
import unicodedata

from sklearn.feature_extraction.text import ENGLISH_STOP_WORDS


def stem(token: str) -> str:
    """Simple plural stemming: counties->county, boxes->box, borers->borer (not 'glass')."""
    if len(token) > 4 and token.endswith("ies"):
        return token[:-3] + "y"
    if len(token) > 4 and token.endswith(("sses", "shes", "ches", "xes", "zes")):
        return token[:-2]
    if len(token) > 3 and token.endswith("s") and not token.endswith(("ss", "us", "is")):
        return token[:-1]
    return token


def content_tokens(text: str) -> set[str]:
    """Lowercased, accent-folded, stemmed words minus stopwords and single letters."""
    folded = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode().lower()
    words = re.findall(r"[a-z0-9]+", folded)
    return {stem(w) for w in words if w not in ENGLISH_STOP_WORDS and (len(w) > 1 or w.isdigit())}
