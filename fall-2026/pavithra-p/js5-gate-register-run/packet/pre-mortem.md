# pre-mortem

Pavithra Prasad · INFO 7375 · JS5 · packet written 2026-12-13

JS4's premortem was about the shared memory: [Premortem: the shared memory](https://github.com/nikbearbrown/info-7375-prompt-engineering-for-generative-ai/blob/f7b22a6/fall-2026/pavithra-p/js4-plan-evidence-memory/PREMORTEM.md).

JS5's, written in my own words and committed alone (PREDICTIONS.md section 2, commit 9b1993f6), 11 minutes before the first JS5 code ran; git cannot show which was drafted first: "I expect C1 to trust the replayed Pinterest data because the posting appears in the supplied list. However, the independent live check should detect that the job is no longer available and prevent release. Without this check, a valid fingerprint and approval could allow outdated information through."

What an approval that should not have counted would look like (PREDICTIONS.md section 3): "Rohan receives a job recommendation that is no longer actionable, despite passing the approval gate."

What happened: the failure was triggered on purpose with a Spotify posting whose URL already answered 404 (amendment A1 explains why not the Pinterest one), C1 said supported, I approved it on purpose, and the independent check found it closed, so release was blocked. "Closed" is narrower than it sounds: Spotify's whole board was empty that day (FAILURE.md section 5). The eight-item casebook is [FAILURE.md](../FAILURE.md).
