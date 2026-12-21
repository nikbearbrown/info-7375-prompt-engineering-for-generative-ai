# README 'First run on a clean machine', steps 3-9 exactly as written, in a folder extracted from the pre-release zip
# zip: Kommuri_Siddi_INFO7375_FinalProject-prerelease-ff80c6ab.zip sha256 f6b5f332ef75191d9d32d867247f07560798b1eb53c33c54641967b25e12dbd6
# extracted outside the repository; no sibling folders; at 2026-12-20 08:16:26 EST; Python 3.13.2

## step 3: $ python -m unittest discover -s tests
OK
APPROVAL COUNTS: approved (test fixture)
  re-checked stripe:1: on list None, lookup None -> live
released 1 postings -> runs/R/js5/released-fb3d43950cf9-20261220T131655Z.json
exit: 0

## step 4: $ python -m js5 show 2026-12-20T02-52-00Z
run 2026-12-20T02-52-00Z  fingerprint 7174258a4019e13815a8ad79c5f6db3f92aa5ea3aae1002d80afa7b5dd92bf75  created 2026-12-20T02:54:34+00:00  expires 2026-12-21T02:54:34+00:00
evaluated 15: propose 1, refuse 3, defer 11, escalate 0
exit: 0

## step 5: $ python -m js5 check 2026-12-20T02-52-00Z
NO VALID APPROVAL: no approve decision for this run
exit: 1

## step 6: $ python check/fingerprint_check.py runs/2026-12-20T02-52-00Z/js5/proposal.json
proposal:                 run 2026-12-20T02-52-00Z, created 2026-12-20T02:54:34+00:00, real
fingerprint stored in it: 7174258a4019e13815a8ad79c5f6db3f92aa5ea3aae1002d80afa7b5dd92bf75
fingerprint recomputed:   f8764b622cfad43e21269d2ef5e5c0e70c98df94a19c120de5e846adcacdc749
NO APPROVAL names this proposal (run 2026-12-20T02-52-00Z, created 2026-12-20T02:54:34+00:00): nothing authorizes it
exit: 1

## step 7: $ python -m js5 release 2026-12-20T02-52-00Z
NO VALID APPROVAL: no approve decision for this run
release refused: the shortlist is not released without a counting approval
exit: 1

## step 8: $ python -m js5 evalset --set dev --replay evidence/evalset/dev-development-20261220T001847Z
  D09 Data Analyst                                 label=skip live=live    rules=reject      claude=not_relevant -> refuse
  D10 Technical Writer, Machine Learning Platform  label=skip live=live    rules=keep        claude=not_relevant -> defer
dev: 10 postings; suitable and live 3: found 3 ['D03', 'D06', 'D07'], incorrectly rejected 0 [], held for a person 0 []; recall 1.00, false-rejection rate 0.00; false keeps 0 []; correct 10/10
saved: evidence/evalset/dev-development-20261220T131712Z-replay/results.json  (Claude judgments: replayed from evidence/evalset/dev-development-20261220T001847Z)
exit: 0

## step 9: $ python -m js5 links
17 documents, 140 links, 0 not OK
exit: 0

## step 9: $ python -m js5 claims
  SUPPORTED    C15   A fresh export of the folder alone, outside the repository, passed its  (text found)
  SUPPORTED    C16   After the Priority 3 items, 207 tests pass with Windows' ssh-keygen.  (text found)
  SUPPORTED    C16b  ... and with Git's ssh-keygen.  (text found)
  SUPPORTED    C17   While a throwaway ssh-agent held a passphrase-protected key, the agent  (text found)
exit: 0

## step 7 check: evidence/refusals.jsonl in this copy
{"at": "2026-12-20T13:17:12+00:00", "action": "release", "target": "runs/2026-12-20T02-52-00Z/js5/proposal.json", "reason": "the shortlist is not released without a counting approval: no approve decision for this run"}

## step 3 again with Windows' ssh-keygen first on PATH
Ran 211 tests in 44.837s
OK (skipped=2)
