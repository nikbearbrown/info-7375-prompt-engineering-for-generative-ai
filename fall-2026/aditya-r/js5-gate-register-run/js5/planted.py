"""DELIBERATELY PLANTED DEFECT for the controlled failure (packet/pre-mortem.md, PM-1).

A workplace reader that trusts Ashby's `isRemote` flag alone and asserts "Fully remote (United States)".
It is the mistake Aditya warned about in JS4 ("Looking only at the remote flag would have produced a
confident answer to the wrong question"). In the 2026-12-06 Notion capture, 107 of 177 postings carry
isRemote=true together with workplaceType=Hybrid.

It is used only when a run is started with `--plant naive-workplace`. Every run that uses it is labeled
PLANTED in its outputs. The default screen never imports it.
"""
from .screen import check_location

PLANT_ID = "naive-workplace"


def naive_workplace(p, sents):
    if p.get("isRemote") is True:
        return None, {"field": "workplace", "value": "Fully remote (United States)",
                      "evidence": [{"kind": "field", "field": "isRemote", "value": True}]}
    return check_location(p, sents)
