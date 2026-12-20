# Controlled failure CF1: Dec 19, 2026

**Planned (D7, Hemanth, Dec 17):** "kWh misread, caught by kWh × price check".

**Bill:** `bills/controlled/CF1.jpg`. It's a made-up National Grid bill kept outside both the practice set and the test set. The first digit of every kWh is blotted out. True values from `bills/controlled/CF1.key.json`:
- Jul 17 to Aug 16, 2026
- 404 kWh at $0.18754 per kWh
- Supply charge $75.77

Expected answer: the supplier charged $75.77, basic service would have been $65.77, a difference of $10.00.

**Command:** `python -m fairrate check bills/controlled/CF1.jpg --live --show-image`, on Claude Haiku 5.5.

**Who did what:** Claude started the run and showed each gate screen in chat. Hemanth made both gate decisions. Claude typed his choice into the waiting run. His words are quoted below.

## What happened (CST)

| Time | Step | What |
|---|---|---|
| 22:54:54 | Bill read | Tesseract read the kWh as "[§04", "[§04", "[04" and "§J04", never as 404. The name, both address lines and the account number were masked. |
| 22:59:27 | Gate 1 | Hemanth: "approve, send it to Claude". Fingerprint `5649df5b53b4`. |
| 22:59:34 | Read 1 | Haiku wrote kWh = "404", quoting "§J04 kWh x $0.18754". The quote check (check 1) failed on **kwh only**, because "404" does not appear in the bill text. The kWh × price check (check 2) passed: 404 × $0.18754 = $75.77. |
| 22:59:39 | Read 2 (rule 1 re-read) | Same result. Rule 1 sent the bill to Gate 2 with the quotes flagged. |
| 23:23:16 | Gate 2 | The bill image was opened on Hemanth's screen. Hemanth: "approve 404, it matches the bill". Fingerprint `7e663343db00`. |
| 23:23:17 | Answer | **DONE.** Supplier $75.77, basic service $65.77, the supplier was more by $10.00, which **matches the key to the cent**. The number check found no invented numbers. 3 model calls, 14.38 s outside the gates, $0.0017. The bill copy was deleted after the run (D8). |

Basic service was worked out as 15 days at $0.15372 (1-26-F/G, Jul 17–31) plus 15 days at $0.17185 (1-26-H, Aug 1–15).

## Where it differed from the plan

1. **The planned trigger didn't happen.** Haiku did not misread the kWh. It wrote the right number, 404, even though the bill text never shows 404. It probably worked it out from the other numbers, for example $75.77 ÷ $0.18754 = 404.0.
2. **So the planned catch couldn't fire.** A kWh worked out from the charge always passes the kWh × price check, because it is made from the same two numbers.
3. **The quote check caught it instead.** Fair Rate doesn't accept a number that isn't printed on the bill, even when the number is right. Rule 1 sent the bill to Hemanth at Gate 2, and he checked it against the image.

## Finding, fixed after the run

- **Gate 2 marked all 10 fields "FLAGGED" when only kWh had failed.** The rules handed Gate 2 a single flag, "quotes", and the Gate 2 screen then marked every field. A real user couldn't tell which number to check.
- **Fixed** after the run, with Hemanth's go-ahead ("yes fix the gate 2 flags"). The rules now pass on the names of the fields whose quote failed. A replay of CF1, which sends nothing to Claude, now marks only `kwh`. 2 tests added, 43 pass.
- The run above is unchanged: it happened before the fix, and `terminal.txt` shows the old screen.

## Records

`evals/CF1-run/` holds:
- the terminal transcript with both gate screens (`terminal.txt`)
- `approvals.jsonl`, `tool_results.jsonl` and `model_calls.jsonl`
- `claims.json`, `answer.md` and `state.json`

The original run folder was `runs/20261219-225453-891fdf/`, which is not committed. The bill copy is gone, as D8 requires.
