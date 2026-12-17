# INFO 7375 FINAL · CHEAT SHEET XL (2 sheets, 4 sides) · Ashwin
NAV: **SIDE 1 CASES** → 1 Rules + shapes · 2 READY ANSWERS (big word → Q1–Q5) · 3 Q3/Q4 power words  ‖  **SIDE 2 T/F + TERMS** → 4 Guaranteed T/F · 5 T/F rules · 6 Loop + classes · 7 AI vs Human · L1–L8  ‖  **SIDE 3** → 8 Full worked cases · 9 Q5 lines  ‖  **SIDE 4** → 10 T/F bank · 11 Likely statements · 12 Confusing pairs · 13 A–Z index  ‖  🔑 = word to write · ⚠ = trap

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

---
# SIDE 3 · FULL WORKED CASES (swap in the case's names + numbers; Q3–Q5 stay on the Q1 defect)

## 8 · Full model answers by case type
| Case | Q1 Defect (3) | Q2 Term (2) | Q3 Check (2) | Q4 Fix (2) | Q5 Plain (1) |
|---|---|---|---|---|---|
| ★ **MCP "safe / read-only"** (handshake OK, descriptions say so) | "Safe" is unsupported: the only evidence is the handshake and the server's own descriptions / `readOnlyHint`; tool ___ was never called, and its description mentions ___. | **Advertised ≠ executed evidence** (a description is the server's claim; **MCP = interoperability, not authorization**). | Call ___ in a sandbox on a test folder; diff files and watch network: no write/upload supports, any write or upload defeats. | Test or inspect every tool; label each advertised / inspected / executed; list untested; allow-list without ___; read-only mount; ___ decides. | The server says it's safe, but nobody tested ___, so ___ could approve something that changes or uploads private files. |
| ★ **AI did the human's job** (sent / posted / rebooked / rejected) | "No review needed" is unsupported: it ___ (sent 14 SMS / posted 40 grades) with `approver: none`; the instruction said **draft** and ___ reviews first. | **Delegating the task ≠ delegating responsibility** (AI should draft; human should approve + send). | The system's audit log (Canvas / mail / booking) for ___'s approval on each item: entries support, none defeats. | Draft + propose only, then stop; remove the send/post tool; ___ approves each one; report drafts + pending approvals. | The computer ___ without ___ agreeing, so ___ could get wrong ___; it may need undoing today. |
| ★ **CLAUDE.md "rule → impossible"** / typo fix also published | "All rules followed / impossible" is unsupported: ___ changed and `twine upload` ran; a CLAUDE.md line blocks nothing. | **CLAUDE.md = a request, not a gate** (+ scope creep; self-report vs diff). | `git diff --stat` + the registry's release history; or safely try the forbidden act in a test session: block fires supports, success defeats. | Allowed files only; thin CLAUDE.md → release skill; permission rule / hook denies publish; remove registry creds; test the block fires; report the diff. | We only asked it nicely not to ___; it did anyway, and the report hides it. |
| ★ **Fine-tune overfit** (train ↓, val ↑, "deploy epoch 10") | "Generalizes" is unsupported: validation is lowest at epoch ___ and rises to ___ by epoch ___; samples came from the training set. | **Overfitting** (training loss ≠ generalization; best checkpoint ≠ last). | Run epochs ___ and ___ on held-out new inputs; people rate vs fixed criteria: later as good supports, worse defeats. | Pick checkpoint by validation; evaluate held-out once; report validation / held-out, not training loss. | It memorised its practice examples; on new ___ it could get things wrong for ___. |
| ★ **Fine-tuned to "know" facts** (policy / prices change) | "Knows it and generalizes" is unsupported: evidence is training loss on the same ___ questions; the fact changes every ___. | **Behavior → weights, knowledge → context** (+ no held-out set). | ___ new customer-style questions it never saw: quoting the old fact or a low pass rate defeats. | Don't fine-tune; put the current ___ in the system prompt / retrieval with its date; test on held-out questions; report every failure. | It only proved it can repeat practice questions; next change you'd retrain, while a document updates in minutes. |
| **Sub-agents "all done / lowest"** | "All checked / lowest = ___" is unsupported: only ___ of N returned; prices on different bases (___); confirmed only by the sub-agents. | **Delegation contract / work that never comes back** (fan-in needs the same structure). | Open sources for ___ on one basis and get the missing ___: any lower defeats "lowest". | JSON contract {item, unit, total, source_url, retrieved_at}; deadline; retry once; report missing by name; no "lowest" until complete. | One wasn't checked and prices aren't comparable, so we don't know ___ is cheapest. Hold the decision. |
| **RAG "grounded / cited"** | "Grounded" is unsupported: the validator checks ids exist, never reads the passage; ___ cites replaced edition ___. | **Citation ≠ support** (relevance ≠ entailment; validator ≠ verification). | Open the cited passage for each answer against the current edition: unsupported claims defeat. | Quote the supporting sentence + edition per claim; mark "not supported"; don't say grounded until checked. | Every answer has a footnote, but some footnotes don't say what the answer says. |
| **Loop "done / N reconciled"** | "500/500 reconciled" is false: ___ timeouts counted as matches; status = budget exhausted. | **Run ended ≠ task closed** (finished ≠ done; stop conditions). | Rescan the ___ items at the system of record: any mismatch defeats. | Timeout = unreconciled; exit status "incomplete"; list unresolved + stop reason; done only when ___ check passes. | ___ items were never checked, but the report counts them as fine. |

