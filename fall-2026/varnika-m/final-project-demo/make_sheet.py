#!/usr/bin/env python3
"""make_sheet.py — writes beat_sheet.json for Varnika M's final-project demo film.

The demo the INFO 7375 final project asks for: five minutes or less, the system running, and where its loop, tools
and human gate are. Show-tell style (brutalist.art), the same kit as her four-part film of 2026-11-23.

Narration: first person, as Varnika, in the Kokoro computer voice she chose on 2026-12-20 (am_onyx, as in her earlier
films). Script drafted by Claude Code from the final-project records; Varnika read it, said "I feel its good", and
approved three accuracy changes Claude Code proposed ("ok"), on 2026-12-20 before 17:07 Eastern.

Every screen of terminal text shows real output saved in evidence/ (captured 2026-12-20 16:57 Eastern, commit
f65a66f9, and the 15:15 refusal record). Re-running this file DROPS measured durations; run it only before voicing.
"""
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
SLUG = "varnika-final-project-demo"
TITLE = "A Job-Search Agent With a Human Gate"
HANDLE = "Varnika M"
VOICE = "am_onyx"
RUN = "live run 2026-12-20T200432Z"
SPARSE = ("show-tell: one drawn object or one real terminal card on a cream stage, minimal labels, the voice "
          "carries the explanation; only underfill and clustered are waived.")
APPROVED = "APPROVED by Varnika, 2026-12-20, before 17:07 Eastern (with three accuracy changes she accepted)"


def beat(bid, part, question, narration, cls, visual, labels, constructed, **extra):
    b = {"beat_id": bid, "act": "show-tell", "lane": "manim", "proof_gate": "SHOW",
         "part": part, "question": question, "narration_text": narration,
         "narration_status": APPROVED,
         "estimated_duration_s": round(len(narration.split()) / 3.3, 1),
         "voice": VOICE, "engine": "kokoro",
         "qc": {"sparse_by_design": True, "sparse_reason": SPARSE},
         "shot": {"type": "GRAPHIC", "source": "own", "visual_intent": visual, "motion_claim": visual,
                  "show": [{"at": 0.1, "event": visual}], "manim": {"class": cls},
                  "labels": labels, "constructed": constructed}}
    for k in ("source_tag", "evidence"):
        if k in extra:
            b["shot"][k] = extra.pop(k)
    b.update(extra)
    return b


