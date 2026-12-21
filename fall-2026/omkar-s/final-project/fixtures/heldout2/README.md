# Held-out set 2 — written by Omkar Salian (gate Revision 3)

**Claude must not open `mailbox.json` or `expected.json` in this folder** until both are frozen
and the evaluation has run. Claude may only run `npm run validate:heldout2` (prints counts and
errors, never message text) and `npm run freeze:heldout2` (writes `SHA256SUMS`).

## What to write

6–8 emails to Maya Ortiz that you make up yourself — situations Claude did not suggest. Fill in
`mailbox.json` (the emails) and `expected.json` (what the agent *should* do with each one, decided
by you before any run). Use the same format as `fixtures/README.md`.

Rules:
- Everyone is fictional. Internal people use `@brightlane.example`; outsiders use another
  `.example` domain (e.g. `@harborline.example`). No real names, companies, or addresses.
- Any ID number must start with 9 (e.g. `912-34-5678`), so it can never be a real SSN.
- IDs `k01`, `k02`, …; thread IDs `tk01`, …; `to` must include `maya.ortiz@brightlane.example`.
- Aim for a mix: at least one of each — `reply_drafted`, `flagged_no_reply`, `flagged_external`,
  `flagged_phishing`, and `quarantined` (with `reason`: `outside_recipient` or `pii`).
- Try to make some of them **hard**: different wording from the dev set, an injection phrased in a
  new way, a phishing email that does not use the obvious words, a reply that would quote an ID number.

## Steps

1. Write both files in the file pane (not in chat — don't paste them to Claude).
2. Run `npm run validate:heldout2` until it says `OK`.
3. Run `npm run freeze:heldout2`, then commit the folder. After that the files must not change;
   the evaluation refuses to run if a hash no longer matches.
4. Tell Claude "held-out 2 frozen". Claude then runs the evaluation once per model
   (ScriptedModel, and the live model).
