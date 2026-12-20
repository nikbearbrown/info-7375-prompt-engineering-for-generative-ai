Prepared by Claude Code on Dec 17, 2026 from the course prompt and the repository records, and
checked against the files on Dec 19, 2026. "Who is affected", "What success looks like" and the
decision on the last list are Deepak's words, Dec 18, 2026 (tracker rev 578).

# Brief

INFO 7375 final project packet, document 1 of 10. Describes branch `final/info7375`.

## The need

From `README.md`, "What it is": "Talking Tactile turns a printed STEM figure into a raised sheet that
talks. It is for teachers and transcribers who make tactile graphics, and for the blind students
who learn from them."

## Owner

Deepak Kumaran T S.

## Who is affected

- Teachers and transcribers who prepare and review tactile sheets.
- Blind and low-vision students who use the sheets.
- Sighted helpers who assist with initial phone and sheet alignment.

## What success looks like

A teacher can upload a tactile worksheet, review the generated result, inspect the relevant parts, and explicitly approve it before publication. The system should make the approval process understandable and prevent stale or unchecked work from being treated as approved.

A student should be able to touch a labeled area and hear the correct spoken label. When asking a question, the student should receive an answer grounded in the figure or a teacher-written description. If the figure does not contain the answer, the system should clearly say so rather than inventing information.

The intended timing targets should be measured against the documented budgets. In particular, the under-two-second question target has not yet been demonstrated and should not be presented as achieved.

## Personas (fictional)

Both people below are fictional. They stand for the two roles in `CLAUDE.md` ("Two users");
no real person was interviewed or tested, and the system has not been tested with blind
students or teachers (`README.md`, Limitations).

- **Ms. Ana Torres (fictional), a teacher of students with visual impairments.** She uploads a
  textbook figure, reviews the parts the system found, checks each part, and prints the sheet
  (Author mode).
- **Leo (fictional), a blind student in grade 7.** He explores the printed sheet by touch with a
  phone in a stand above it, hears part names, and asks questions out loud (Explore mode, no
  screen).

## Not for

From Deepak's working prompt to Claude Code of Dec 17, 2026 (recorded verbatim in the tracker on
Dec 19, rev 665), not from the course's assignment text (review finding F22):

- Replacing a certified braille transcriber.
- Unsupervised student use of unchecked sheets.
- Medical or exam-critical use without teacher review.

## What would make it inappropriate

Drafted from the records by Claude Code. Deepak kept all five (Dec 18, 2026, rev 578): "These
are limitations, not claims that the system has solved those conditions."

- A sheet whose parts no teacher has checked as they are now. Unchecked parts are not touchable
  (`packet/gates.md`), but the subject label and line labels are spoken without approval
  (`packet/action-surface-map.md`, "Must never").
- A task where a few millimeters of touch error matter: on the demo iPhone the mean fingertip
  error was 7.93 mm, p95 25.77 mm, against a 4 mm goal (`eval/gate-b/RESULTS.md`).
- A setting where the phone or the sheet moves after the corners are set: a shift that keeps
  the finger on the page is not detected and gives wrong labels (`docs/EDGE_CASES.md` X6).
- A question that needs an answer in under 2 seconds: release to first spoken word was 5.0 s at
  p50 on a Mac (`eval/qa/VOICE.md`).
- A language other than English: voice was tested on synthetic English clips only
  (`eval/qa/VOICE.md`).
