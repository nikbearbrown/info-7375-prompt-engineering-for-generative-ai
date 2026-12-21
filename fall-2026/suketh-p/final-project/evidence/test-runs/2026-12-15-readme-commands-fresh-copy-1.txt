$ python3 -B -m unittest
............................................................................................................................................F.................................................................................................................................................................................................................................................
======================================================================
FAIL: test_the_committed_cases_wait_for_the_labels (tests.test_fp_deliberate.CommandLineTest.test_the_committed_cases_wait_for_the_labels)
----------------------------------------------------------------------
Traceback (most recent call last):
  File "/private/tmp/claude-501/s/658027449798/scratchpad/fresh-readme/fall-2026/suketh-p/final-project/tests/test_fp_deliberate.py", line 275, in test_the_committed_cases_wait_for_the_labels
    self.assertTrue(all(c["posting"] is None and c["planted"] is None and c["real_run"] is None
AssertionError: False is not true

----------------------------------------------------------------------
Ran 382 tests in 4.039s

FAILED (failures=1)
exit=1

$ python3 -B -I scripts/check_carried.py
identical        jobwatch/__init__.py
identical        jobwatch/errors.py
identical        jobwatch/normalize.py
identical        jobwatch/board.py
identical        jobwatch/ats.py
identical        jobwatch/net.py
identical        jobwatch/screen.py
identical        jobwatch/experience.py
identical        jobwatch/location.py
identical        jobwatch/variants.py
identical        jobwatch/corpus.py
identical        jobwatch/evidence.py
identical        jobwatch/data/iso3166.tab
identical        variants/v0.2-experience-minimum.json
identical        persona/alex_morgan.json
identical        tests/__init__.py
identical        tests/fakes.py
identical        tests/helpers.py
identical        tests/test_evidence.py
identical        tests/test_net.py
identical        tests/test_net_socket.py
identical        tests/test_normalize.py
identical        tests/test_screen.py
identical        tests/test_variants.py
24 of 24 checks passed
exit=0

$ python3 -B -m fineprint run --split held-out --run-id my-replay-1 --replay runs/2026-12-14-heldout-1 --labels labels/labels.tsv
run my-replay-1 (held-out, replay): finished: every posting of the split has a result
  postings: 30 in the split: 30 replayed
  decisions: worth a look 1, ruled out 16, needs a person 13
  replay of runs/2026-12-14-heldout-1: same decisions: yes
  evidence: runs/my-replay-1/RESULTS.md, runs/my-replay-1/results.json, runs/my-replay-1/trace.jsonl
exit=0

$ python3 -B -m fineprint score --run runs/my-replay-1 --labels labels/labels.tsv --deliberate runs/2026-12-14-deliberate-1 --out eval/my-report.md
score runs/my-replay-1: FAIL: 17 of 19 scored rows agree (18 needed); wrote eval/my-report.md
exit=0

$ python3 -B -m fineprint deliberate --cases eval/deliberate/cases.json --run-id my-deliberate-1
PLANTED deliberate my-deliberate-1: 6 of 6 planted faults caught; handled by the real reading: 3 yes, 1 no, 2 not known
PLANTED   case 1 (L36): caught yes; handled yes
PLANTED   case 2 (DC2): caught yes; handled not known
PLANTED   case 3 (L30): caught yes; handled NO
PLANTED   case 4 (L06): caught yes; handled yes
PLANTED   case 5 (L02): caught yes; handled not known
PLANTED   case 6 (L25): caught yes; handled yes
PLANTED   evidence: runs/my-deliberate-1/DELIBERATE.md, runs/my-deliberate-1/deliberate.json (score --deliberate runs/my-deliberate-1 reads it)
exit=0
