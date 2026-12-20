"""Which events are worth putting in a plan. A fixed, inspectable rule, not a model's opinion:

An event is NOTABLE when it is not a routine format (class, workshop, meetup, open mic, ...) AND either
  (a) it has its own Wikipedia article: one of the top 3 Wikipedia search hits has the same normalized
      title (or the same title with a place prefix of at most 6 characters), or
  (b) the destination's Wikivoyage guide mentions it by name.
Everything else is still listed in Before you go, but never scheduled into the itinerary."""
import re
import unicodedata

from .net import ToolError, fetch_json

ROUTINE = re.compile(r"\b(class(es)?|workshops?|meet-?ups?|open mic|lessons?|networking|language exchange|webinar|"
                     r"speed dating|pub crawl|all[- ]?(u|you)[- ]?can[- ]?drink|friending|tutorial|seminar|bootcamp)\b", re.I)
WIKI_LANG = {"JP": "ja", "FR": "fr", "DE": "de", "ES": "es", "IT": "it", "CN": "zh", "TW": "zh", "KR": "ko",
             "PT": "pt", "BR": "pt", "NL": "nl", "RU": "ru", "MX": "es", "AR": "es"}


def norm(s):
    s = unicodedata.normalize("NFKC", s or "").lower()
    s = re.sub(r"\b(19|20)\d{2}\b|\b\d+(st|nd|rd|th)\b|\(.*?\)", " ", s)  # years, "70th", parentheticals
    return re.sub(r"[\W_]+", " ", s).strip()


def wikipedia_article(title, lang="en"):
    """Title of a Wikipedia article whose normalized title equals the event's, else None."""
    q = norm(title)
    if len(q) < 4:
        return None
    f = fetch_json(f"https://{lang}.wikipedia.org/w/api.php", {"action": "query", "list": "search", "srsearch": title,
                                                               "srlimit": 3, "format": "json"}, ttl_hours=24 * 30)
    for hit in (f.data.get("query") or {}).get("search", []):
        h, e = norm(hit["title"]).replace(" ", ""), q.replace(" ", "")  # CJK titles are written without spaces
        # same title, or the article title is the event name plus a short place prefix ("京都・嵐山花灯路")
        if h == e or (e in h and len(h) - len(e) <= 6):
            return {"title": hit["title"], "url": f"https://{lang}.wikipedia.org/wiki/{hit['title'].replace(' ', '_')}"}
    return None


def classify(event, guide_text, country_code, errors=None):
    """-> (notable: bool, reason: str)"""
    name = event.get("name") or ""
    if ROUTINE.search(name):
        return False, "routine format (class/workshop/meetup...): listed, not scheduled"
    n = norm(name)
    if len(n) >= 6 and n in guide_text:
        return True, "mentioned by name in the Wikivoyage guide"
    langs = ["en"] + ([WIKI_LANG[country_code]] if country_code in WIKI_LANG and re.search(r"[^\x00-\x7f]", name) else [])
    for lang in langs:
        try:
            art = wikipedia_article(name, lang)
        except ToolError as e:
            if errors is not None:
                errors.append({"part": "event notability", **e.as_dict()})
            return False, "notability check failed (Wikipedia unreachable): listed, not scheduled"
        if art:
            return True, f"has its own Wikipedia article: {art['title']} ({art['url']})"
    return False, "no Wikipedia article and not in the guide: listed, not scheduled"
