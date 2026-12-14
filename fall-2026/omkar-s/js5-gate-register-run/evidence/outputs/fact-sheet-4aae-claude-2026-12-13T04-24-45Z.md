# Fact sheet for proposal 4aae4cb3bfe7fccc: Claude Code's chat reply to Omkar, 2026-12-13T04:24:45Z
# Copied verbatim from the session transcript on 2026-12-13 by Claude Code, so the sign-off's "fact sheet" has a record.
# This is Claude's text, not Omkar's. He read it before his decision at 07:44:32Z.

Here are the five postings from proposal `4aae4cb3bfe7fccc`, taken from the posting text saved in `runs/2026-12-12T09-57-52Z-day5-live/{AL,G}/raw/`, compared against `persona/aarav-patel.example.json`. I've left out any approve or refuse recommendation, as you asked.

**Time:** the proposal expires at 10:02 UTC, which is **05:02 ET**. When I checked it was 04:24 UTC (23:24 ET), so about 5 h 38 m were left. The last gate check (`gate-log/…2026-12-13T03-32-03Z-check-live.json`) found all five postings unchanged (same content hash) and returned `DEFERRED` with A1 "no decision for this proposal."

| # | Posting | Location (from the text) | Years required | Main stack (from the text) |
|---|---|---|---|---|
| 1 | **Linear: Product Engineer** | Remote-first, US. "No required commute" | 2–5 years | React, TypeScript, Node, GraphQL, PostgreSQL |
| 2 | **Klaviyo: SWE II (Mobile, Android/Kotlin) – Remote** | Text: "fully remote work from within The United States". Structured field: Boston, MA | 1–3 years of **professional Android** | Android, Kotlin, Gradle. May also pick up iOS, backend or frontend work |
| 3 | **Klaviyo: SWE, Conversational Products & Agent Workflows** | Boston, MA | 3+ years | Python (FastAPI/Django), Celery/Kafka/SQS/Redis, AWS, Kubernetes, generative AI and agentic AI apps |
| 4 | **Klaviyo: SWE II – Flows Experience** | **Onsite in Boston, 5 days a week** | No number stated | React, TypeScript, Python/Django/Celery, MySQL, Redis, RabbitMQ, Kafka |
| 5 | **Toast: SWE II, Support AI** | Structured field: "Remote, US". Text describes a hybrid model with in-office expectations by region | 2+ years | Java or Kotlin (or another OO language), AI tooling (Cursor, Claude, MCP) |

**Things that could make each one a poor fit for Aarav.** These come from the persona: about 2 years at Infosys (2021–23) plus a 5-month co-op, so roughly 2.5 years. Skills are TypeScript, Python, Java, SQL, Node, Kafka, Redis, Postgres, AWS and Kubernetes. React, GraphQL, Android and Kotlin are not listed.

1. **Linear**
   - The text asks for "strong React and TypeScript fundamentals." React and GraphQL aren't in Aarav's skills.
   - Liveness here is weaker than for the other four. Ashby has no per-posting endpoint, so check C1 is `not_checkable` and the recheck relies only on the board list.
2. **Klaviyo Android**
   - It says Android is the "core strength and primary focus." Aarav has no Android or Kotlin experience listed.
   - Check C3 is `contradicted`: the title and text say remote, but the structured field says Boston only.
3. **Klaviyo Conversational**
   - It asks for 3+ years. Aarav has about 2.5.
   - The stack matches his skills closely, and his Dassault multi-agent AI bullet is relevant.
4. **Klaviyo Flows**
   - It's onsite 5 days a week. That works only if Aarav stays in Boston, where the persona says he lives.
   - No years are stated, so the years gate (G3) passed on silence.
   - Check C3 is `not_checkable`.
5. **Toast**
   - Check C3 is `contradicted`: the structured field says remote, but the text says hybrid.
   - Check C5 is `contradicted`: the claimed pay range of $104,000–213,000 merges several pay zones and isn't one stated range.
   - Its score is the lowest on the list (5.0).

**For all five:** no posting mentions sponsorship (C4 = `not_stated`), and the persona file doesn't say whether Aarav is authorized to work in the US. So authorization is unchecked on both sides, not confirmed.

Next is your step, in your terminal:
1. Press Ctrl+C.
2. Run `decide` with your own reason.
3. Type `4aae4cb3` when it asks.

I also moved this session into your `omkar-s/js5-gate-register-run` folder. Per the prompts file, log this prompt with today's date in FRICTIONAL Part 1.
