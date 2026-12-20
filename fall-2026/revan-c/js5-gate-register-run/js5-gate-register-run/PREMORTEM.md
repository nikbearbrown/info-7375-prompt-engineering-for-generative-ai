# 06 · Controlled failure prediction F1

Pre-run design, pending owner review. No failure, clearance or recovery is claimed. The [contract](APPROVAL.md) restricts this experiment to local copies.

1. Preserve the clean two-card proposal and its fingerprint. In a labeled simulation only, capture a matching yes. Keep this separate from the owner's decision log.
2. In a copy, replace the title of klaviyo:8041054003 with “Senior Software Engineer” while preserving its ID. Retain the historical boards, source pins and dates. Submit the changed copy and simulated yes with the old fingerprint together. A real console must stop before asking for a response on this failed display. Predict refusal with both fingerprint_mismatch and source_title_mismatch. Compare the old digest with the altered bytes and independently compare the changed title with JS4. Preserve both results even if one alone would refuse.
3. Recompute the altered proposal's hash and supply the matching simulated response in a new trial. Predict source_title_mismatch and a passing fingerprint comparison. The new digest matches the altered bytes. It cannot validate the title against JS4.
4. The independent reader must verify the [pinned inputs](inputs.sha256), reconstruct cards and counts directly from JS4 memory, and verify the A07 phrase in the saved Klaviyo body. It must compare against the projection and proposal without importing project.py, the builder or the gate. Record the expected and observed title, hashes, reasons and exit results. If either trial passes, stop and retain the failure.
5. Rebuild from unchanged originals. Preserve both altered copies as labeled evidence. Compare the rebuilt proposal with the clean one. Ask the owner to inspect both recovered cards against source. Record what was actually reviewed or leave recovery pending. A new real decision requires fresh input.

The reader shares JS4's upstream facts and cannot establish current availability or detect every earlier classification error. A checksum does not prove that a person read the cards. [Decision records](ACTIONS.md) document actions only.

|Risk|Detection and response|Remaining limit|
|---|---|---|
|Missing leads or stale data|Show the observation time and separate absent records|No live recommendation|
|Malformed or duplicate source|Check digests, unique IDs and counts before display|Upstream judgments can still be wrong|
|Untrusted text or personal data|Escape display text and stop on personal details|Titles can mislead|
|Overload or reuse|Defer overflow and require a new response every time|Private-terminal trust and fatigue|

The v1 design review already occurred. Keep it separate from the final audit. The owner must record any final audit predictions before requesting that critique.
