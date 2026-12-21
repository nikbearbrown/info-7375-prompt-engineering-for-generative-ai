# His answer after the second regrade (2026-12-20)

**What he asked (21:27 EST):** "till i do this part regrade my assignment" (while he recorded his voice
for the demo). Two fresh Claude reviewers, with no part in building the project, regraded it read-only
against the rubric. No grade is recorded in this repository.

**What Claude Code reported (about 21:46 EST):** stale and overstated lines in its own documents, and four
gaps in the firewall that the reviewers found and Claude Code reproduced on a fresh copy of 7611fa8a:
hex with separators (and base64 with dots) passes the secret check and the leak scan; answers at the
review terminal are read by their first letter; a deferral does not end the firewall's session though
its message says so; a known contact written with a display name is stopped after untrusted text.
It recommended recording the four as known limits L12 to L15, each with a script, fixing the
documents, and no firewall code change, and asked: "Should I fix the documents and record the four new
gaps as known limits?"

**His answer (21:49:12 EST), exactly as he sent it:**

> I agree with your recommendation. Add the four new gaps as L12–L15, include a reproducible script for each, and correct all outdated or inaccurate documentation. Keep the firewall at v1.3 rather than introducing code changes with limited time remaining.
> My decision remains STOP for real-world use and allow controlled testing with fake data only.
> Additional Frictional entry:
> I initially chose to narrow the firewall's use, but I changed my decision to STOP after reviewing the remaining security gaps. Passing 146 tests does not mean the firewall is secure, especially when sensitive data can still escape. I would rather document these limitations honestly than rush fixes without enough time to test them properly. What remains unresolved is how to address these gaps and independently verify the fixes before approving real-world use.
> For Frictional entries 1 and 5, add pointers to the relevant existing evidence without inventing any records.
