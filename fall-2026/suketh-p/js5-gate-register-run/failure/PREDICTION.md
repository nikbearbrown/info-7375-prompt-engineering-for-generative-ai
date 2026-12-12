failure/PREDICTION.md
Pre-run prediction · 11 December 2026
I expect the shortlist can mark a posting as open when it picks up a valid HTTP 200 response for a different posting. In JS2, an HTTP 200 with an empty jobs list initially counted as usable. For JS5, I want to check that the response belongs to the exact posting before I rely on it.

I’ll trigger this in a labelled fixture. I’ll take a successful Greenhouse lookup, attach its original response and SHA-256 to a different posting on the same board, and deliberately record that posting as open.

My independent check will read the expected posting ID from the lookup plan and compare it by hand with the id in the raw JSON. I’ll also check which endpoint returned that response. This gives me a separate verification path because I’m reading the saved source directly, without using the agent’s parser or its verdict.

I expect the check to show both IDs and flag the open claim as unsupported, even though the response hash matches. I’ll hold the batch. If I can get matching evidence for the correct posting, I’ll rebuild the proposal and rerun the check before I take a fresh approval decision.
