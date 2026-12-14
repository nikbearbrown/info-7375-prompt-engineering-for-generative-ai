# 03 · Action surface

|Actor|Capability and limit|Effect and recovery|
|---|---|---|
|Operator|Verify the [registered sources](REGISTER.md) and rebuild the projection locally|Compare bytes before use. Keep original inputs unchanged.|
|Python replay|Read the snapshot and propose an ordered historical shortlist without network access|Save separate run evidence. Never overwrite an earlier run.|
|Independent checker|Read the pinned originals directly and compare counts, fields and digests|Stop on mismatch. Record a diagnostic without copying raw descriptions.|
|Owner|Inspect both cards, flag a dispute, defer, refuse or explicitly confirm [review](APPROVAL.md)|Quit to cancel. A new run always starts pending.|
|Decision writer|Append one structured outcome per attempt to local decisions.jsonl, with simulations in a separate file|No saved entry can authorize a decision. Append corrections separately. Stop if recording fails.|
|AI reviewer|Examine sanitized materials and suggest changes|No clearance rights. External disclosure cannot be recalled.|
|Publisher|Owner controls GitHub and Canvas delivery|Exclude personal logs and check the packet against the posted version.|

Append-only behavior is an application rule. A local user can edit files. Python runs with the user's permissions. No operating-system isolation or tamper-proof log is claimed.
