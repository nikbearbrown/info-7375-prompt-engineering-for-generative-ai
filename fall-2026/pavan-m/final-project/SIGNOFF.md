# Sign-off

Packet index: [README](README.md#the-packet)

## What I checked, and how
| Checked | How |
|---|---|
| Tests exist before code, and were not edited to fit | failing runs committed before code (`2b73bd9d`, `4838805c`); `git diff --stat -- tests` empty after each implementation; the one later edit is logged (DECISIONS 19) |
| The permission policy holds at the model, not only in our code | live probes: [evidence/03](evidence/03-tools-off-probe.txt), [evidence/07](evidence/07-mcp-probe.txt) |
| dev-02's answer key | read lines 13 and 15 myself before committing |
| The held-out sets were not tuned on | predictions and held-out sets committed before their runs; prompt v1 frozen (DECISIONS 11); v2 tuned on nothing |
| The gate binds decisions to what I saw | controlled failure A; 12 real decisions, each with its card hash |
| The premortem's failure is caught | controlled failure D, predicted first |
| Every flagged card | read each one and decided it myself ([docs/05](docs/05-gates.md)) |

## Not checked
- The answer keys of 16 of the 17 original incidents and all 10 of held-out set 2, beyond the pattern rules that compute them (only dev-02 was read by hand).
- Whether the keyword baseline is a fair, reasonably strong baseline; it is deliberately naive.
- Model behavior across days or model versions; each result is one run of 3 per incident.
- Any log longer than 108 lines, or any real production log.
- What Anthropic retains from the prompts under my college account.
- The service code beyond what the incidents show (including the pool timer, found only through dev-07).
- That `grep_log` helps on long logs: v2 mostly read whole logs.
- Every link's target in full, beyond the link checker and my reading (✍️ PAVAN: update after your link pass).

## What I am not claiming
- That it works on real incidents, other services, or other log formats.
- That v2 abstains better than v1 in general: the difference is one incident (abl-07).
- That 15/15 measures accuracy in general: two small held-out sets from one service.
- That the gate is tamper-proof.

## Signed or withheld
✍️ PAVAN: write **Signed** or **Withheld**, with one sentence of reason, your name and the date. *(Signing is
consistent with a "narrow" decision if you sign for the narrow use only.)*
