# JS4 SEEDED

Run exit `error`

"no board ended ok"

## Supported

- "stripe" fetched: 766
- "stripe" new: 0
- "stripe" missing: 198
- "stripe" kept: 0
- "openai" fetched: 816
- "openai" new: 0
- "openai" missing: 266
- "openai" kept: 0

## Withheld

- "greenhouse:stripe:5601881/still_live": withheld true (insufficient, "seed capture cannot establish current liveness")
- "greenhouse:stripe:7368924/still_live": withheld true (insufficient, "seed capture cannot establish current liveness")
- "greenhouse:stripe:7466921/still_live": withheld true (insufficient, "seed capture cannot establish current liveness")
- "greenhouse:stripe:5416444/still_live": withheld true (insufficient, "seed capture cannot establish current liveness")
- "greenhouse:stripe:5601879/still_live": withheld true (insufficient, "seed capture cannot establish current liveness")

## Memory writes

```
{
  "stripe": {
    "status": "stale_data",
    "files": {
      "seen": "stale_data",
      "notes": "stale_data"
    }
  },
  "openai": {
    "status": "stale_data",
    "files": {
      "seen": "stale_data",
      "notes": "stale_data"
    }
  }
}
```

See `trace.jsonl` for write attempts and unconfirmed snapshots.
