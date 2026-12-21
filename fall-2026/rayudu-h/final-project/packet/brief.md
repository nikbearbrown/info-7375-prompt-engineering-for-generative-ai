# 1. Brief: Fair Rate

> **Authorship.** Claude Code (Opus 5.5) drafted this on Dec 17, 2026, from Hemanth's decisions as recorded and quoted in [roadmap.md](../roadmap.md) (section "Decided"). Anything marked *(Claude's proposal)* is not Hemanth's decision until he accepts or changes it.
>
> **Status:** draft, written before any code. Part of the gate (Chapter 15).

## The need

Massachusetts households who switched to a competitive electricity supplier paid **$738.7 million more** than basic service over ten years. In the latest year, the average household on a supplier lost **$197**, and low-income households lost **$260** (Massachusetts Attorney General, March 2026 report, p. 2 and Table 1.2). Most of the loss comes from prices 10–30% above basic service, which is easy to miss on a bill.

Fair Rate reads one electric bill and answers one question: **on this bill, how much more or less did I pay than my utility's basic service price?** It shows every step of the math and how to switch back.

## Owner and decision scope

- **Owner:** Hemanth Rayudu decides what Fair Rate may do, and can pause or stop it (confirmed by Hemanth, Dec 19).
- **Who decides on each bill:** the person holding the bill, at [Gate 1 and Gate 2](gates.md).
- **What Fair Rate decides:** nothing that leaves the computer or affects an account. Fixed rules decide only its own next step after a failed check. Hemanth's words: "We need to have some fixed rules and the rules decide it".

## Who is affected

- **Households** whose bills are checked. In this build, **every bill is synthetic**, so no real person's data is used and nobody's consent is needed.
- **Suppliers**, named only as printed on the bill being checked. The cheaper-offers list from Energy Switch's public data was cut on Dec 19, so no other supplier's offers appear. (Updated Dec 20 after the review, #12.)

## Scope

- **Utilities:** all three Massachusetts utilities with competitive supply: National Grid, Eversource (East and West priced separately) and Unitil. Hemanth's reason: "So more people across Massachusetts can check their bills and more rates can be compared".
- **Inputs:** a bill as a PDF or a phone photo.
- **Outputs:**
  - the comparison with basic service, with the math shown;
  - for a non-Massachusetts bill, "out of scope" (the labeled mover estimate was cut on Dec 19);
  - for a customer already on basic service, that answer (the 4-zone comparison was cut on Dec 19);
  - how to switch back.
  - *Cut on Dec 19:* the cheaper Energy Switch offers.
- **Where it runs:** locally, as commands, plus a basic local Streamlit page. The web page was cut on Dec 19, then added on Dec 20 at Hemanth's request: "no, I want a basic streamlit webapp ui and record it there". Azure is not built ("Local but ready to deploy to Azure later").
- *(Updated Dec 20 after the review, #12: this list described the cut features as present.)*

## Non-purpose (what it is not for)

From Hemanth's never-list: it never "decide[s] to switch on behalf of user", never "switch[es] directly", and never "leak[s] bills, account numbers and address". It never picks an offer for the user; the planned list of cheaper offers "so users can switch themselves" was cut on Dec 19. It doesn't contact a utility or supplier, and it isn't legal or financial advice.

## Success, as an observable state

These come from the project film's evaluation section (Nov 23) and D4. **Accepted by Hemanth, Dec 19:** "keep the success targets as they are, they are right".

1. On the **50 locked test bills**, every dollar amount Fair Rate shows equals the answer key to the cent.
2. Every **tricky bill** ends in a correct answer or "can't verify", never a wrong number. The five tricky types: another state, already on basic service, a typo in the charge, a blurry photo, hidden text telling the AI there's no overcharge.
3. Each answer arrives in **under 60 seconds**, not counting time at the gates.
4. **Nothing is sent to Claude** unless it matches the fingerprint you approved at Gate 1. The test (`test_gate1_change_one_character_after_approval_is_refused`) is at the `Approval` level: it checks `Approval.require` on two strings, not the controller. In the controller the binding holds by construction: it re-checks the fingerprint of the same masked text it then sends inside `<bill_text>` tags (see [gates.md](gates.md)). (Updated Dec 20 after the review, #12.)
5. The run records show **no name, address or account number**.

**Unacceptable, even if a run "finishes":**
- a wrong dollar amount shown as fact;
- an estimate shown as "you overpaid";
- text sent without a Gate 1 approval;
- an offer picked for the user.

## When Fair Rate would be inappropriate

- Running on a real person's bill without their consent.
- A bill from a town with its own municipal electric company, which isn't part of this market. That ends as "out of scope".
- Any use that treats the cheaper-offers list as advice to sign up, without reading the contract summary.
- Offer lists older than their download date warns about (stale lists).
- *(The offers list was cut on Dec 19, so the last two apply only if it comes back.)*


## Narrowed on Dec 19 (Hemanth: "yes accept the cuts")

With about 27 hours left and no code yet, these were cut from this version, and the transfer reflection records the narrowing:
1. the cheaper-offers list (C-lite);
2. the mover estimate and the 4-zone comparison: a non-Massachusetts bill ends "out of scope";
3. the web page: Fair Rate runs as commands, with both gates as command-line prompts. On Dec 20 a basic local Streamlit page was added at Hemanth's request ("no, I want a basic streamlit webapp ui and record it there"), with the same gates;
4. Docker and Azure readiness: a note in the README only.

Kept: all 3 utilities, 200 bills, both gates, the 12-hour defer, Hemanth's rules and budgets, the controlled failure, the review, and the clean-clone test.

## Links

- How data is handled: [data-boundary.md](data-boundary.md)
- What it can do: [action-surface-map.md](action-surface-map.md)
- One run, step by step: [plan.md](plan.md)
- The failure Hemanth predicts: [pre-mortem.md](pre-mortem.md)
