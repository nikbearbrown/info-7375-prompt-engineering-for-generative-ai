# Makeup Assignment 1, Option 2: Idempotency keys

Riya Kapadnis, INFO 7375 Prompt Engineering for Generative AI, Fall 2026

**Option 2** (Midterm Fall 2026 exam folder). Topic: idempotency keys, from
`fall-2026-exam/practice-exam-02.md` Case 6 ("Retries are safe") with its key
`practice-exam-02-KEY.md`, plus `chapters/12-memory-and-multiple-agents.md`.

Video: `Kapadnis_Riya_INFO7375_Makeup1_Opt2_Idempotency.mp4` (4:40, captions burned in, `.srt` alongside).

## What is in the video (in order)

1. Title: assignment, option, my name, topic, repo sources.
2. What the repo says: the case (retry `create_invoice()` 3 times on timeout), the flaw
   (the first call already made the invoice, so the retry bills twice), the term
   (idempotency key), the right evidence (count invoices for C-77, must be exactly 1),
   and chapter 12 (memory checks don't undo an action; keys belong at the action boundary).
3. Two animations: the double-billing bug with no key, and the fix with the same key.
4. External source 1: ChatGPT, prompted by me on 2026-12-09. My prompts:
   - P1: What is an idempotency key? Simple words, real example.
   - P2: If my code retries "create invoice" after a timeout, how can a customer get billed twice, and how does Stripe prevent it?
   - P3: Is "retry 3 times on timeout" safe for any API call?
5. External source 2: Stripe API docs, https://docs.stripe.com/api/idempotent_requests
6. Comparison: what is the same, what is different.
7. My judgment (my own words).
8. Likely exam question with answer (Q1 flaw, Q2 term, Q3 check, Q4 fix, Q5 plain).
9. Bonus: questions I'm comfortable with vs. rather not see (my own words).
10. What I learned, sources, AI use.

## My judgment (my own words)

I found chatgpt more helpful because it explained in detail to me how to do the job rather than just telling me what to do. But chatgpt did not give any tests like the one in the repo about how to prove that retries are safe.

## Bonus (my own words)

Comfortable with:
- path check: i only had to notice the start course
- sentinel value: i practiced the not found case
- idempotency key: i researched it with chatgpt today

Rather not see:
- race condition: i dont understand two threads
- tutor effect: i dont understand association vs intervention
- approved proposal: content binding confuses me

## Sources

- Course repo: `fall-2026-exam/practice-exam-02.md` and `practice-exam-02-KEY.md` (Case 6)
- Course repo: `chapters/12-memory-and-multiple-agents.md`
- ChatGPT, my prompts above, 2026-12-09
- Stripe API docs, https://docs.stripe.com/api/idempotent_requests (read 2026-12-09)

## AI use

I used ChatGPT for research with my own prompts. Claude Code found and read the Stripe docs,
checked ChatGPT's answers against them, wrote the narration and the practice exam question,
and built the video. My judgment and the bonus list are my own words. Voice: synthetic (macOS Samantha).

## How to rebuild the video (macOS)

Needs macOS `say`, `ffmpeg`, and Python 3 with Pillow.

```
cd fall-2026/riya-k/makeup1-opt2-idempotency
python3 build2.py                # full video + .srt, written into this folder
python3 build2.py --frames 1,5   # test frames only, into out/
```

`script.py` holds every scene (on-screen lines + narration). `build.py` has the shared cards,
fonts and voice; `build2.py` adds the fade-ins and the two animations.