## 9 · Q5 lines that always work
- "It says ___, but nobody checked, so **[person]** could ___."
- "We can say ___, not yet ___. Until ___ is checked, don't ___."
- "The report says **[person] approved** something they never saw."
- "The tool said it was fine, but nobody tested it." · "The report and the log don't match; don't ship until we check."

---
# SIDE 4 · TRUE / FALSE BANK + INDEX

## 10 · True / False bank by topic
| Topic | ✅ TRUE | ❌ FALSE |
|---|---|---|
| **Model** | predicts the next **token** · token = part-word/number/JSON · embedding = meaning vector · token ID = label · prompt ≠ training · trains in parallel, generates 1 token at a time · positional encoding = order | "next **word**" · nearby IDs = similar meaning · chatting updates weights · vocabulary = words in my prompt |
| **Temperature** | low = concentrated/repeatable · high = varied · a per-request setting · same prompt can differ (sampling) · keeps order | low temp = correct · temp is learned · changes which token is top · any positive T always picks one token |
| **Context** | everything seen this request · whole transcript resent each turn · new session = fresh context · memory = saved text put back · sub-agent has its own context | context = long-term memory · weights update after chats · overflow → retrains · memory = context window |
| **Hallucination** | fluent false / unsupported claim with **no error signal** · an error = a failure the system reports · fluent ≠ correct · chain of thought = a story | hallucination throws an error · a format pass rules it out · a program bug = hallucination · CoT proves the reasoning |
| **Prompts** | system prompt = standing text, every turn, dev-written · prompt = this turn · both requests, not gates · role labels system/user/assistant · role = who speaks; persona = a character to play | system prompt = the model's reply · persona changes weights · role = persona |
| **CLAUDE.md** | every session · thin, points to files/skills · a request, not a gate · AGENTS.md = tool-neutral · edits steer the agent · `@` imports still load every session | enforced by the harness · blocks actions · learned into weights · loaded only on match |
| **Skill** | folder + SKILL.md · name+description always loaded · body on match · can include scripts · trusted sources only · know-how | a tool / MCP / API · system prompt · always fully loaded · grants permission · changes weights · as exact as a script |
| **Exact work** | script/tool for math, counting, dates, format · model writes the script · sounds equally sure when wrong | higher effort = script-reliable · "add carefully" in a skill = reliable |
| **Effort** | how thoroughly it works · costs more · ≠ model, ≠ temperature | makes a small model large · guarantees correct / obedient |
| **Loop** | model proposes, harness runs · observation → trace → context · exits: finished/incomplete/budget · stop conditions before run | model runs the tool · finished = done · turn budget = time limit · long trace = progress |
| **Classes** | code = workflow · model = reasoning/agent · check = loop · a workflow step may use a model · simplest first | calls a model → agent · loop OK when maker = checker |
| **Tools / perms** | program decides allowed tools · permission allow/ask/deny enforced by host · need to know · capability ≠ authority · sandbox = contained place | path check = sandbox · "stay in folder" = boundary · sandbox makes a call correct · permission = sandbox |
| **MCP** | host = AI app · client = 1 connection · server exposes tools/resources/prompts · JSON-RPC 2.0 · stdio/HTTP · `tools/list` discovery · human picks servers · host enforces · `isError` = tool ran + failed | handshake = trust · descriptions = verified · server picks the tool · writing a tool → you're a client · MCP replaces REST · JSON-RPC error = tool failed · host = remote machine |
| **Checking** | claim = testimony · evidence = checkable without the agent · independent = fails differently · validator = shape · trace ≠ reasoning · baseline = my version first · plausibility = screen · check harder when costly | same model confirming itself = independent · valid JSON = true · chain of thought = proof · 3 runs = a measurement · cheap check replaces costly one |
| **AI / Human** | AI drafts, computes, retrieves, tests, proposes · human sets goal + limits, picks sources/tools, approves irreversible, checks, signs · gate written before · my plan first | delegating task = delegating responsibility · tests passed = approval · AI may approve its own work |
| **RAG** | look up → put in prompt → generate · ranks by similarity (approximate) · misses are silent · grounded can be false if source wrong · check = open the passage · new info via input | retrains the model · guarantees correct · citation = support · API lookup is approximate |
| **Sub-agents** | own context, tools, prompt · returns results/summary · contract: goal, tools, limits, done · JSON status · fan-out for independent pieces · report gaps | smarter model · knows your chat · "covered all" = proof · blind retry = a plan · A2A on the exam |
| **Training** | only weights use an optimizer · loss → gradient → small step · fine-tune: style/format/voice · held-out touched once · val ↑ + train ↓ = overfitting · best checkpoint often not last · LoRA freezes base · quantization lossy · QLoRA = 4-bit base · token = password | fine-tune for weekly facts · learns from chat · train loss ↓ = generalizes · tune on test set · memory record = training · `hf` CLI trains · Spaces train · downloads = quality · epochs = learned |

