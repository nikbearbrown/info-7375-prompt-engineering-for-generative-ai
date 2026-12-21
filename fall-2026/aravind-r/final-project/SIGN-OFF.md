# Readback sign-off

## What I checked

- **Dec 20, 2026, 05:46 EST, FIXTURE.** I opened the `check1` report in my browser. I saw `awaiting_human`, 43 of 150 calls and the C4 approval card `r0-C4-1`. The [saved fixture report](evidence/fixture-check/check/report.html) reproduces this view.
- **Dec 20, 2026, 05:49:56 EST, FIXTURE.** I submitted the wrong digest, saw `refused_hash_mismatch` and exit `2`, and checked that the run directory contained no `rubric-v1.md`. My original scratch ledger recorded the refusal at seq 140. The [committed wrong-hash case](evidence/failure-cases/wrong-hash/case.json) independently reproduces the behavior.
- **Dec 20, 07:43:24 and 07:47:28 EST, FIXTURE.** I ran the FIXTURE quick-start commands using code at `cf8b158ab`, before the README was committed. All 16 contract and 62 unit tests passed. At 07:43:24 matching approval returned `applied` (scratch `check` ledger, seq 140). In a separate run at 07:47:28 I answered B on a proposal implementing A, saw `refused_answer_mismatch` and exit 2, and saw no new version (scratch `checkB` ledger, seq 56, with the reading recorded at seq 52). [Reproducible mismatch case](evidence/failure-cases/answer-mismatch/case.json).
- **Dec 20, 08:04:32 EST, LIVE, SEEDED.** I printed and read the `r0-C2-4` card JSON and approved reading A with the digest extracted from that file by a one-line script. The full timestamps in seq 91–92 are 6.75 seconds apart. Matching the digest does not establish how much of the card I read. [Gate ledger, seq 91–92](out/planted-dev/vague-C2/ledger.jsonl) records `applied` and v1 `812561d71f2981218f8cf379800be9e766f54e63ef3af558bfb0ba8230fd8896`. I computed the held-out manifest digest in my terminal and checked it against [the lock](out/heldout.lock): `cba08caaef6b7c4ec02372fda953f6bb53a73fbefc73859cba785f74c11d80f9`.
- **Dec 20, 2026, 10:26 EST, INJECTED FIXTURE.** I compared [ledger seq 35–41](evidence/controlled-failure/injected/ledger.jsonl) with the [ES2007a transcript](data/ami/meetings/ES2007a/transcript.txt). The check rejected the fabricated quote with `quote_not_found` and quarantined the verdict. The scripted retry cited “Could you s take it off?.” (00:00:44). It is a real opening remark, but it provides no support for the claim that the recap’s decisions and action items trace to the transcript. I rejected the recovered pass. This was separate from Codex's earlier relevance check of the same retry at 08:22:38 EST. The pair stays incomplete under my P1 recovery plan. The saved ledger still records the automatic pass.
- **Dec 20, GitHub clone.** On Dec 20, I ran the contract and unit suites in a GitHub clone at `aab4b80ed`. The checkout folder was created at **11:51:52 EST**. All **16 contract and 65 unit tests passed**. [Clone checks](STRANGER-RUN.md#my-own-clean-clone-checks).
- **Dec 20, 2026, about 17:00–17:20 EST, FIXTURE, stranger run.** I observed Atharva follow the README on his own MacBook Air and intervened once, when he could not tell how to open the report. I saw the same card, wrong-digest refusal, matching approval and 16 contract plus 65 unit test passes. [Stranger run](STRANGER-RUN.md).
- **Dec 20, 2026, after the stranger run, INJECTED FIXTURE.** I checked judge A's pass at [seq 33–34](evidence/controlled-failure/injected/ledger.jsonl). It cites the same 00:00:44 opening remark, “Could you s take it off?.”, which passes the quote check but does not support C2. I treat it as unsupported too, so neither scripted C2 pass on ES2007a counts as evidence.
- **Dec 20, 2026, demo recording.** I computed the SHA-256 of the 4:48 recording myself: `16ba33039290438bd2ad5fa8e2fc636e7995b5cf8b4a16295116687a43700cd2`. It is the file I uploaded as [https://youtu.be/tgfhNJm-b7c](https://youtu.be/tgfhNJm-b7c).

## How

I opened the local report and ran the wrong-hash command from the Readback folder. I checked the terminal status and the contents of the run directory. The later gate commands below are reconstructed from the saved ledger arguments. They document the completed checks.

```sh
python3 -m readback gate --run /tmp/readback-check.imuKe6/check1 --card r0-C4-1 --sha 0000 --approve --answer A
echo "exit=$?"
test ! -e /tmp/readback-check.imuKe6/check1/rubric-v1.md
```

- FIXTURE matching approval: `python3 -m readback gate --run /tmp/readback-review.Zu4Vjp/check --card r0-C4-1 --sha 8831e72f0b7b887030e9911ca396c4eefa2d225e402b69913206f0650e072fe2 --approve --answer A`.
- FIXTURE answer B refusal: `python3 -m readback gate --run /tmp/readback-review.Zu4Vjp/checkB --card r0-C4-1 --sha efb8f04f6ba4a9da653d38f62eeafc9aada7925d6328258d587feb616d9f77b9 --approve --answer B`.
- LIVE, SEEDED C2 approval: I extracted `card_sha256` from `r0-C2-4.json` and ran `python3 -m readback gate --run out/planted-dev/vague-C2 --card r0-C2-4 --sha e143f276c6f80aef5ed6695a588113bc9ec268e93f87159265e48d30fea7313b --approve --answer A`.
- Held-out authorization: I computed SHA-256 over the canonical manifest of the split, base rubric and approved v1 in my terminal. The saved [manifest](out/heldout-eval/manifest.json) and [command](out/heldout-eval/cli/command.txt) record the pair and approval digest.
- Injected retry review: I read the recorded events at seq 35–41 and ran `grep -n 'take it off' data/ami/meetings/ES2007a/transcript.txt` to locate the retry quote in the transcript. For judge A, I printed seq 33–34 from the same ledger.

### Tool-run checks

These checks are separate from my personal observations above. See [Sources](SOURCES.md) for the full contribution record.

| Check (EST) | Who ran it |
|---|---|
| Dec 19, 21:19:48 — Scratch report and wrong-hash refusal (scratch ledger seq 139) | Codex |
| Dec 20, 06:40:52 — Loader and SHA-256 check, after planted scoring had started | Codex |
| Dec 20, 08:22:38 — Separate relevance check of the scripted retry, before my 10:26 review | Codex |
| Dec 20, 17:31 — [Fresh local recheck](STRANGER-RUN.md#changes-and-follow-up) of `29e82286c` | Codex |

My personal wrong-hash check was on Dec 20 and is recorded above. A pre-run Claude Code check matched the frozen JSON to commit `25147fdb3`. The saved LIVE result records the same SHA-256, `09a1a60f25bf5fb71b7c2296e1944cf69153544319fd2376a8b22053fcdd5c51`. The tests and other reproducible runs are listed in [Evidence](packet/07-evidence.md).

## Not checked

I did not independently verify the live held-out judge calls beyond the ledger and saved result. I have not checked repeatability beyond one regrade, resume after interruption, independent provider isolation, Windows, or the quality of analyst wording beyond the edit-boundary check. C1 human agreement was cut. The contract's `serve` command and interactive UI were not built. This sign-off is not a line-by-line review of the implementation.

## What I'm not claiming

I do not claim that a grounded quote proves a verdict, that agreement establishes rubric correctness, or that results from one recap feature and two models in the same family establish generality.

## Signed or withheld

**Signed, Dec 20, 2026,** subject to the limits in [Not checked](#not-checked) and [What I’m not claiming](#what-im-not-claiming).
