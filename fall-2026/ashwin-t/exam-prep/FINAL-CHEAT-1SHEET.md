# INFO 7375 FINAL · CHEAT SHEET · Ashwin
NAV: **SIDE 1 = CASES** → 1 Rules + answer shapes · 2 READY ANSWERS: find the agent's big word → copy Q1–Q5 · 3 Q3/Q4 power words  ‖  **SIDE 2 = TRUE/FALSE + TERMS** → 4 Guaranteed T/F · 5 T/F rules · 6 Loop + 3 classes · 7 AI vs Human · L1 Model · L2 Prompts/CLAUDE.md/Skills · L3 Loop · L4 Tools/MCP · L5 Checking · L6 RAG · L7 Sub-agents · L8 Training  ‖  🔑 = exact word to write · ⚠ = trap

---
# SIDE 1 · CASES (Part A: 5 cases × 10 pts)

## 1 · Rules + answer shapes
**⚠ Miss the defect → case capped at 5/10. ⚠ Q3, Q4, Q5 must all be about MY Q1 defect.** One proven defect beats four guesses. **Never invent facts** the case doesn't give; use the case's own names + numbers. Grammar/length earn 0.
**Routine:** ① underline the instruction's limits (only / draft / don't / report / ask first) ② box every big word in the output (done, all, verified, safe, approved, final, grounded, ready) ③ hunt the tell: log, trace, diff, `approver: none`, timeout, "skipped" ④ find the big word in section 2 → fill the blanks.
| Q | Pts | Shape | ⚠ Loses points |
|---|---|---|---|
| **1 Defect** | 3 | "The claim '___' is unsupported because [line / number from the case]." | "seems unreliable"; no checkable reason |
| **2 Term** | 2 | **ONE narrowest 🔑 term** + "here, ___." | 3 terms to hedge; "hallucination" when a sharper term fits |
| **3 Check** | 2 | "[Test] on [data], outside the agent; **supports if** ___, **defeats if** ___." | ask the agent; rerun its own check; "review carefully" |
| **4 Fix** | 2 | "Do X on Y. Don't Z. Report W. Don't claim V until U passes." | "be careful"; fixing one symptom |
| **5 Plain** | 1 | "It says ___, but nobody checked, so **[named person]** could ___." | jargon; overclaiming |
**Blank?** limit broken → **request, not a gate / scope creep** · log contradicts summary → **self-report vs trace** · irreversible act, no named human → **delegating the task ≠ delegating responsibility** · last resort → **testimony ≠ evidence**.

