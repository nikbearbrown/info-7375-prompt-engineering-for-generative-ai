# Notes keep check observations and untrusted posting text tied to their source.

# Pass only changed facts so a retry cannot restore stale posting text.
def updates(source: dict, kept: dict, checks: list[dict]) -> dict:
    records = {}
    for check in checks:
        key = check.get("key")
        if key is None:
            continue
        if key not in records:
            records[key] = {"source": source, "observations": []}
        records[key]["observations"].append({
            "claim_id": check["claim_id"], "status": check["status"], "source": source,
        })
    for key, posting in kept.items():
        records[key].update(posting_text=posting.content, posting_text_source=source)
    return records
