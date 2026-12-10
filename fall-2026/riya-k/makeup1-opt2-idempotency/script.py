# Script for Makeup Assignment 1 (Option 2): Idempotency key.
# Each scene: (tag, heading, on-screen lines, [narration chunks]).
# Narration chunks are spoken one at a time and burned in as the caption.
# RIYA_A and RIYA_B are Riya's own words, pasted exactly as she wrote them.

RIYA_A = ("I found chatgpt more helpful because it explained in detail to me how to do the job rather than just "
          "telling me what to do. But chatgpt did not give any tests like the one in the repo about how to prove "
          "that retries are safe.")   # Riya's own words, 2026-12-09 (only double spaces removed)
RIYA_B = {   # Riya's own words, 2026-12-09, as she typed them in chat
    "comfortable": [("path check", "i only had to notice the start course"),
                    ("sentinel value", "i practiced the not found case"),
                    ("idempotency key", "i researched it with chatgpt today")],
    "rather_not": [("race condition", "i dont understand two threads"),
                   ("tutor effect", "i dont understand association vs intervention"),
                   ("approved proposal", "content binding confuses me")],
}

def scenes():
    s = []
    s.append(("TITLE", "MAKEUP ASSIGNMENT 1 · OPTION 2",
        ["IDEMPOTENCY KEYS",
         "Why \"retries are safe\" is a trap",
         "",
         "Riya Kapadnis",
         "INFO 7375 Prompt Engineering for Generative AI · Fall 2026",
         "Source in the repo: fall-2026-exam, practice exam 02, Case 6",
         "and chapters/12-memory-and-multiple-agents.md"],
        ["Makeup Assignment 1, Option 2. I'm Riya Kapadnis.",
         "My topic is idempotency keys, from the Fall 2026 exam folder: practice exam two, case six, called Retries are safe.",
         "I compare what the course repo says with what ChatGPT and Stripe's own documentation say."]))

    s.append(("REPO 1", "WHAT THE REPO SAYS · THE CASE",
        ["Rohan, finance ops: \"customers never get billed twice\"",
         "Agent's fix: retry create_invoice() 3 times on timeout",
         "Test: fake server RECORDS the invoice, then DROPS the reply",
         "Assert: an invoice id came back  ->  pass",
         "Agent: \"Retries are safe. Ready to ship.\""],
        ["In the case, an agent makes an invoice tool retry three times when the network times out.",
         "Its test uses a fake server that saves the invoice and then loses the reply.",
         "The test only checks that an invoice id came back, and the agent says retries are safe."]))

    s.append(("ANIM NOKEY", "THE BUG, AS A PICTURE · NO KEY",
        ["@anim:nokey"],
        ["Here is the bug as a picture. The app asks the billing service to create an invoice, and invoice 101 is made.",
         "But the reply gets lost on the way back, so the app only sees a timeout.",
         "The app thinks it failed and retries. The service makes invoice 102, and the customer is billed twice."]))

    s.append(("ANIM KEY", "THE FIX, AS A PICTURE · SAME IDEMPOTENCY KEY",
        ["@anim:key"],
        ["Now with an idempotency key. The app sends a key with the request, and invoice 101 is made and saved under that key.",
         "The reply is lost again, so the app retries with the same key.",
         "The service sees the key, creates nothing new, and returns invoice 101. One invoice, billed once."]))

    s.append(("REPO 2", "WHAT THE REPO SAYS · THE FLAW",
        ["The first call already created the invoice.",
         "The retry creates a SECOND invoice.",
         "Creating an invoice is a side effect: not idempotent.",
         "Term: IDEMPOTENCY KEY",
         "Evidence: count invoices for C-77 -> must be exactly 1",
         "0 marks: \"exponential backoff\", \"retry more\", \"longer timeout\""],
        ["The answer key says the flaw is that the first call already made the invoice, so the retry makes a second one.",
         "The exact term is idempotency key: one key per real request, sent on every retry, so the service does it only once.",
         "The right evidence is to count the invoices and expect exactly one. Backoff or more retries earn zero."]))

    s.append(("REPO 3", "WHAT THE REPO SAYS · CHAPTER 12",
        ["\"Duplicate action is distinct from duplicate writes:",
         " if two workers both send the same email or charge the same card,",
         " rejecting a stale memory update afterward does not undo the effect,",
         " so consequential tools need idempotency keys or coordination",
         " at the action boundary. Memory is not the action system.\"",
         "Failure mode table: \"A key scoped wrongly\""],
        ["Chapter twelve adds an agent point. Catching a stale memory write does not undo an email or a charge that already happened.",
         "So tools that change the world need idempotency keys at the point where the action happens.",
         "It also warns that a key can be scoped wrongly."]))

    s.append(("EXT 1", "EXTERNAL SOURCE 1 · CHATGPT (prompted by me, 2026-12-09)",
        ["P1: What is an idempotency key? Simple words, real example.",
         "P2: If my code retries \"create invoice\" after a timeout, how can a",
         "    customer get billed twice, and how does Stripe prevent it?",
         "P3: Is \"retry 3 times on timeout\" safe for any API call?",
         "",
         "Said: same key on every retry; a timeout is NOT a failure;",
         "GET safe to retry, POST payment/invoice/email NOT by default;",
         "backoff + jitter does NOT make a non-idempotent call safe"],
        ["I asked ChatGPT three questions myself.",
         "It explained that a timeout does not mean the server failed, only that the reply didn't arrive, so the same key must be reused on every retry.",
         "It said reading data is safe to retry, but creating payments, invoices or emails is not, and that backoff alone doesn't fix duplicates."]))

    s.append(("EXT 2", "EXTERNAL SOURCE 2 · STRIPE API DOCS (found and read by Claude)",
        ["docs.stripe.com/api/idempotent_requests",
         "All POST requests accept keys; GET and DELETE: no effect",
         "Saves status code + body after execution begins, even a 500",
         "Keys can be pruned after at least 24 hours",
         "Same key + different parameters  ->  error",
         "Suggests V4 UUIDs, up to 255 chars, no personal data"],
        ["The second source is Stripe's own API documentation, which Claude found and read for me.",
         "Stripe saves the first response for a key and returns it on retries, even if it was an error.",
         "Keys can be removed after twenty four hours, and reusing a key with different details gives an error."]))

    s.append(("CMP 1", "COMPARISON · SAME",
        ["All three: same key on every retry of ONE logical request",
         "All three: timeout != the request failed",
         "Repo + ChatGPT: backoff does not stop duplicates",
         "Checked by Claude: ChatGPT's \"24 hours\" and \"parameters",
         "  compared\" match Stripe's page"],
        ["Where they agree: every source says to reuse one key for one real request, and that a timeout is not proof of failure.",
         "The repo and ChatGPT both say backoff doesn't stop duplicates.",
         "Claude checked ChatGPT's twenty four hour and parameter claims against Stripe's page, and they match."]))

    s.append(("CMP 2", "COMPARISON · DIFFERENT",
        ["REPO      audit the claim: the test checks the wrong thing",
         "          evidence = count records = exactly 1",
         "          agents: memory checks don't undo actions",
         "CHATGPT   how to build it; generic; no test, no evidence",
         "STRIPE    real limits: 24 h expiry, saved errors,",
         "          parameter mismatch, GET/DELETE need no key"],
        ["Where they differ: the repo is about auditing. It asks what evidence would prove retries are safe.",
         "ChatGPT explains how to build it, but gives no test and no proof.",
         "Stripe gives the real limits that neither of the others mentions, like keys expiring after a day."]))

    s.append(("JUDGE", "WHICH IS MORE USEFUL? · MY JUDGMENT",
        ["[RIYA_A]"],
        ["[RIYA_A]"]))

    s.append(("EXAM Q", "LIKELY EXAM QUESTION (practice case written by Claude)",
        ["An agent sends payment-reminder emails. send_reminder() retries",
         "on timeout. Log: \"sent\" written only after a reply.",
         "Agent: \"No customer ever gets two reminders.\"",
         "",
         "Q1 Flaw  mail sent, reply lost, retry sends it again",
         "Q2 Term  idempotency key (duplicate side effect)",
         "Q3 Check fake mail server accepts then drops reply; count = 1",
         "Q4 Fix   one key per customer+reminder date, sent on every retry",
         "Q5 Plain \"If the confirmation gets lost, the system may email",
         "          you twice. A reference number stops the repeat.\""],
        ["Here is a likely exam question in the same pattern, written by Claude for this video. An agent retries sending a reminder email and claims nobody gets two.",
         "The flaw: the email can be sent and the reply lost, so the retry sends it again. The term is idempotency key.",
         "The check: a fake mail server that accepts and then drops the reply, and count exactly one email. The fix: one key per customer and reminder, sent on every retry."]))

    s.append(("BONUS", "BONUS · EXAM QUESTIONS: COMFORTABLE vs RATHER NOT",
        ["[RIYA_B]"],
        ["[RIYA_B]"]))

    s.append(("END", "WHAT I LEARNED · SOURCES · AI USE",
        ["A retry is only safe if repeating it can't repeat the effect.",
         "Sources: course repo fall-2026-exam (practice exam 02 + KEY),",
         "  chapters/12; ChatGPT (my prompts, 2026-12-09);",
         "  docs.stripe.com/api/idempotent_requests (read 2026-12-09)",
         "AI use: ChatGPT for research (my prompts, shown). Claude Code",
         "  found + read the Stripe docs, checked ChatGPT against them,",
         "  wrote the narration and the practice question, built the video.",
         "  My judgment and bonus list are my own words.",
         "Voice: synthetic (macOS Samantha)"],
        ["What I learned: a retry is only safe if repeating it cannot repeat the effect, and the proof is counting the records, not checking a reply.",
         "Sources are the course repo, ChatGPT with my prompts, and Stripe's documentation.",
         "I used ChatGPT for research. Claude Code found the Stripe docs, wrote the narration and the practice question, and built this video. The judgment and bonus list are in my own words."]))
    return s