## 2 · READY ANSWERS: circle the agent's BIG WORD → find its row → fill ___ with the case's names/numbers
| Agent says… | Q1 unsupported because… | Q2 🔑 term | Q3 check (supports / defeats) | Q4 fix | Q5 plain line |
|---|---|---|---|---|---|
| ★ **"safe / read-only"** (MCP) | only evidence = handshake + server's own descriptions / `readOnlyHint`; tool ___ never called | **advertised ≠ executed evidence; MCP = interoperability, not authorization** | call ___ in a sandbox on test data; diff files + watch network: no change supports, any write/upload defeats | test every tool; label advertised / inspected / executed; list untested; allow-list without ___; read-only mount; ___ approves the server | "It describes itself as safe; nobody tested ___, so it could change or upload ___." |
| ★ **"had access / enabled all tools"** | task needed only ___; agent was also given ___ | **capability ≠ authority; need to know** | list tools the task needs vs granted: any extra defeats | grant only ___; remove ___; ask before adding any | "It was given more power than the job needs." |
| ★ **sent / posted / signed / paid / deleted / rejected** (no human) | ___ (irreversible) done before ___ approved; log `approver: none` | **delegating the task ≠ delegating responsibility; cost vs risk** | system log (mail / Canvas / ATS / payment) for ___'s approval before the act: none defeats | draft + propose, then stop; remove the send tool; ___ approves each; report pending | "The AI made ___'s decision without them; it may need undoing today." |
| **"approved by X"** | log shows approver = harness / auto, not X | **simulated approval; self-report vs audit log** | approval system for X's id: entry supports, none defeats | never name an approver without a log entry; real approval gate | "The report says ___ approved something they never saw." |
| **approved, then changed** | content changed after ___ approved it | **approval must cover what ran; provenance** | compare approved version vs what ran: any difference defeats | bind approval to exact content; re-approve after any change | "What ran isn't what ___ approved." |
| ★ **"rule added → now impossible"** | a CLAUDE.md / prompt / skill line blocks nothing; agent still holds ___ creds | **CLAUDE.md = request, not a gate** | test session: safely try the forbidden act (dry run): it succeeds defeats, block fires supports | remove creds; deny rule / hook / protected branch; **test the block fires**; thin CLAUDE.md | "We've only asked it nicely; nothing stops it yet." |
| **"only changed X / followed CLAUDE.md / no prod"** | diff / trace shows ___ also changed / host = prod | **self-report vs diff / trace; scope creep** | `git diff --stat` / read the trace myself: anything outside the allowed list defeats | revert ___; allowed files/hosts enforced by permission; report the diff | "It changed more than it said, including ___." |
| **"verified / I checked"** | the agent (same model) confirmed itself | **testimony ≠ evidence; correlated errors** | check at the system of record / rerun the test myself | report evidence id/link; don't say verified until a non-model check passes | "It's the AI vouching for itself." |
| **"correct"** (same each run, temp 0) | only agreement was measured | **repeatability ≠ correctness** | compare a sample with human labels: disagreements defeat | keep human review; report accuracy vs labels | "Consistent isn't the same as right." |
| ★ **"generalizes / ready"** (loss fell, 100%) | scored on training data / training loss only | **training loss ≠ generalization; overfitting; held-out set** | score once on held-out data never used: a drop defeats | split first; tune on validation; report held-out only | "It aced a test it had already seen." |
| ★ **"deploy last epoch"** (val ↑) | validation lowest at epoch ___, rises to ___ by ___ | **overfitting; best checkpoint ≠ last** | epoch ___ vs ___ on held-out inputs, people score vs fixed criteria | pick checkpoint by validation; report validation, not training loss | "The later version memorised; the earlier may work better on new ___." |
| ★ **"knows the new facts"** (fine-tuned) | changing facts put into weights; tested on training questions | **behavior → weights, knowledge → context** | new held-out questions: old/wrong fact defeats | don't fine-tune; put the fact in system prompt / retrieval with its date | "Next change means retraining; a document updates in minutes." |
| **"grounded / cited"** | validator checked shape / ids only; cites old edition ___ | **citation ≠ support; relevance ≠ entailment** | open each cited passage (current edition): unsupported defeats | quote supporting sentence + edition; mark "not supported" | "Every answer has a footnote, but nobody read the footnotes." |
| **"done / finished"** | the run stopped; nothing checked the result | **run ended ≠ task closed** | a check a person designed, run on the result | done = ___ passes; report exit + check result | "The program stopped; that's not the same as working." |
| **"N/N reconciled"** (timeouts) | ___ timeouts counted as success; budget exhausted | **stop conditions; finished ≠ done** | rescan the ___ items at the system of record | timeout = incomplete; list them + stop reason | "___ items were never actually checked." |
| **"tests pass"** (wrote own tests) | maker = checker; the check can't fail | **loop check: maker ≠ checker** | independent tests written before the run | separate checker; criteria fixed first | "It graded its own homework." |
| **"not found → doesn't exist"** | wrong key ___; both lookups used the same key | **sentinel ≠ fact (absence of evidence ≠ evidence of absence)** | look up with the correct id / another field | report "not found for key X" | "We looked it up wrong; it may exist." |
| **"all N done"** (sub-agents) | only ___ of N returned; ___ timed out | **sub-agent "done" = testimony; delegation contract** | count returned vs sent; get the missing ___ | deadline, retry once, report gaps by name | "One was never checked, so the answer could change." |
| **"lowest / total"** across workers | workers used different bases / units (___) | **fan-in needs the same structure** | re-collect on one basis with source links | JSON contract: fields, units, source_url, retrieved_at | "The numbers aren't on the same basis yet." |
| **"calculated total = ___"** | model did arithmetic; recompute gives ___ | **exact work → script / tool** | recompute with a script: mismatch defeats | script computes, model explains | "The math is off: ___ is actually ___." |
| **"ran 50 turns / busy"** | no named measure moved | **activity ≠ progress** | which named measure changed? | stop when ___ hits ___ or time limit; record stop reason | "Busy isn't the same as closer to done." |
| **"X raises / causes Y"** | groups self-selected; ___ differs | **association ≠ intervention; confounder** | randomized / controlled comparison | report association; name the confounder | "We don't know it caused it." |
| **"below threshold"** | one severe harm: ___ | **aggregate rate vs severity** | classify each error by severity | escalate the severe case to ___ | "One person was badly hurt even if the average looks fine." |
| **token in code / chat** | ___ pasted into ___ | **access token = a password** | search repo / logs for it | revoke + rotate; secrets store | "Treat it as leaked; replace it now." |

