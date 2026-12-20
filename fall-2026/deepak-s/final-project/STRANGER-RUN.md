# STRANGER-RUN

No stranger run happened. No one else was available (tracker rev 538, Deepak: "No one
available. No participant has been identified, and no consent to be named has been
obtained."). In its place Deepak planned a self-test on Dec 17, 2026 (rev 540: "Self-test:
I'll run it by hand on Dec 19, following only the README. You also run a shell version from a
fresh clone as a second record. STRANGER-RUN.md names me as the runner and says "self-test,
not a stranger run; I built the project"."). He did not run it (record 1 below, rev 654), so
this file does not name him as a runner. Record 2 is the shell version, run by Claude Code.

A self-test by the author can show that the README's commands work on a fresh clone. It cannot
show that a newcomer can follow the README.

## Record 1: Deepak's hand self-test

Record 1 not done by Deepak. Asked on Dec 19, 2026, "Did you run STRANGER-RUN.md record 1
yourself?", he answered "No" (tracker rev 654). This record holds no observations.

## Record 2: shell run by Claude Code from a fresh clone. Not a stranger run, and not by Deepak.

Run on Dec 19, 2026, 14:43 to 15:03 EST, by Claude Code in a shell on Deepak's Mac (macOS 26.6.2,
arm64), following only the README at `4dc30bb`. Raw output:
`packet/evidence/raw/2026-12-19-4dc30bb-record2/`.

What this run is not: not a stranger, not a clean machine and not a person at a screen. uv's and
npm's caches, Homebrew's Python 3.11, liblouis, Node 24 and Google Chrome were already on this
Mac, so `make install` took 6 s. The browser steps were driven by a script in headless Chrome
that found buttons by the texts the README names (`walk.py` and `probe.py` in the raw folder; `probe.py` once opened the confirmation of "Mark all parts checked" to read its button); no one looked at
the page or heard it speak.

### Steps

| # | README step | What happened | Result |
|---|---|---|---|
| 1 | `git clone https://github.com/DeepakKTS/talking-tactile.git` | Cloned with `-b final/info7375` into `/tmp/tt-record2` instead: the README clones `main`, which did not hold the work then (main was merged later on Dec 19, 2026, and tagged `info7375-final`). HEAD `4dc30bb`. 2 s | as planned, not a README fix |
| 2 | `make install` | `uv sync` (57 packages), `npm ci` (242 packages). npm printed "11 vulnerabilities (10 moderate, 1 critical)", as the README says, and a warning that `fsevents@2.3.3` has install scripts. 6 s | pass |
| 3 | `make final-verify` | 11 min 24 s, exit 2. Passed: `make check` (862 API tests, 405 web tests, lint and types), `make eval`, `make heldout`, the four e2e scripts. Failed: the course packet validator ("data-boundary: missing", "audit-note: missing", "transfer-reflection: missing"), the draft guard (`packet/pre-mortem.md` and `packet/evidence.md` still say "DRAFT, not final") and the link checker (8 links into those three files) | fail, expected at `4dc30bb`: those documents wait on Deepak's answers. Not a README fault |
| 4 | `make controlled-failure` | 6 of 6 steps as expected; 0 outbound attempts; the ledger 1,053 lines, the same sha256 before and after. 31 s | pass |
| 5 | `MOCK_META=1 make dev` | The API answered at 14:56:41, 21 s after the start; the web server answered too | pass |
| 6 | Mock steps 1 to 4, after step 3 | Step 1 showed "You uploaded this figure before." with every part checked and the aortic arch already merged; there was no "Mark all parts checked" button. `make eval` inside `make final-verify` had run `make demo-sheets` during its `make eval` step (14:47:57 to 14:49:57, from the start time and step times in `02-final-verify.txt`), so the heart and the brain were already published in `data/` | gap 1 |
| 7 | Step 4, Explore | Explore said the title and summary ("Labeled cross-section of the human heart. ..."). With no camera, the page had no box to type a question (the walk: "text boxes on the page: 0", `05-walk-author-after-final-verify.txt`); what Explore says then, "The camera did not start. Allow the camera and press Start again." (`ExplorePage.tsx:337`), is the code's text, not captured in this run: the Ask box appears only once the camera starts (`apps/web/src/explore/ExplorePage.tsx:333-338`, `:540-545`). Rerun with Chrome's fake camera, as a laptop camera the reader allows | gap 2 |
| 8 | A typed question on that path | "What does the left ventricle do?" got a recorded answer, "The left ventricle pumps blood out to the whole body through the aortic arch.", not "Questions are not working right now" as the README said, because of step 6 | part of gap 1 |
| 9 | Mock steps 1 to 4 from an empty `data/` | Servers stopped, `data/` moved aside, servers started again. The first try stopped at the confirmation: the script looked for a button named "Confirm", so it pressed "Publish for students" with nothing checked, and no "Open version 1 in Explore" appeared within 60 s. The button reads "Yes, mark all 14 checked"; the README's "confirm" is enough for a person. Script fixed, `data/` moved aside again, servers restarted. "Ready for review." after 23.4 s; "Needs you" named the septum; the aortic arch proposal was there; "Mark all parts checked", then "Yes, mark all 14 checked", then "Publish for students" and "Open version 1 in Explore". Explore said the title and summary. A typed question got "Questions are not working right now. Labels still work." | pass, as the README says |
| 10 | `make demo-sheets` after steps 1 to 4 | Servers stopped first. It printed "Not made: heart already has other edits in this data folder, so it cannot become the eval's sheet here. Run this on a fresh clone, or move data/ aside first." and published only the brain; exit 0. 13.5 s | gap 3 |
| 11 | A question on a demo sheet | Servers started again; on the brain's printed Explore link, "What is this picture?" got its recorded answer: "This is the left side of the human brain. You can touch the frontal lobe and the parietal lobe and the temporal lobe and the occipital lobe and the cerebellum and brainstem." | pass |

Not run: the live path (`make preflight`, `make demo-live`, a phone), the print, touch on a
printed sheet, and any run on Linux or Windows.

### Where it got stuck

Three places, all in "Try it in mock mode": the state `make final-verify` leaves in `data/`
(steps 6 and 8), the Ask box that needs a camera (step 7), and `make demo-sheets` after the
steps (step 10).

### What changed

- `f9a6a59` "final: README says a typed question needs the camera to start" (gap 2).
- `f1383e6` "final: README says what data/ holds after make final-verify" (gap 1).
- `c4edc6d` "final: README says to move data/ aside before make demo-sheets after the steps"
  (gap 3).

The fixed README was not walked again from a new clone. Its two instructions were each seen to
work in this run: moving `data/` aside gave the README's path (step 9), and `make demo-sheets`
on a fresh `data/` published both sheets inside `make final-verify` (step 3).
