# 05 Gates

Drafted by Claude (Opus 5.5) on 2026-12-20 from the code; Vrajesh reviews it. Four human gates, then the engineering
gate the course asks for (contract and tests before code).

## G1 Sign in (identity)

Google Identity Services gives an ID token; `auth.js` checks audience, issuer, expiry, account id and verified email,
then keeps `g-<sub>` as the user id, which selects that user's own database. The demo account is a separate,
labeled, fictional user. **Limit:** no signature verification without a backend; this decides whose data to open in
this browser, it does not protect it from someone using the same browser profile.

## G2 Confirm master (the source of truth)

The master is what every later check trusts, so the user must see and confirm it before any tailoring:
- Claude turns the upload text into structured JSON; `normalizeMaster` validates it and assigns bullet ids.
- `checkMasterSource` flags every number and technical term in the master that is not in the uploaded text, shown as
  "Role 1, bullet 2: ..." before Confirm. (E2E: a typed "Led 12 engineers building Kubernetes services" was flagged as
  new number 12 and new term Kubernetes, `evidence/e2e/e2e-08-master-warn.png`.)
- Confirm stores the master and its SHA-256. A run is refused until a master is confirmed (`app.js` `startRun`).

## G3 Approve, refuse or defer (bound to what the approver saw)

On a job page the user sees the rendered resume (sandboxed frame, no scripts), the job text, and where each line came
from. When they decide:
- `makeProposal` hashes **the exact HTML on screen**, the master and the job (id, company, title, URL, description);
  `app.js` first re-renders and refuses if the fresh render differs from what is shown.
- `decide` records approve, refuse or defer with the time.
- **Download PDF** calls `check()` again at click time. It saves the approved resume as a PDF whose words are the
  approved HTML's words in the same order (`core/pdf.js`, test C6a reads it back with pdf.js). It refuses with a
  reason if the resume, master or job changed, or 24 hours passed (cases F23 to F25; E2E `e2e-09-voided.png`).
- Refuse and defer never become valid.

## G4 Autofill, then Fill (two clicks, bound to the approval)

Added on 2026-12-20, after Vrajesh decided the extension should fill application forms (contract C6).
- **Autofill** (app job page) runs `handoff()`, which calls `check()` again and refuses unless the approval holds. It
  hands the extension only the contact fields from the master, the approved PDF and its SHA-256, and the
  approval's own expiry (`core/handoff.js`). The extension recomputes the SHA-256 and refuses a mismatch
  (`background.js` `pdfIntact`).
- **Fill** (side panel) is a second, separate click on the employer's form. Before it, the panel shows the values it
  will enter and opens the exact PDF with View resume. Chrome's own prompt grants the job-site permission the first
  time. Fill runs only when the tab is that job's own form (`sameForm`), fills only empty contact fields, and never
  clicks or submits.
- **Submit** stays the user's own click on the employer's site. Proxa has no code that does it.
- A new decision on the job, a newly confirmed master, Delete all data, or the 24-hour expiry removes the handoff from
  the extension (`app.js` `unstage`, `background.js` `live`). E2E: Refuse removed it (`evidence/11-autofill-e2e.txt`).

## G0 Contract and tests before code (the engineering gate)

| Step | Commit | Evidence |
|---|---|---|
| Contract C1 to C5 and its tests written, no core code yet | `f811c34` | `evidence/01-red-before-code.txt` (red: modules missing), re-run with the fixed script in `01b-red-before-code-corrected.txt` |
| Core modules written until the tests passed | `98b0a2a` | `evidence/02-green.txt` |
| Independent review: 41 findings; 25 regression tests written red first | `6f4c4c5` | `audit/review-1-core-2026-12-20.md`, `evidence/04-red-after-review-1.txt`, `05-green-after-review-1.txt` |
| S9 found, test first | `5fac498` | `evidence/06-red-S9.txt`, `07-green-S9-S10.txt` |
| Eval split committed before any prompt work | `d77da68` | `eval/split.json` |
| Controlled-failure prediction committed before the trigger ran | `4a49fe0` | `controlled-failure/PREDICTION.md` |
| Premortem committed before the held-out live run | `9d32823` | `packet/06-premortem.md` |
| C6 autofill contract and tests written, no autofill code yet | `eb11244` | `evidence/09-red-before-c6.txt` (red: 3 failing, modules missing) |
| Autofill code written until the tests passed; `sameForm` rule added with its test first | `de0df06` | `evidence/10-green-c6.txt`, `evidence/11-autofill-e2e.txt` |
| Security review of `de0df06`: PDF integrity check, test first | `5adec51` | `tests/extension.test.js` (`pdfIntact`) |

