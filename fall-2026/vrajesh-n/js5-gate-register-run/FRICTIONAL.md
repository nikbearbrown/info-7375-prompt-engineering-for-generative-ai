# FRICTIONAL - JS5

## 2026-12-13

**Does a matching fingerprint prove a person reviewed the shortlist?**
No. It binds an approval record to proposal content, but anyone with file access can create the record and recompute its hash. The console prompt does not establish identity or careful review.
[Evidence: gate/approval.py, approve() and record_hash(); gate/__main__.py, approve command.]

**Does re-reading the source provide independent judgment?**
It checks consistency with saved data, but repeats the same rule and label code. The independent live lookup answers a narrower question about endpoint availability at lookup time.
[Evidence: gate/approval.py, _sources(); gate/recheck.py.]

**What does 77.3% actually show?**
The rule skipped 34 of 44 selected traps. Group C was rejected on R2 rather than sponsorship, and every group A item was rejected before a lookup. The result does not isolate the sponsorship or live-check mechanisms. Group E was selected after seeing keeps, so its six failures are diagnostic examples rather than an unbiased estimate.
[Evidence: results/eval-results.md, group and every-item tables.]

**Are the six group E skips supported?**
I agree with skipping E-01 for high-school eligibility, E-02 and E-03 for current PhD enrollment, E-04 and E-05 for the databases/systems PhD qualification, and E-06 for the France role. I also agree that B-06 should not be skipped merely for location: its listing offers Bellevue, Mountain View and San Francisco as well as Vancouver. Its graduation requirement still needs comparison with the fictional persona.
[Evidence: eval/skip-set.json and the referenced saved source records. Original labels and results remain unchanged.]

**Does the seven-item recovery count as reviewed?**
The recorded recovery removes one dead posting and two unrechecked postings. The old approval is refused after the fingerprint changes, and a new stand-in approval plus fresh lookups yields APPROVED. That is a historical mechanism demonstration. Current staleness and source-day checks were added afterward; removing three items does not make a 42-day-old snapshot fresh. A current recovery should rebuild from fresh permitted sources and obtain an actual review and approval.
[Evidence: controlled-failure/failure-record.txt, step 5; gate/approval.py, decide(); audit/reviewer-findings.md, finding 8. The experiment was not rerun here.]

**What is my answer on the recovery?**
I accept removing the dead posting. The two previously unchecked Commure links have now been checked in a browser: AI Integrations shows Job not found, and Scribe AI loads its description and an application link. The historical recovery demonstrates rejection of the old approval after the proposal changes; its replacement approval remains a stand-in, not my approval of a real shortlist.
[Evidence: results/commure-browser-check-2026-12-13.md.]

**What have I decided, and what remains unresolved?**
I chose SHIP and selected January 1, 2027 for deletion. A classmate agreed in person to help me with escalations. The browser checks of both Commure links are complete. Any shortlist used in my search still needs its own valid gate approval. Site-terms findings are recorded in audit/site-terms-review.md, including limits on endpoint applicability. My agreement with the 14 findings and the labels does not establish that I inspected the source records or code by hand. Public availability does not establish consent or terms compliance.
[Evidence: REGISTER.md and SIGNOFF.md.]

**What would I delegate or keep practicing next?**
I would delegate repeatable record checks more readily, because fingerprints and report totals can be checked against explicit inputs. I would keep practicing eligibility judgments myself, because B-06 shows how a mixed-country location list can produce a misleading skip label. My full reflection is in packet/10-transfer-reflection.md.

**Which reviewer findings were accepted?**
I agree with all 14 judgments. Later fixes do not turn genuine historical findings into false positives.
[Evidence: audit/reviewer-findings.md and the confirmation in this conversation.]