B = [
 beat("B01", "What it is", "What is it",  # "7375" spelled for the voice (Kokoro said "seven thousand…")
      "I'm Varnika. This is my final project for INFO seventy-three seventy-five: a job-search agent. It reads three public job boards, "
      "skips the postings that don't fit one made-up candidate, and puts a short list in front of me. It never "
      "applies, emails or sends anything. Most of it was built by Claude Code, on my instructions. The voice you hear "
      "is a computer voice reading a script I approved.",
      "B01_Overview", "Three board cards flow into a filter; a short list comes out in front of a person; a crossed-out envelope.",
      ["three job boards", "filter", "short list", "never applies or sends"], "drawing of the built system",
      tts_spelling_note=("Course number written 'seventy-three seventy-five' so the voice says it as the course is said; "
                         "the approved words are unchanged.")),
 beat("B02", "1 · The loop", "Where the loop is",
      "First, the loop. It lives in agent slash loop dot py. For each board, it observes by sending a request, decides "
      "with fixed rules, acts by saving the answer, records it, and stops. It has a budget: five boards, eight "
      "requests and one hundred twenty seconds. It has four planned exits. No model decides when it is done.",
      "B02_Loop", "A loop of five steps (observe, decide, act, record, stop); the real LIMITS line from agent/loop.py; the four exit names.",
      ["agent/loop.py", "observe", "decide", "act", "record", "stop", "budget", "4 exits"], False,
      evidence="evidence/01-loop-where.txt, evidence/01b-limits.txt"),
 beat("B03", "1 · The loop", "Today's run, checked",
      "Today at three oh four, it read seven hundred twenty-five postings from Anthropic, three hundred fifteen from "
      "Palantir and thirty-two from Linear. One board on the list is missing on purpose, so the run ends as "
      "incomplete. A separate checker recounts everything from the raw answers. All eight checks pass.",
      "B03_CheckRun", "The three board counts, then a terminal card with the real check_run.py output: eight PASS lines and SUPPORTED.",
      ["725", "315", "32", "missing on purpose", "8 of 8 PASS", "SUPPORTED"], False,
      source_tag="real output · check_run.py · " + RUN, evidence="evidence/02-check-run.txt"),
 beat("B04", "2 · The tools", "Where the tools and the policy are",
      "Second, the tools. On the network, the agent can do one thing: a GET request, over HTTPS, to three job-board "
      "addresses. The permission policy in agent slash policy dot py refuses anything else, in code. It can only write "
      "inside the jobs folder. This policy covers the loop. The gate writes its own files outside it.",
      "B04_Policy", "A terminal card with the real ALLOWED_PATHS lines from agent/policy.py; a request to another host bounces off a lock.",
      ["agent/policy.py", "GET · HTTPS · 3 hosts", "jobs/ only", "covers the loop only"], False,
      evidence="evidence/03-policy.txt, evidence/03b-policy-rules.txt",
      accuracy_note=("Changed after approval from 'write new files in the jobs folder': agent/policy.py also lets the loop "
                     "update jobs/state/ (keeping every seen id) and append to files the same run created; all writes "
                     "stay inside jobs/.")),
 beat("B05", "3 · Memory", "Where the state is",
      "Third, memory. The agent remembers every posting it has seen, so each run can say what is new. Today, "
      "seventy-eight postings were new.",
      "B05_Memory", "A box labelled jobs/state of seen ids; new cards (65 + 11 + 2) light up as new.",
      ["jobs/state/", "seen ids", "78 new today"], False,
      source_tag="65 + 11 + 2 new · " + RUN),
 beat("B06", "4 · The human gate", "What the approver sees",
      "Fourth, the human gate, in final slash gate dot py. Out of one thousand seventy-two postings, the filter skipped "
      "ninety-four point seven percent. Ten go into a review sheet for me, and thirty-five wait in a queue. Seven of "
      "the ten have a flag, like a security clearance, so they cannot be approved: only the candidate can answer "
      "those. The proposal gets a fingerprint and expires in twenty-four hours.",
      "B06_ReviewSheet", "1,072 → 94.7% skipped; a review sheet of ten cards, seven with a flag; the real fingerprint and expiry line.",
      ["final/gate.py", "1,072", "94.7% skipped", "10 to review", "35 queued", "7 flagged", "b34b48a4…", "24 h"], False,
      source_tag="real output · final.gate show / status · " + RUN, evidence="evidence/04-review-sheet.txt, evidence/05-gate-status.txt"),
 beat("B07", "4 · The human gate", "Who can decide",
      "Only I can decide, at my own terminal, by typing my name. When Claude Code tried the decide and apply commands "
      "from its own shell, both were refused, and nothing was written. But a review later showed that this check is a "
      "speed bump, not a lock. A program running on my login could get past it. I have not made a decision yet.",
      "B07_Refused", "A terminal card with the real 15:15 refusal (decide refused; apply REFUSED, nothing written); then a 'speed bump, not a lock' label; 'no decision yet'.",
      ["refused", "nothing written", "speed bump, not a lock", "no decision yet"], False,
      source_tag="real output · Claude Code's shell · 2026-12-20 15:15", evidence="evidence/06-shell-refused-15-15.txt"),
 beat("B08", "5 · Controlled failure", "Predicted, triggered, caught",
      "Next, a failure that was predicted in writing before it was triggered, in a seeded sandbox. A program wrote a "
      "fake decision with my name on it. The old gate from JS5 accepted it and wrote a list nobody approved. An "
      "independent trail audit caught it, because no decision had been logged. The new gate refused the same file.",
      "B08_ControlledFailure", "A SEEDED label; a terminal card with the real controlled-failure lines: JS5 wrote, trail FAIL T3, final gate REFUSED.",
      ["SEEDED", "JS5 gate: wrote", "trail audit: FAIL T3", "new gate: REFUSED"], False,
      source_tag="real output · final.controlled_failure · SEEDED sandbox", evidence="evidence/07-controlled-failure.txt"),
 beat("B09", "6 · Evaluation", "How well it works",
      "How well does it work? It still skips all twenty-five must-skip postings from JS5. But my held-out test is "
      "weak. Nine of its eleven postings had been seen before, one key test cannot fail, and the labels came from a "
      "Claude judge, not a person. On a second set, the flag wrongly blocked one good job.",
      "B09_Evaluation", "25 of 25 ticks; then eleven held-out cards, nine greyed 'seen before'; tags 'H2 cannot fail', 'labels: a model'; one good card wrongly flagged.",
      ["25 of 25 skipped", "9 of 11 seen before", "H2 cannot fail", "labels: Claude judge", "1 good job blocked"], False,
      source_tag="eval/RESULTS.md · claims C7, C16"),
 beat("B10", "7 · Review", "What the review found",
      "A read-only Claude review found ten problems. I judged all ten genuine. Four were fixed in code, each with a "
      "test written first. Now one hundred sixty-six tests pass, on Python three point nine and three point twelve, "
      "and all sixteen claims in my report recompute from the records.",
      "B10_Review", "Ten finding cards; four get a check 'fixed, test first'; a terminal card with the real 'Ran 166 tests … OK' and '16 of 16 claims'.",
      ["10 findings", "4 fixed, test first", "166 tests OK", "16 of 16 claims"], False,
      source_tag="real output · unittest, final.claims · commit f65a66f9", evidence="evidence/08-tests.txt, evidence/09-claims.txt"),
 beat("B11", "8 · Decision", "Ship, narrow, defer or stop",
      "My decision is narrow. I would use this agent as a first filter and proposal maker, but not to decide which "
      "jobs to apply to. A person should review every flagged posting and make the final decision. I withheld my "
      "sign-off, because I have not reviewed the updated code myself.",
      "B11_Decision", "Four option cards: ship, narrow, defer, stop; NARROW is chosen; a 'sign-off: withheld' stamp.",
      ["ship", "narrow", "defer", "stop", "sign-off: withheld"], False,
      source_tag="her words · packet/10 and packet/09"),
]
B.append(beat("BOUT", "", "Outro", f"{TITLE}. {HANDLE}.", "BOUT_Title",
              "Title and name on the cream stage, beside a small gate; the computer-voice disclosure line.",
              [TITLE, HANDLE, "computer voice"], False, tail_silence_s=1.0))