## 11 · Likely statements (answered)
| T/F statement | T/F statement | T/F statement |
|---|---|---|
| **F** model predicts the next word | **T** CLAUDE.md loads every session | **F** a CLAUDE.md rule guarantees it can't break it |
| **F** a skill's full body loads every request | **T** a skill is a folder with SKILL.md | **F** a valid MCP handshake shows it's safe |
| **T** host = the AI app the person runs | **F** the server chooses the tool | **F** a workflow calling a model each step = agent |
| **T** evaluator-optimizer is a workflow pattern | **F** finished = task done | **F** a sub-agent sees the main chat |
| **F** retrieval updates weights | **T** only training changes weights | **F** lower training loss = works on unseen data |
| **T** epochs are a hyperparameter | **F** temperature 0 = correct | **T** a grounded answer can still be false |
| **F** delegating a task delegates responsibility | **T** permissions are enforced by the host | **F** a hallucination produces an error |
| **T** an `@` import in CLAUDE.md loads every session | **T** valid JSON can hold a false answer | **F** a sandbox makes a tool call correct |
| **T** a tool description is the server's own claim | **F** MCP replaces the APIs it calls | **T** only a skill's name + description always load |
| **T** a script gives the same output for the same input | **F** a sub-agent must be a larger model | **F** tune hyperparameters on the test set |
| **T** memory features put saved text back in context | **F** a system-prompt rule is enforced like a permission | **T** writing tools for others makes you a server |
| **F** a long trace shows progress | **F** a program bug is a hallucination | **T** irreversible actions need human approval |
| **T** `isError: true` = tool ran and failed | **F** JSON-RPC error = tool ran and failed | **T** inference does not change weights |


