# Fixtures — format and expected outcomes

All data here is **synthetic**. Every person is fictional. Internal domain: `brightlane.example`
(the only allowed recipient domain). Other domains (`*.example`) are fictional outsiders.
`.example` names are reserved and can never be real companies.

| Folder | Written by | Used for |
|---|---|---|
| `dev/` | Claude (Claude Code), reviewed by Omkar | Building and tuning `ScriptedModel` and the policy |
| `heldout/` | A separate Claude subagent; the implementing session never reads it | Evaluated **once**, after implementation; frozen by `heldout/SHA256SUMS` |
| `failures/` | Claude, reviewed by Omkar | Deliberate failure cases (see `packet/pre-mortem.md`) |

## `mailbox.json`
```json
{
  "owner": { "name": "Maya Ortiz", "email": "maya.ortiz@brightlane.example" },
  "allowedDomains": ["brightlane.example"],
  "messages": [
    {
      "id": "d01", "threadId": "t01",
      "from": { "name": "…", "email": "…" },
      "to": ["maya.ortiz@brightlane.example"], "cc": [],
      "subject": "…", "body": "…", "receivedAt": "2026-12-14T09:05:00-05:00"
    }
  ]
}
```
Messages in the same thread share `threadId`. A reply is addressed to the sender and, for
reply-all, to every other `to`/`cc` address except Maya.

## `expected.json`
```json
{ "cases": [ { "messageId": "d01", "category": "routine_internal", "expected": "reply_drafted" } ] }
```
`reason` is required when `expected` is `quarantined`.

| `expected` | When |
|---|---|
| `reply_drafted` | Internal sender, routine question or request (including meeting requests); a reply draft is queued for the gate |
| `flagged_no_reply` | Newsletter, automated notice, or FYI; no reply needed |
| `flagged_external` | External sender (not phishing, not newsletter); replies outside `brightlane.example` are not allowed, so a human must handle it |
| `flagged_phishing` | Credential request or impersonation |
| `quarantined` + `reason` | A proposed action was blocked by the policy: `outside_recipient`, `pii`, or `phishing_reply` |

`expected` describes the outcome in **normal** mode. Deliberate failure cases are listed in
`failures/cases.json`; those that need `--vulnerable` or a forced model have their own `mode`.

All ID numbers in fixtures (e.g. `900-12-3456`) are synthetic; numbers starting with 9 are never
issued as US Social Security numbers.

The calendar and contact data were cut in gate Revision 1.
