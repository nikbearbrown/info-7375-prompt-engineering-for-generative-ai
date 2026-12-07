*Written by Ashwin in chat on 2026-12-06 and pasted here unchanged by Claude Code.*

```text
Sign-off — Job-Search Agent 4

Checked:
- Stale-write rejection: test_stale_write_rejected_and_file_unchanged and test_second_proposal_from_same_revision_is_rejected.
- Planted-report mismatches: test_planted_count_99_vs_trace_is_caught, test_planted_pay_160000_is_caught, and the PayClause tests.
- Posting text stored as data: test_posting_text_stays_one_string_field and test_reader_rejects_a_forged_extra_field.
- Partial updates, truncation and backwards source time: test_failed_board_is_partial_and_healthy_board_still_saves, test_truncated_nonempty_list_is_frozen_not_removed, and test_source_time_going_backwards_freezes_the_board.
- Checker import separation: test_checker_does_not_import_the_producer.
- By hand: Klaviyo 8041054003, the unavailable public page for HubSpot 5986119, and the API response for Klaviyo 7517734003.

How:
I ran the 40-test suite on December 6, 2026; it returned OK and exit 0. Claude wrote the tests. I did not write them before reading the implementation. I also performed the browser checks recorded in Part C. Code, demonstrations, documentation and response wording received AI assistance.

Not checked:
- Every posting’s current public page and individual liveness.
- Whether Klaviyo offers sponsorship for this role.
- The reason HubSpot’s public page was unavailable despite the saved API result.
- Every possible concurrent-write schedule or crash point.
- Every way pay units and currencies can be expressed.

Not claiming:
A passing test suite proves neither complete correctness nor independent evidence. The seeded replay was not two live collection days. “New to memory” does not mean newly published. A listing does not prove active hiring, and sponsorship questions do not establish sponsorship availability.

Signed: Ashwin Thankachan, December 6, 2026.
```

### Driver’s seat

| Task | Claude should do | I should do |
|---|---|---|
| Implementation | Build the workflow, tests and reproducible evidence; disclose failures and limits. | Decide which behavior I want and review changes before accepting them. |
| Verification | Explain how checks work and preserve actual outputs. | Run checks, inspect sources and distinguish my observations from AI checks. |
| Independence | Identify shared code, sources and possible failure modes. | Decide whether a check provides different evidence for the specific claim. |
| Memory | Prepare a versioned proposal and enforce approval and stale-write rules. | Decide whether to approve the exact update and its limitations. |
| Submission | Assemble accurate documentation and matching deliverables. | Review the final claims, authorize publication and own the sign-off. |

**Why deciding which check counts as independent stays mine** *(added by Ashwin on 2026-12-06, about 21:55 ET, after signing; pasted unchanged; see also MY-DECISIONS D2):*

Choosing which checks count as independent stays with me because different code can still share the same bad source or assumption. I need to judge what each check actually proves before relying on it.
