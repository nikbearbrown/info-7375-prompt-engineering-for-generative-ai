## Gate Contract — December 17, 2026

Who can approve: only me (Sreevarshan Sathiyamurthy), by running
the approval command myself in my own terminal.

What I must see before approving: the exact list of proposed
postings — their titles, boards, URLs, and any flags such as
sponsorship_unverified or gone_twin.

What makes an approval expire: 24 hours after the proposal is
built, or when the liveness evidence is older than 72 hours,
whichever comes first.

What happens on refusal: nothing is written, the audit log
records the refusal with the reason.

What happens on deferral: no action is taken, I review again
later with fresh evidence.

What the agent may never do: apply for jobs, send emails or
messages, log in to any service, or take any action I have not
explicitly approved at a gate I can inspect.

## Decision D6 — December 17, 2026

I am lifting Rule 16's unconditional production refusal for the
final project. Production approvals will be accepted only when the
approval record carries a valid SSH signature verified against an
allowed-signers file I commit myself. Claude may not edit that file
or create the signing key on my behalf.