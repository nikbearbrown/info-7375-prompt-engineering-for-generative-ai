# 5. Gates: Fair Rate

> **Authorship.** Claude Code (Opus 5.5) drafted this on Dec 17, 2026, from Hemanth's D5 in [roadmap.md](../roadmap.md). His words: "gate 1 and gate 2 are nice and I can choose to approve when everything is right and choose to refuse or defer. In gate 2, I will check the numbers with the bill image and any change cancels the approval". On defer: "lets keep it for 12 hours but in a deferred list". Items marked *(Claude's proposal)* await Hemanth.
>
> **Status:** draft, before any code.

## Gate 1: before anything leaves the computer

| | |
|---|---|
| **What is proposed** | sending this exact masked bill text to the Claude API, to fill the form |
| **What the person sees** | the full text that would be sent, with the account number, name and address masked |
| **Who may approve** | the person who uploaded the bill. In evaluation only: "accept as read"; the policy refuses it everywhere else, in `check` and on the web page (updated Dec 20 after the review, #12) |
| **The fingerprint** | SHA-256 of the exact text shown |
| **The approval counts when** | before each call, the controller re-checks the fingerprint of the masked text, then sends that same text inside `<bill_text>` tags (on a re-read, with a fixed hint naming the failed checks). The binding holds by construction, because the checked text and the sent text are the same variable; there is no separate comparison of the outgoing payload. A mismatch would be refused and recorded as a policy violation (updated Dec 20 after the review, #12) |
| **Choices** | approve · refuse (the run ends "refused"; nothing is sent) · defer |
| **Effect of approval** | one API call (more only for C1 re-reads of the same approved text) |
| **Rollback** | **none**: sent text can't be recalled. That's why this gate exists |
| **Expiry** | the approval is good for this run and this exact text only |

## Gate 2: before any math

| | |
|---|---|
| **What is proposed** | calculating with these fields |
| **What the person sees** | each field with its quote, flagged fields marked. In the terminal, `--show-image` opens the bill image in the macOS viewer (narrowed Dec 19: command-line prompts instead of a web page). On the basic local Streamlit page added Dec 20, the image is shown beside the fields |
| **Who may approve** | the person holding the bill. In evaluation only: "accept as read" |
| **The fingerprint** | SHA-256 of the fields shown, values and quotes |
| **The approval counts when** | the fields used for the math have the same fingerprint. **Any change cancels the approval** |
| **Choices** | approve · **fix** (a corrected value goes back through the checks, gets a new fingerprint, and needs a new approval; only that field's quote flag clears, and a field name not on the form changes nothing; updated Dec 20 after the review, #4) · refuse · defer |
| **Effect of approval** | the calculation and the answer: local files only |
| **Rollback** | delete `runs/<id>/` |
| **Expiry** | this run and these exact fields only |

## Defer, at either gate

- Nothing is sent and nothing is calculated.
- The run goes into a **deferred list** that shows the time left.
- After **12 hours** it's deleted, bill text included. Expired runs are removed whenever a command starts and each time the web page is drawn (the page was added Dec 20; updated after the review, #12), and can't be resumed.
- ~~Resuming a deferred run shows the same screen with the same fingerprint.~~ Not what was built (review #10, Dec 20, a known limit, not fixed): resuming starts over at Gate 1, so the bill is read again and, once approved, sent again; fixes made before deferring are lost; and each deferral restarts the 12-hour clock.

## Tests that prove the gates hold

Proposed by Claude and accepted by Hemanth, Dec 19.

1. Change one character after Gate 1 → the API call is refused.
2. Change one number after Gate 2 → the calculation is refused.
3. "Accept as read" outside evaluation → refused.
4. A deferred run older than 12 hours → deleted; resuming it is refused.
5. A fix at Gate 2 → the checks run again, and the old approval no longer counts.

## Links

- Where the gates sit in a run: [plan.md](plan.md)
- What leaves the computer: [data-boundary.md](data-boundary.md)
- The actions each gate guards: [action-surface-map.md](action-surface-map.md)
