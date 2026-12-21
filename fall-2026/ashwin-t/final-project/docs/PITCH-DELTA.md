# What changed since the October pitch, and why

The pitch is the November film ([`../../final-project-film/SCRIPT.md`](https://github.com/nikbearbrown/info-7375-prompt-engineering-for-generative-ai/blob/main/fall-2026/ashwin-t/final-project-film/SCRIPT.md), 25 beats,
3:52.4) and the brief behind it ([`PROJECT-BRIEF.md`](https://github.com/nikbearbrown/info-7375-prompt-engineering-for-generative-ai/blob/main/fall-2026/ashwin-t/final-project-film/PROJECT-BRIEF.md), revised 2026-11-23,
itself revising a brief of 2026-10-13). The last beat of the film, **B24**, says plainly:

> *"Where it stands tonight: a brief, this plan, and this film. No TraceCase code exists yet.
> Everything you just heard is what I'm going to build."*

This document compares that to what exists. **Claude assembled the facts in these tables; the
reasons marked 👤 are Ashwin's and are his to write.**

---

## 1. The claim did not change

B16 of the film:

> *"Every claim must cite a log line or span. A checker reopens the file; if it isn't there, the
> claim is rejected. **Whether that line supports the diagnosis is my call.**"*

That sentence is the project, and it survived contact with the build unaltered. It is now
`agent/checker.py` on one side and `eval/RUBRIC.md` plus a person on the other, and the three
numbers are never merged. The November brief records that this separation was itself a
*correction* made during the film's rebuild — the original pitch had conflated "unsupported
claims" into one check. So the central idea was already one revision old before any code existed.

B17 likewise:

> *"Approval binds three things: the action, its target, and its evidence. Change one and it
> refuses."*

Built, and it does. It also binds a fourth thing that the pitch did not mention — see §3.

---

## 2. What changed in the build

| | Pitched | Built | Recorded in |
|---|---|---|---|
| Model | *"Model access is the open question: my seat covers the assistant, not calls from code"* (B18) | **`qwen2.5:7b` locally through Ollama**, temperature 0, seed 0, offline | `MY-WORDS.md`, 2026-12-16 |
| Python stack | FastAPI, Pydantic, Claude API | **standard library only** — no third-party import anywhere in `agent/`, `eval/`, `api/`, `tests/` | `SOURCES.md` §3 |
| Scenarios | *"about thirty scenarios… ten locked away"* (B19) | **18 scenarios, 7 held out** | `faults/catalogue.json` |
| Trace viewing | Jaeger | **a React console over a read-only adapter**; no Jaeger | `web/`, `api/` |
| Startup | *"starts with one Docker Compose command"* | **the agent, the evaluation and the console need no Docker at all.** Docker is only for the demo service | `README.md` § Running it |
| Approval surface | *"a small approval page"* | **terminal only.** `approve` refuses when stdin is not a tty; the console has no approve button and is read-only by construction (C-014) | `contracts/CONTRACT.md` §3.4 |
| CI | GitHub Actions | **not built.** The checks exist as scripts a person runs | `scripts/` |
| Measurements | *"four measurements"* — correct cause, abstention, surviving unsupported claims, steps burned (B21) | **three numbers never merged**, plus budget telemetry. Abstention is folded into diagnosis scoring rather than counted separately | `eval/RUBRIC.md`, `contracts/CONTRACT.md` §5 |

👤 *The reasons for the model choice are written in `MY-WORDS.md`. The reasons for the rest are
yours.*

---

## 3. What the pitch did not anticipate

Four things the film does not mention, each of which came out of building it:

**The deploy history had to go into the fingerprint.** B17 binds action, target and evidence. That
turned out to be insufficient: a deploy that no claim cited could change the world underneath an
approval and leave the fingerprint untouched. `world_version` was added as a fourth component
(**C-001**), and `packet/premortem.md` records this as the prediction that was wrong.

**Restoring evidence is not restoring authorization.** Nobody predicted the state where a spent
approval's fingerprint comes back into agreement. It was produced by accident on 2026-12-17, the
console showed the approval as live, and the gate now refuses it a second time with a different
reason (**C-018**).

**A corrected report must not be able to impersonate the one it corrects.** Two reporting defects
were found inside a frozen harness, so the corrections had to live in separate files — which
created a new way to mislead a reader, closed before it shipped (**C-023**).

**The demo service had three defects that only running it could find**, including a fault that
could not fire at all. Docker had never been started on the build machine when the film was made;
it was started on 2026-12-19
([`LIVE-SERVICE-VERIFICATION.md`](LIVE-SERVICE-VERIFICATION.md)).

---

## 4. The success criterion, and whether it was met

This is the part of the delta that matters most. **B22**:

> *"It worked if it names more correct causes than the baseline on the held-out ten, and no
> unsupported claim survives. It failed if it only wins by guessing more often."*

Measured against that sentence as written:

| Half of the criterion | Result |
|---|---|
| *"names more correct causes than the baseline"* | **Not met on development.** Diagnosis accuracy is low in both arms and the agent did not beat the baseline: 1 of 10 judged for agent A, 0 of 5 for agent B, 1 of 6 for baseline B ([`eval/DEV-RESULTS.md`](../eval/DEV-RESULTS.md)). The held-out verdicts are **not yet judged**, so nothing is claimed about them here. |
| *"no unsupported claim survives"* | **Not met.** 5 of 18 dev claims in experiment A were judged `unsupported`, and more have been so judged on held-out. Every one of those claims had citations that resolved. |

So by the criterion stated in the pitch, **the project did not succeed**, and this document says
so rather than redefining the criterion after the fact.

What it did establish is the thing the criterion was a proxy for. A machine check passed 18 of 18
citations in experiment A; a person reading the same 18 claims against the same bytes found 5 of
them unsupported. **That gap is the result.** The pitch assumed the interesting number would be
diagnosis accuracy; the build found that the interesting number is the distance between a
citation that resolves and a claim that holds — which is exactly what B16 said the project was
about, measured rather than asserted.

👤 *Whether that counts as the project working is a judgement, and it belongs in
`packet/transfer-reflection.md` with the ship / narrow / defer / stop decision, not here.*

---

## 5. Two beats that need a word on camera

Both are flagged with ⚠️ in the film's own script, which anticipated they might go stale:

- **B18** — *"Model access is the open question."* It is no longer open: a local model was chosen
  on 2026-12-16 and every result in this repository came from it.
- **B24** — *"No TraceCase code exists yet."* There are now 1,051 Python tests, 38 Vitest, 70 Playwright and 3 Java integration
  tests, 348 commits touching this folder, a frozen 19-file implementation and twelve evaluation reports — four frozen
  originals, four C-023 corrected companions and four scored. **That line is also the project's
  best piece of evidence about itself**: B24 was committed on 2026-11-23, 21 days before the first
  commit to touch `final-project/`, which is what makes the premortem's prediction datable rather
  than merely asserted ([`../packet/premortem.md`](../packet/premortem.md) §1).

Neither is an error in the film — both were true when it was cut, and the script marked them as
things to re-check. They are listed here so the gap between the film and the submission is stated
by me rather than noticed by a grader.
