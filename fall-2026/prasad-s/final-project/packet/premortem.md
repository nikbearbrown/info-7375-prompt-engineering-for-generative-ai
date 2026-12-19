# premortem — packet
Added 2026-12-13: candidate failures and their evidence from Claude's notes of 2026-12-12; the pick is mine.

It's Dec 20 and the final failed. The failure: a packet claim cites a real persona field but says something false. The persona has seven fields — name, email, phone, target_titles, skills, locations, max_years_required — no work authorization, no experience. Code checks that the cited field exists and that quoted values match; it cannot check that the claim is a fair reading of the field. A claim like "authorized to work in the US" citing locations, or "three years of product experience" citing max_years_required, passes every code check and reads well. That is the one failure in the new parts that no test catches by construction.

How I'd notice: reading a packet at approval and finding a claim I can't trace to the field it cites — or worse, not noticing, and the professor's agent finding it.

The check that catches it: before any packet is approved, each claim is audited against its cited field — the field's exact value printed beside the claim — and any claim whose support isn't visible in that pairing is struck. The evaluation packets get the same audit, and the count of struck claims is reported with its denominator. If the audit strikes nothing across all packets, that is reported too, as a limit of the check rather than proof the claims are sound.
Previous: [Gates](gates.md).
Next: [Evidence](evidence.md).