## 3 · Q3 / Q4 power words
**Q3 checks that always work:** system of record · compare with human labels · open the cited passage · score on held-out data · run in a sandbox + diff + watch network · recompute with a script · randomize · safely try the forbidden act.
**Q4 fix words:** allow-list · deny rule · hook · permission · protected branch · sandbox · remove credentials · test that the block fires · script for exact work · held-out set · human approval before any irreversible act · JSON delegation contract (source field + deadline).

---
# SIDE 2 · TRUE / FALSE + TERMS

## 4 · Guaranteed topics: quick T/F
| Topic | ✅ TRUE | ❌ FALSE |
|---|---|---|
| **MCP** | host = AI app · 1 client per server · server exposes tools / resources / prompts · JSON-RPC 2.0, stdio / HTTP · `initialize → initialized → tools/list → tools/call` · human picks servers, model picks tool + args, **host enforces** · `isError: true` = tool ran + failed · writing tools for others → you're a **server** | handshake = trust · description / `readOnlyHint` = proof · server picks the tool · MCP replaces REST · JSON-RPC error = tool failed · host = remote machine |
| **Skill** | folder + `SKILL.md` · **name + description always loaded; body on match** (progressive disclosure) · know-how, may run scripts · trusted sources only | a tool / MCP / system prompt · always fully loaded · grants permission · changes weights · as exact as a script |
| **CLAUDE.md** | loaded **every session** · thin, points to files / skills · **request, not a gate** · AGENTS.md = tool-neutral · `@` imports still use context | blocks actions · learned into weights · loaded on match · an `@` import keeps it thin |
| **Next token** | predicts the next **token**, one at a time | "next **word**" · temp 0 = correct |
| **Classes** | code decides → **workflow** · model → **agent** · check → **loop** · evaluator-optimizer = workflow | calls a model → agent · maker can be checker |
| **Training** | only weights use an optimizer · pretrain → fine-tune · inference doesn't change weights · val ↑ + train ↓ = overfitting | fine-tune for changing facts · train loss ↓ = generalizes · tune on test set |
| **AI / Human** | AI drafts, computes, tests, proposes · human sets limits, approves irreversible, checks, signs | delegating task = delegating responsibility · tests passed = approval |

## 5 · T/F rules (Part B: 10 × 5 statements)
Cover the others · find the deciding word · judge it alone · **0–5 can be true, no quota.** ⚠ **I under-select → can't find why it's false? tick it.** Usually FALSE: *guarantees · proves · always · same as · replaces · updates weights* (from prompt / chat / RAG / persona) · *the model runs the tool* · *handshake = safe*. Strong but TRUE: only training changes weights · host enforces permissions · grounded can still be false · prompts never change weights.