B[-1]["shot"]["remotion"] = {"props": {"title": TITLE, "handle": HANDLE, "subline": ""}}
B[-1]["shot"]["outro_note"] = ("Drawn in Manim (BOUT_Title), not the ClaudeTitleOutro component, which hard-codes the "
                               "instructor's handle. These props record exactly the title and name the scene shows.")

sheet = {"metadata": {
    "slug": SLUG, "title": TITLE, "topic": "INFO 7375 · FINAL PROJECT DEMO",
    "skill": "show-tell", "style_preset": "show-tell",
    "channel": "varnika-m", "channel_title": HANDLE, "author": "Varnika M", "course": "INFO 7375",
    "persona": "Varnika M (first person)", "voice": VOICE, "voice_kokoro": VOICE, "engine": "kokoro",
    "voice_reason": ("Varnika chose the computer voice for this demo on 2026-12-20 (\"computer voice\"), the same Kokoro "
                     "am_onyx voice as her earlier films. The film says on screen that it is a computer voice."),
    "clock": "narration", "palette": "claude", "register": "Plain",
    "fps": 24, "aspect_ratio": "16:9", "width": 1920, "height": 1080, "caption_policy": "none",
    "bookend_exempt": ["cold-open", "bvdt", "bhtf"],
    "bookend_exempt_reason": ("The hesitant writer, terms card and Your Turn composer carry the instructor's narrator and "
                              "channel identity, which a student film may not show. B01 is the hook. BOUT is drawn in "
                              "Manim with the film title and Varnika's name."),
    "structure": ("The final-project demo: what it is (B01), the loop (B02–B03), the tools (B04), memory (B05), the human "
                  "gate (B06–B07), the controlled failure (B08), the evaluation (B09), the review (B10), the decision (B11)."),
    "constructed_rule": ("Drawings are labelled 'drawing'. Terminal cards show real output saved in evidence/, with a "
                         "source tag naming the command and the run. The controlled failure is labelled SEEDED."),
    "claude_output_rule": "No Claude reply is shown in this film; the terminal cards show the agent's own programs.",
    "audience": "Professor Bear and the INFO 7375 graders",
    "source_doc": "../final-project/ (README.md, packet/, eval/RESULTS.md, claims-check.json), evidence/",
    "tags": ["job-search agent", "agentic loop", "permission policy", "human approval", "Claude", "Python"]},
    "beats": B}

(HERE / "beat_sheet.json").write_text(json.dumps(sheet, indent=2, ensure_ascii=False) + "\n")
words = sum(len(b["narration_text"].split()) for b in B)
print(len(B), "beats;", words, "words; est", round(words / 201 * 60), "s at the am_onyx rate")
