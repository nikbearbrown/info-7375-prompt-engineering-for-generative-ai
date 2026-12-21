# Audit predictions, before the review

Date: 2026-12-17. Written by Rithika before the independent read-only audit of ARL Scout was run.

## My audit predictions (Rithika, before the review)

I expect the reviewer to find a boundary case in v2's corroboration logic that the tests miss, such as two entries from the same retriever counting toward the two-retriever requirement or a result ranked 11th counting toward the top 10. I also expect the reviewer to flag wording that treats a citation missing from the sparse qrels as proof that the passage was irrelevant. For the gate, I expect the checks for stale approvals and writes outside the run folder to hold. For the untrusted-content scanner, I expect the reviewer to independently identify the known limitation that an instruction can slip through if it avoids the phrases the scanner checks.
