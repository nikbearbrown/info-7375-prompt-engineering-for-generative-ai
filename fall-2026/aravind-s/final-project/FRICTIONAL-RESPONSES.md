# Frictional audit: what I did about it

**Klaxon: an AI on-call engineer for a payments system.** INFO 7375 final project, Aravind Sundaravadivelu, fall 2026.

Written 2026-12-18, with the final run added 2026-12-19, from the audit's reports, which are kept outside this repository. Times are UTC.

- **The audit:** the course's Frictional tool, version 0.2.0, at its commit `ad1df6f`: `./frictional audit <this folder> --out <a new folder>`, in student mode. It is static: it read this folder and its git history and ran none of the code.
- **First run:** 2026-12-18 01:51:52, on this folder at the freeze commit, `9f796c54`. It gave five next steps, all P2 (clarity and traceability), and none at P0 or P1.
- **Recheck:** 2026-12-18 02:05:14, on this folder with the changes below, before they were committed. Three of the five next steps were gone. The two left were the Attempts row and the contributions row below.
- **Second recheck:** 2026-12-18 02:54:18, after my two Expected lines, before they were committed. One next step was left: the contributions row below.
- **Final run:** 2026-12-19 22:56:36, on this folder at `8e731ea6`, after my last changes and before the push. It saw 2,239 files and gave one next step, the same as the second recheck: the contributions row below. The commit after it changes only this file and [checks/](checks/README.md).

| Next step, in the audit's words | Response | What I did and why | Evidence, and the recheck |
|---|---|---|---|
| "Add a LICENSE file at the top of the project" (`LICENSE`) | Fixed and rechecked | The packet was already MIT, at my call of 2026-12-12 ([README.md](README.md), section 8), but only `klaxon/` held the file. The top of this folder now holds the same text and copyright line. | [LICENSE](LICENSE); the recheck finds a root LICENSE |
| "Fill in 'Attempts' in the 2 entries that leave it blank" ([FRICTIONAL.md](FRICTIONAL.md), the entries for Oct 14 and for Nov 28 to Dec 4) | Fixed and rechecked | Both were added on 2026-12-12 as extra entries, with what happened and what I decided, but not what I expected. On 2026-12-18 I added what I expected, in my words, and each entry's date line says so. | the two entries in [FRICTIONAL.md](FRICTIONAL.md); the second recheck: Attempts 22/22 |
| "Fill in 'Human and AI contributions' in the 22 entries that leave it blank" ([FRICTIONAL.md](FRICTIONAL.md)) | Kept as one section | What I accepted, changed or rejected is in one section at the end of the log, for the whole project, written on 2026-12-16. The tool reads a label inside each entry, so it does not count that section. | [FRICTIONAL.md](FRICTIONAL.md), "What I accepted, changed, or rejected from Claude"; the recheck and the final run: 0/22, unchanged |
| "Fill in 'Traceable process' in the 22 entries that leave it blank" ([FRICTIONAL.md](FRICTIONAL.md)) | Fixed and rechecked | Every entry already linked its records, but its date had no year, so the tool could not read it. The 22 entries now open with their dates in full and when they were written: the entries for Oct 9 to Dec 11 are marked retrospective, written 2026-12-12, and those for Dec 13 to 15 are marked retrospective too, each with the day it was written. Adding the date lines changed none of the entries' words. | the date lines in [FRICTIONAL.md](FRICTIONAL.md); the recheck: 22 entries, all 22 dated, 21 marked retrospective; Traceable process 22/22 |
| "Give the README an Install section and a Usage (or Run) section with the exact commands" ([README.md](README.md)) | Fixed and rechecked | The commands were in section 4, under one heading. They now sit under Install, Test and Run, in the same order. | [README.md](README.md), section 4; the recheck lists install, usage and test, each with a command under it |