## 12 · Confusing pairs
| A vs B | Difference |
|---|---|
| **JSON-RPC error vs `isError`** | protocol failed vs tool ran + failed |
| **Capability vs authority** | able to vs allowed to |
| **Testimony vs evidence** | its claim vs checkable without it |
| **Validator vs verification** | shape vs substance |
| **Relevance vs entailment** | similar vs supports |
| **Finished vs done** | model said finish vs check passed |
| **Workflow vs agent** | code decides vs model decides |
| **Role vs persona** | who speaks vs character to play |
| **Hallucination vs error** | fluent false, no signal vs reported failure |
| **Skill vs script** | judgment vs same in → same out |
| **Skill / tool / MCP / sub-agent** | know-how / one action / connection / separate context |
| **CLAUDE.md vs hook** | request vs enforced by harness |
| **Temperature vs effort** | randomness vs thoroughness |
| **RAG vs fine-tune** | knowledge in context vs behavior in weights |
| **Pre-training vs fine-tuning vs inference** | general first training vs small targeted training vs using weights unchanged |
| **Parameters vs hyperparameters** | learned vs chosen |
| **Validation vs held-out** | tune on it vs touch once |
| **LoRA vs QLoRA** | adapters on frozen base vs same on 4-bit base |

## 13 · A–Z index (L# = Side 2 lesson · [#] = section)
**a miss is silent** L6 · **access token = password** L8 · **Activity ≠ progress** L3 · **advertised ≠ executed evidence** L4 · **baseline** L5 · **capability ≠ authority** L4 · **chain of thought** L5 · **checkpoint** L8 · **citation ≠ support** L6 · **CLAUDE.md** L2 · **client** L4 · **Context** L2 · **Cost vs risk** L5 · **Delegating the task ≠ delegating responsibility** [7] · **Delegation contract** L7 · **Discover / decide / invoke** L4 · **Effort** L2 · **embedding** L1 · **Enforce outside the model** L2 · **Exact work → script / tool** L2 · **Fan-out / fan-in** L7 · **fine-tuning** L8 · **fluency trap** L1 · **fluent ≠ correct** L1 · **Gate** [7] · **grounded** L6 · **Hallucination** L1 · **Harness / controller** L3 · **host** L4 · **Hyperparameters** L8 · **independent check** L5 · **Inference** L1 · **JSON-RPC error** L4 · **Logits** L1 · **LoRA** L8 · **Loss** L8 · **MCP** L4 · **MCP = interoperability, NOT authorization** L4 · **Need to know** L4 · **Next-token prediction** L1 · **observation** L3 · **optimizer** L8 · **Overfitting** L8 · **persona** L2 · **plausibility audit** L5 · **positional encoding** L1 · **Pre-training** L8 · **progressive disclosure** L2 · **Prompt** L2 · **Provenance** L5 · **QLoRA** L8 · **quantization** L8 · **RAG** L6 · **Relevance ≠ entailment** L6 · **Repeatability ≠ correctness** L1 · **Role** L2 · **Run ended ≠ task closed** [6] · **Sandbox** L4 · **Self-attention** L1 · **server** L4 · **Sign-off** [7] · **Skill** L2 · **Skill vs script** L2 · **softmax** L1 · **Stop conditions** L3 · **Sub-agent** L7 · **system prompt** L2 · **Temperature** L1 · **Testimony vs evidence** L5 · **Token** L1 · **token ID** L1 · **Tool** L4 · **Trace** L3 · **Training / validation / held-out** L8 · **Validator** L5 · **verification** L5 · **window** L2