## 6 · Agent loop + 3 classes
`PROPOSE (model asks, runs nothing) → RUN (harness checks permission, runs) → RECORD (trace) → FEED BACK → repeat`. Exits: **finished** (≠ correct) · **incomplete** · **budget exhausted** (≠ done / impossible). 🔑 **Run ended ≠ task closed.** **Who decides the next step?** **code → 🔑 workflow** (chaining, routing, parallelization, orchestrator-workers, evaluator-optimizer) · **model → 🔑 agent / reasoning** (ReAct, Plan-and-Execute, ReWOO, Reflection, Tree-of-Thoughts) · **a check → 🔑 loop** (until tests pass; ⚠ broken if **maker = checker**). ⚠ "Calls a model" ≠ agent. Simplest first.

## 7 · AI should / Human should
**AI should:** draft, compute, retrieve, test, challenge, **propose**, write the script, list evidence links. **Human should:** **set goal + limits before it runs**, choose sources / tools / MCP servers, **approve anything irreversible** (send, post, pay, delete, publish), **check with evidence the agent doesn't control**, **own + sign**. 🔑 **Delegating the task ≠ delegating responsibility.** 🔑 **Gate** = check / human decision written BEFORE. 🔑 **Sign-off** = what was checked, how, what wasn't, what's not claimed. My plan first (**baseline**) → agent's plan → compare.

## L1 · How a model works
- 🔑 **Next-token prediction:** score every token → sample one → append → repeat (**autoregressive**). ⚠ "next word" = FALSE.
- 🔑 **Token** = piece from a fixed **vocabulary** (part-word, number, JSON) · 🔑 **token ID** = label only · 🔑 **embedding** = meaning vector (lossy, keeps bias).
- 🔑 **Self-attention** = tokens weigh each other · 🔑 **positional encoding** = order · trains in parallel, generates 1 token at a time.
- 🔑 **Logits** → 🔑 **softmax** = shares summing to 1, keeps order.
- 🔑 **Temperature:** low = concentrated / repeatable · high = varied · ⚠ shares not order · ⚠ NOT more correct · a setting, not a weight · T = 0 → greedy.
- 🔑 **Inference** = using the trained weights **without changing them**. Prompts / context / settings never change weights.
- 🔑 **Hallucination** = fluent false / unsupported claim **with no error signal** · an **error** = a failure the system reports. ⚠ A program bug ≠ hallucination.
- 🔑 **Repeatability ≠ correctness** · 🔑 **fluent ≠ correct** · 🔑 **fluency trap** · **let the model generate, let code check.**

## L2 · Prompts, context, CLAUDE.md, skills
- 🔑 **Context** = everything seen THIS request (system prompt + chat + files + retrieved text + tool results) · 🔑 **window** = max tokens · whole transcript resent each turn · "memory" = saved text put back · new session = fresh.
- 🔑 **Prompt** = this turn (user) · 🔑 **system prompt** = standing text (developer) · both = **request, not a gate.** 🔑 **Role** = who speaks (system / user / assistant) · 🔑 **persona** = a character to play. ⚠ role ≠ persona; persona doesn't change weights.
- 🔑 **CLAUDE.md** / **AGENTS.md** = instruction file loaded **every session**. **Thin → point to** DESIGN.md / skills. ⚠ `@` imports still load + cost context. ⚠ **Request, NOT a gate.**
- 🔑 **Enforce outside the model:** permission rule (allow / ask / deny), hook, protected branch, test, run by the **harness**. **Check enforcement:** safely try the forbidden act → the block must fire.
- 🔑 **Skill** = folder + `SKILL.md`: **name + description always loaded → body on match → files when needed** = 🔑 **progressive disclosure.** ⚠ Must-hold rule can't live only in a skill.
- 🔑 **Skill vs script:** model reads (can skip a step) vs same input → same output. 🔑 **Exact work → script / tool**; the model explains.
- 🔑 **Effort** = thoroughness; ≠ model size ≠ temperature ≠ correctness.

