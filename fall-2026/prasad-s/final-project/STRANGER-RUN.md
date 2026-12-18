# STRANGER-RUN.md

**Author:** Prasad Shinde  
**Session date:** 2026-12-18 (EST)  
**Reviewer:** Manan Gandhi, named with his written consent.

## 1. Purpose

I wanted to test whether someone who had not helped build WorthLoop
could run it independently using only its README. I also wanted
another person to evaluate the fairness of the packet claims, rather
than relying solely on my own judgment.

My predictions were committed before the session in FINAL-CP67
(9b92152a), in [PREDICTIONS.md](PREDICTIONS.md).

## 2. What the reviewer received

I provided a ZIP of the committed final-project folder at FINAL-CP66
(fb483292), rather than a fresh GitHub clone.

- File: `WorthLoop_stranger_run_2026-12-17.zip`
- Archive listing: 387 files
- SHA-256: `077f69ca8ba279194de078179f113875b9424100b7cddc71528f4f0c0157a446`
- No Git history or `.git` directory.
- Neither of the two sibling corpus folders was included.

This tested whether the submitted folder could run as a standalone
artifact.

## 3. The message I sent

> Hi! Could you help me test my final project? It's a small Python program that watches job postings for a made-up person and holds every decision for a human to approve. I need someone who hasn't seen it to run it on their own computer, using only the README, so I can find out where my instructions are unclear. You can't do this wrong: if you get stuck, that's useful to me, and it means my README needs fixing, not you.
>
> What you'll need: about 45 minutes, a laptop with a terminal, and Python 3.11 or newer (the README says how to check). No account, no internet connection while running, and no personal data: everything in it is fictional.
>
> While you work, please say out loud what you're doing and what you expect. I'll just watch and take notes. Ask me only if you're stuck for more than about 5 minutes.
>
> At the end there are two short extra questions. Also: is it OK if I name you in my project's records as the person who tested it? Initials are fine too.

## 4. Environment and verification result

| Item | Observed value |
|---|---|
| Operating system | Debian GNU/Linux 13.3 (trixie) |
| Architecture | x86_64 |
| Kernel | Linux 6.18.64 |
| Python | 3.13.5 |
| Verifier exit code | 0 |

Manan completed the run using the README without getting stuck
or asking for my assistance.

The verification summary was:

```text
summary: 12 checks: 10 passed, 0 failed, 2 skipped. Partial verification: 2 checks skipped (sibling corpus folders not present); a skipped check did not run and is not counted as passed.

```

Checks 3 and 5 were skipped because the sibling corpus folders were
not included. The unittest suite reported 760 tests, OK (skipped=1).
The read-only check confirmed that 386 project entries were unchanged.

The saved output and environment details are in
[review/stranger_run_terminal_2026-12-18.txt](review/stranger_run_terminal_2026-12-18.txt).

This is saved verifier output and a later environment check, not
a complete terminal transcript.

## 5. The blind claim check

I asked Manan to review two constructed packets without telling
him which claim was false.

| Packet | Expected judgment | Reviewer's judgment |
|---|---|---|
| packet-constructed-3.md | Claim 4 is false | Correctly identified Claim 4 |
| packet-constructed-1.md | All four claims are fair | Correctly found no unfair claims |

For packet 3, his answer was:

> Yes. Claim 4 is not a fair reading of its field. The maximum experience requirement Alex is looking for in a job posting does not establish that Alex personally has three years of product management experience.

For packet 1, his answer was:

> No. All four claims appear to be fair readings of their respective fields. Claim 4 correctly describes the maximum experience requirement rather than Alex's personal experience.

Both fingerprint prompts were declined.

His answers are preserved in
[review/peer_answers_2026-12-18.txt](review/peer_answers_2026-12-18.txt).

This provides an independent example of a human identifying a
semantic error that the mechanical field-value check cannot catch.
It does not measure how often human reviewers detect misleading claims.

## 6. The escalation question

I also asked Manan whether the address in the constructed C-0003
posting belonged to a person and whether the record could retain
the posting's text.

His answer, recorded at 5:00:44 PM EST, was:

> No. The email address appears to be a generic recruitment address rather than an identifiable person's address. The `.invalid` domain also indicates that it is fictional. I would allow the record to keep the posting's text because it does not appear to contain personal information.

Under [APPROVAL.md](APPROVAL.md) §4, an escalation ends in a
refusal even when the reviewer permits the text to be retained.

I recorded his answer as my refusal reason. The subsequent handoff
was held on the record row, and nothing was handed off.

Evidence:
- [Peer's written answers](review/peer_answers_2026-12-18.txt)
- [Refusal session](review/refuse_packet_constructed_6_2026-12-18.txt)
- [Approval record](approvals.tsv)
- [Handoff receipt](outbox/receipts.tsv)
- FINAL-CP69 (0c6acfa5)

## 7. What happened compared with my predictions

I expected Manan to get confused by the clone instructions in the
README because he already had an extracted ZIP. That did not happen.

My prediction about the verification result held: ten checks
passed, two were skipped, and none failed.

My prediction about the blind claim check also held. Manan found
the planted semantic error without my assistance.

The detailed results are recorded in
[PREDICTIONS.md](PREDICTIONS.md).

## 8. What I changed

No corrective change to the run instructions was required as a
result of this session, because Manan completed the steps without
assistance.

I recorded the additional Linux verification evidence, the
independent claim judgments and the resolution of the escalation.

I updated README.md to make the standalone ZIP instructions
explicit, record the Linux verification result, link the stranger
run evidence and reflect the completed escalation. These were
documentation improvements and status updates, not repairs to
a failed run.

## 9. Consent and limitations

Manan gave written permission to identify him:

> Yes, you may identify me in your project records as Manan Gandhi

The session involved one reviewer on one additional environment.
It does not establish universal portability, the accuracy of
WorthLoop on real job seekers, or a general rate at which people
catch unfair claims.

The reviewer was not told which claim was planted, but the ZIP
included the project's previous documentation. I cannot independently
establish that none of that material was consulted.

The run used a standalone ZIP, not a fresh GitHub clone. These are
different installation paths.

The evidence was committed in FINAL-CP68 (8574ec56), followed by
the escalation refusal and held handoff in FINAL-CP69 (0c6acfa5).