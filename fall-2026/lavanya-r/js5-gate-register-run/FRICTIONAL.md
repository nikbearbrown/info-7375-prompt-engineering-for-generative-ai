# FRICTIONAL — Job-Search Agent 5

**Author:** Lavanya R. Each entry: what happened, what I checked, changed or learned, and its commit, test or log.

## Entries

1. My first APPROVAL.md draft used sources the agent didn’t read, included my real visa status, and changed the prediction timing. I kept Claude’s outline but replaced those details with the six allowed sources, fictional Priya, and a prediction written before the code; whether the code fully enforces those rules remains to be checked. *(APPROVAL.md, commit `7f3c8d3`)*
2. I wrote that postings would be redacted without checking whether the code did that. I found no redaction code and had checked only email addresses, so I changed the register to say the rule isn’t enforced yet and rejected the claim that the agent already redacts postings; implementing it remains unresolved. *(REGISTER.md, commit `46734a4`)*
3. I predicted 6 of 10 would be skipped, but the filter skipped 3 and the gate skipped 5; the closed posting fooled both, while the made-up Junior Full-Stack posting was caught. I accepted that the gate caught two more, but I don’t consider 50% reliable; the closed-posting miss still needs an independent live-status check. *(eval set `94ae3bb`, results `581b8d7`, `out/eval/results.md`, `eval/READING.md`)*
4. I compared the saved OpenAI posting with the live one and found that the live page said hybrid, listed San Francisco or Mountain View, and described a founding role for an experienced engineer; the saved copy’s “We will sponsor” line wasn’t on the live page. I accepted “ask someone else” for the sponsorship mismatch, but changed my overall decision to no because the role missed the location and new-grad criteria; the gate still needs to keep those reasons distinct. *(CONTROLLED-FAILURE.md §3–4, commits `94464a9`, `dc0197d`, `0da6363`)*

## Accepted, modified, rejected from Claude

I used Claude’s drafts as a starting point, but rewrote them when they overstated what the code did, especially about redaction and recovery. I accepted the reviewer’s specific code-level findings and changed my decision from narrow to defer. *(review: `ec1fc69`; decision: `packet/transfer-reflection.md`)*

## Unresolved

The agent still needs reliable location, sponsorship, approval, live-posting, and per-posting refusal checks. The raw-posting privacy issue also remains, and the reviewer could not check live pages or some network behavior.
