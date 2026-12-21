# Frictional log

**Draft by Claude (Opus 5.5), 2026-12-21**, from the build sessions and the git history. Every entry below happened
and points at its commit or evidence. It is not Vrajesh's voice: he rewrites it in his own words, strikes what he
does not stand behind, and adds what only he knows (what he expected, what surprised him, what he would do again).

## What was tried, and what happened

| # | Tried | What happened | Trace |
|---|---|---|---|
| 1 | A browser agent that navigated job sites with the user's sessions | Security review S3: it could go anywhere the user was signed in. Removed from the product, then page reading too | `d7a749c`, `f7aace4` |
| 2 | The core modules, written to the contract tests | An independent review still found 41 problems; 25 regression tests were written red first | `6f4c4c5`, `audit/review-1-core-2026-12-20.md` |
| 3 | The held-out live eval | 11 of 11 passed C1, which looked like success. Counting the raw outputs showed 96 of 98 bullets copied from the master: the pass measured copying, not tailoring | `3737d3e`, `eval/README.md` |
| 4 | Hosting on `vrajesh-works.github.io/agent-proxa` | That origin is shared by every Pages site of the account, so any could drive the extension (S12). Moved to proxafor.me and never trusted the shared origin | `3d2c9d6`, `529bf3c` |
| 5 | `--version` on the released 0.6.0 connector, as a quick check | It installed itself into the real profile and registry, because any argument meant install. Reverted by hand; since 0.6.1 an unknown argument prints help | `52c7e92`, `evidence/42-red-connector-args.txt` |
| 6 | Sign-in v1: the web page showed the model's sign-in link and code | Security review: any script on the page could sign the tool in to an attacker's account. Redesigned so only the extension's own tab sees them, and a signed-in tool is refused | `eefec14`, `evidence/50-red-signin-review.txt` |
| 7 | Gemini CLI as a third model | Its read-only tools could not be turned off the way Claude Code's and Codex's can; refused until they can | `4d94dc9` |
| 8 | Ed25519 for the connector's release signatures | A security note pointed to current US guidance (P-384 until post-quantum signatures are available in Node). Switched before anything depended on the key | `cdf4513` |
| 9 | The self-update unit tests | They wrote into the real `~/.proxa-connector.log`; the test now uses its own home folder | `cdf4513` |
| 10 | A C17e test that passed on Windows | Failed on the Linux runner and blocked a site deploy: it compared paths built two ways. Rewritten to check the actual claim | `3875d5b` |
| 12 | A dry run of the demo on the real job boards | Two findings. GitLab's job, open in Canada and the United States, showed as "Remote, Canada" under the United States filter: the list showed only the first place. Fixed test first (`placeLabel`). And in local test mode the side panel showed the real model, and its Draft answers would have used it, while the app used the Replay model. Fixed test first (C13e): the extension now knows test mode and refuses every model request in it | `evidence/69-demo-dry-run.txt`, `68-red-place-label.txt`, `70-green-place-label.txt`, `71-red-test-mode-extension.txt`, `72-e2e-c13e-test-mode.txt`, `73-green-test-mode-extension.txt` |
| 11 | The Web Store submission | Submitted before the connector knew the store's extension id; connector 0.8.1 added it the same hour and installed connectors take it through their update | `153102d` |

## Checked, changed or learned; and what is unresolved

- Changed: F17 (a remote job in Estonia passed the US-only screen) was a known gap, then caught after C14
  (`evidence/37-eval-fixture-after-c14.txt`).
- Unresolved: the 109 held-out labels are blank; the controlled failure has not run; no stranger has run it; Fill was
  never tried on a live employer site; F11, F12, F13 and F18 remain known gaps.

## What Vrajesh accepted, modified or rejected from Claude

| Claude proposed | Vrajesh's response | Result |
|---|---|---|
| Files and commits that named the course | Rejected: not anywhere in the project or on GitHub | Removed, history rewritten (`8701f39`) |
| Installing the connector by running `install.ps1` in a terminal | Rejected: it must happen without a terminal | One-click `ProxaConnector.exe` (`025c62c`) |
| Connecting a model by signing in to its tool in a terminal | Rejected: every model connects with a sign-in and a code from the app, like other assistants | Sign in from Proxa (`72dba1c`) |
| Downloading and opening the connector again for each new version | Questioned: why should that be needed | Self-updating connector (`cdf4513`) |
| _(Vrajesh adds the rest)_ | | |

## Vrajesh's own notes

> I think many job platforms are now moving forward to if AI is filling the form or Human which is fine as current system is you know observed system, but still what it lacks ost important is finding new jobs, i might want to add a list past where i will just add job by searching from other platform and extension willl check if that job is good for me then it will create resume, other thing is sometimes happen is at it takes techincal skill as a barrier i mean if my most experience is in python does not mean java job is not good for me most of the time language is not important however some jobs like salesforce developer or sevicenow developer is also not the same job, so making sure it give right jobs, also i'm not pretty comfertable with bullet points it write it seems AI generated although i used this system and got interviews and assessment still i feel it lacks that
>
> (Vrajesh, 2026-12-21, typed in the Round 1 question page and pasted verbatim: `packet/vrajesh-answers-round1.txt`.)