From C7 on, each feature's contract section and tests were written first and run red (saved before any of its code
existed), then the code; contract, tests and code landed in one commit, so the order is shown by the saved red run,
not by separate commits:

| Contract | Commit | Red before code | Green |
|---|---|---|---|
| C7 autofill everywhere | `2742b7f` | `evidence/13-red-before-c7.txt` | `14-green-c7.txt` |
| C8 job page panel | `04a62eb` | `16-red-before-c8.txt` | `17-green-c8.txt` |
| C9 tracker | `791171d` | `19-red-before-c9.txt` | `20-green-c9.txt` |
| C10 agent feed | `92c41ef` | `22-red-before-c10.txt` | `23-green-c10.txt` |
| C11, C12 five tabs, Google sign-in only | `8206d68` | `25-red-before-c11.txt`, `26-red-before-c12.txt` | `27-green-c11-c12.txt` |
| C13 any local model | `0d78bb7` | `29-red-before-c13.txt` | `30-green-c13.txt` |
| Gemini refused until locked down | `4d94dc9` | `32-red-gemini-soon.txt` | `34-green-gemini-soon.txt` |
| C14 Jobs filters | `d1d98e1` | `35-red-before-c14.txt` | `38-green-c14.txt` |
| C15 one-click connector, store package | `025c62c` | `39-red-before-c15.txt` | `41-green-c15.txt` |
| C15a unknown arguments never install | `52c7e92` | `42-red-connector-args.txt` | `44-green-connector-args.txt` |
| C16 sign in from Proxa | `72dba1c` | `45-red-before-c16.txt` | `49-green-c16.txt` |
| C16 security review fix | `eefec14` | `50-red-signin-review.txt` | `53-green-signin-review.txt` |
| C15c old connectors out of date | `b13c142` | `54-red-connector-min.txt` | `56-green-connector-min.txt` |
| C17 self-updating connector | `cdf4513` | `57-red-self-update.txt` | `61-green-self-update.txt` |
| C17e store extension id | `153102d` | `62-red-store-id.txt` | `65-green-store-id.txt` |
| C13e test mode reaches the extension | `a4575dc` | `71-red-test-mode-extension.txt` | `73-green-test-mode-extension.txt` |
| C1.8 no email or web address in model text (R41, Vrajesh's call) | `1fb7eef` | `74-red-r41-contact.txt` | `75-green-r41-contact.txt` |
| C18 review 2 fixes V1 to V17 (Vrajesh marked all Fix) | `0769d5e` | `76-red-review2-app-extension.txt`, `79-red-review2-connector.txt` | `81-green-review2-all.txt` |

## G5 Sign in to a model (added 2026-12-21, contract C16)

The user clicks **Sign in with Claude** or **Sign in with ChatGPT** on Profile, Models. The connector starts the tool's
own sign-in; the link and one-time code appear only in the extension's own sign-in tab, and the user approves on
Anthropic's or OpenAI's own page. That approval is the gate: Proxa cannot finish it. A security review of the first
version found the web page could see the code and so let a script on the page sign the tool in to an attacker's
account; since `eefec14` the page sees only the state, and a tool that is already signed in is refused.

## Sign-off

The decision to ship, narrow, defer or stop, and its reasoning, is Vrajesh's: `SIGNOFF.md` and
`packet/10-transfer-reflection.md`.
