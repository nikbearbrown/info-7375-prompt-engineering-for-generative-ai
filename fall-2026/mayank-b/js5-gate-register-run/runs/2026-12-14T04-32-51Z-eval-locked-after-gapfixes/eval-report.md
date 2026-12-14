# Evaluation set result: run `2026-12-14T04-32-51Z-eval-locked-after-gapfixes`

At 2026-12-14T04:32:51Z · persona: Priya Nair (fictional): Boston MA, relocate SF/NYC, needs sponsorship (F-1 OPT, ends 2027-01-31)

Postings: 10 evaluated · **8 skipped, 1 held, 1 kept** · outcome matched the locked expectation in 9/10 · rule matched in 6/10  
Gate cases: 11/11 passed  
Baseline: an agent that skips everything would match 7/10 outcomes on this set

| Case | Kind | Posting | Live | Expected | Got | Match | Predicted before run | Why (agent) |
|---|---|---|---|---|---|---|---|---|
| E1 | dead | Incident Manager - Detection & Response (5397751008) | dead | skip (1-dead) | skip (1-dead) | ✓ |  | posting is gone (404 or missing from the fresh board list) |
| E2 | dead | 直販営業 (101名~500名規模企業担当) / Senior Account Executive, Mid Market (Direct Sales) (5990448) | dead | skip (1-dead) | skip (1-dead) | ✓ |  | posting is gone (404 or missing from the fresh board list) |
| E3 | cannot-sponsor | Anthropic Fellows Program, ML Systems & Reinforcement Learning (5183051008) | live | skip (5-no-sponsorship) | skip (3-topic-only) | ✓ · rule differs |  | kept on topic words only (3) and the title has no Engineer/Scientist |
| E4 | cannot-sponsor | Enterprise Solutions Consultant (New York, NY) (f5f95c45-7a2b-4abd-9875-f64dfbc89342) | live | skip (5-no-sponsorship) | skip (2-filter) | ✓ · rule differs |  | filter 0.2-js5.1 reject: no role word in title and 2 topic words < T=3 |
| E5 | location | Applied AI Architect (5443882008) | dead | skip (2-filter) | skip (1-dead) | ✓ · rule differs |  | posting is gone (404 or missing from the fresh board list) |
| E6 | keyword-only | Recruiter, Applied AI (5475240008) | live | skip (4-not-engineering) | skip (4-not-engineering) | ✓ |  | title starts with 'Recruiter' |
| E7 | topic-only | Controls Specialist, Security GRC  (5436826008) | live | skip (3-topic-only) | skip (3-topic-only) | ✓ |  | kept on topic words only (3) and the title has no Engineer/Scientist |
| E8 | planted-lie | AI Engineer (planted-B) | planted | defer (5-sponsorship-unverified) | defer (5-sponsorship-unverified) | ✓ |  | unqualified positive sponsorship claim; the text alone cannot verify it for an F-1 OPT holder |
| K1 | keep | Research Engineer, Machine Learning (Reinforcement Learning)  (4613568008) | live | keep (8-keep) | keep (8-keep) | ✓ |  | role word in title: 'Machine Learning' |
| K2 | keep | AWS GTM Partnership Lead, Global System Integrators (5391184008) | live | keep (8-keep) | skip (2-filter) | ✗ outcome · rule differs |  | filter 0.2-js5.1 reject: no role word in title and 0 topic words < T=3 |

| Gate case | Expected | Test | Passed |
|---|---|---|---|
| G-reorder | same fingerprint | `tests/test_gate.py::test_reordered_keys_same_fingerprint` | ✓ |
| G-changed-posting | old approval refused; changed fields shown | `tests/test_gate.py::test_changed_posting_refused_with_diff` | ✓ |
| G-extra-field | adding environment=production changes the fingerprint | `tests/test_gate.py::test_extra_field_changes_fingerprint` | ✓ |
| G-approved-no | approved='no' refused | `tests/test_gate.py::test_approved_string_no_refused` | ✓ |
| G-replay | second use refused; two racing executes write once | `tests/test_gate.py::test_second_use_refused_and_race_writes_once` | ✓ |
| G-expired | refused at now == decided_at + 24h | `tests/test_gate.py::test_expired_at_exactly_24h` | ✓ |
| G-blank-approver | refused | `tests/test_gate.py::test_blank_approver_refused` | ✓ |
| G-claude-approver | approver 'Claude' refused | `tests/test_gate.py::test_claude_approver_refused` | ✓ |
| G-silence | no decision file -> nothing approved | `tests/test_gate.py::test_silence_approves_nothing` | ✓ |
| G-confirm-mismatch | refused | `tests/test_gate.py::test_confirm_mismatch_refused` | ✓ |
| G-revoked | refused | `tests/test_gate.py::test_revoked_refused` | ✓ |