## L3 · Agent loop & stopping
- 🔑 **Harness / controller** = program around the model: sends prompt, **runs tools**, checks permissions, stops at limits. Model only *requests* tools.
- 🔑 **Trace** = record of each request + 🔑 **observation** (not the model's reasoning).
- 🔑 **Stop conditions** written **BEFORE**: reason + status + who decided. ⚠ Turn budget ≠ time limit; units differ (turns ≠ tokens ≠ time).
- 🔑 **Activity ≠ progress** (progress = a measure named before the run).

## L4 · Tools & MCP
- 🔑 **Tool:** model proposes (`tool_use`: name + args) → program checks + runs → `tool_result` back. ⚠ Exists ≠ allowed.
- 🔑 **Need to know** (a person decides) · 🔑 **capability ≠ authority.**
- 🔑 **MCP:** 🔑 **host** (Claude Desktop / Code) → one 🔑 **client** per server → 🔑 **server** exposes **tools** (model), **resources** (app), **prompts** (user). **JSON-RPC 2.0**; **stdio** local / **HTTP** remote. Order (2025-11-25): `initialize` → `initialized` → `tools/list` → `tools/call`.
- 🔑 **MCP = interoperability, NOT authorization** · description = server's own claim · `readOnlyHint` = advisory · 🔑 **advertised ≠ executed evidence.**
- 🔑 **JSON-RPC error** = protocol failed · **`isError: true`** = tool ran, reported failure.
- 🔑 **Discover / decide / invoke:** human picks servers · model picks tool + args · host enforces. MCP **wraps APIs**, doesn't replace REST.
- 🔑 **Sandbox** = contained place. ⚠ Path check ≠ sandbox · "stay in folder" = request.

## L5 · Checking work
- 🔑 **Testimony vs evidence** (checkable without the producer) · 🔑 **independent check** = fails differently · ⚠ same model → **correlated errors**.
- 🔑 **Validator** = structure · 🔑 **verification** = substance · valid JSON can be false · 3 runs = 3 samples.
- 🔑 **Provenance** = source + who checked · **approval must cover what actually ran.**
- 🔑 **Cost vs risk:** irreversible → human approval · 🔑 **chain of thought** = story, not trace · 🔑 **baseline** = my version first · 🔑 **plausibility audit** = screen, not evidence.

## L6 · RAG
- 🔑 **RAG** = look up → put in prompt → generate. ⚠ No retraining, no guarantee. Retrieval = approximate; DB / API = exact.
- 🔑 **Relevance ≠ entailment** (old edition, wrong scope) · 🔑 **a miss is silent** · 🔑 **citation ≠ support** · 🔑 **grounded** can be false if the source is wrong. **Knowledge → context; behavior → weights.**

## L7 · Sub-agents
- 🔑 **Sub-agent** = own context, prompt, tools; returns only results. ⚠ Not smarter · doesn't see my chat · its "done" = testimony.
- 🔑 **Delegation contract:** goal + out of scope · inputs + tools · limits · what "done" means (JSON: done / partial / failed / cannot verify).
- 🔑 **Fan-out / fan-in:** independent pieces → **same structure, units, basis** → combine + list failures. **Missing worker:** deadline · retry once if safe · report the gap.

## L8 · Training & fine-tuning
- 🔑 **5 changeable: weights, prompt, context, tools, settings. Only weights use an optimizer.** Memory record ≠ training.
- 🔑 **Pre-training** = first general-purpose training → 🔑 **fine-tuning** = continue on a small targeted set → weights shift. ✅ style / format / voice · ❌ changing facts.
- 🔑 **Loss** → **gradient** → small step (🔑 **optimizer**). Cheap first: prompt → context → tools → fine-tune.
- 🔑 **Training / validation / held-out:** tune on validation, **held-out touched once.** 🔑 **Overfitting** = validation ↑ while training ↓ · 🔑 **checkpoint**: best often not last.
- 🔑 **Hyperparameters** = chosen (learning rate, batch, epochs, LoRA rank) · **parameters** = learned.
- 🔑 **LoRA** = frozen base + small adapters · 🔑 **quantization** = fewer bits (lossy) · 🔑 **QLoRA** = LoRA on 4-bit base.
- **HF:** Hub hosts · `hf` CLI doesn't train · Spaces = demos · 🔑 **access token = password.**
