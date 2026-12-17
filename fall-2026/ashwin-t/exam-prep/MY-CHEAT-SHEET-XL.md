# INFO 7375 FINAL: CHEAT SHEET XL (Ashwin) · 2 sheets, 4 sides
`#n` = professor's cheat-sheet item · 🔑 = exact term to WRITE (Q2 = 2 pts) · ⚠ = trap
**PAGES:** 1 = how to answer · 2 = terms L1–L8 · 3 = solved cases · 4 = true/false bank + A–Z index. **INDEX → where to look:** a guaranteed topic? → **★ table** · writing a case answer? → **§2 frames** · can't find the defect? → **§3 defect finder** · MA question? → **§4** + the topic's L-section · loop / class question → **§5** · AI vs Human → **§6** · a term's meaning → **Side 2: L1 model · L2 prompts/CLAUDE.md/skills · L3 loop · L4 tools/MCP · L5 checking · L6 RAG · L7 sub-agents · L8 training**

---
# SIDE 1: HOW TO ANSWER

## 1. Exam map
| Part | What | Points | Time |
|---|---|---|---|
| A | 5 cases × 5 questions | 50 | ~half the time |
| B | 10 MA questions × 5 statements, each T/F, 1 pt per statement | 50 | the other half |
**Guaranteed topics:** MCP case + MCP MA · AI-should/Human-should case · "what is a skill" MA · workflow vs agent / pattern class · CLAUDE.md/AGENTS.md · fine-tuning/training · next token (not word).

## ★ GUARANTEED QUESTIONS (case answers → §3 by the agent's big word)
| ★ Topic | Must-know TRUE | Usually FALSE ⚠ |
|---|---|---|
| **MCP** (case + MA) | host = the AI app; client = 1 connection/server; server exposes tools/resources/prompts; JSON-RPC 2.0, stdio/HTTP; `initialize → initialized → tools/list → tools/call`; human picks servers, model picks tool+args, host enforces | handshake = trust · description/`readOnlyHint` = proof · server chooses the tool · MCP replaces REST/APIs · host = remote machine |
| **AI vs Human** (case) | AI **drafts, computes, retrieves, tests, challenges, proposes** · Human **sets goal + limits, chooses sources/tools, approves irreversible acts (send, publish, pay, delete), checks with evidence the agent doesn't control, owns + signs** | "AI approved / verified itself" · delegating the task = delegating responsibility · tests passed = approval |
| **Skill** (MA) | folder with `SKILL.md`; **name + description always loaded**, body when matched, files when needed (**progressive disclosure**); know-how, may call tools; trusted sources only | a skill is a tool / MCP / API / system prompt · always fully loaded · changes weights · grants permission · as exact as a script |
| **Workflow vs agent / class** | who decides the next step: **code = workflow · model = reasoning/agent · check = loop**; simplest first | calls a model → agent · fixed order = agent · loop check is fine when maker = checker |
| **CLAUDE.md / AGENTS.md** | loaded **every session**; **thin**, points to DESIGN.md / skills; **a request, not a gate**; review edits like code | a CLAUDE.md line guarantees/blocks · learned into weights · loaded only on match |
| **Fine-tuning / training** | changes **weights** with an optimizer (loss → gradient → small step); good for **style, format, narrow skill**; check on **held-out** data; RAG = what it sees this turn | fine-tuning adds fresh facts well · learns from chat · low training loss = generalizes · prompt/system-prompt edit = training |
| **Next token** (MA) | predicts the next **token** (part-word, number, JSON), autoregressive | "next **word**" · temperature 0 = correct · prompt changes weights |

## 2. Case routine: answer each Q this way
Read in this order: **instruction** (underline the verbs and limits) → **output** (box every "done / all / passed / safe / verified / ready / correct" and every number) → ask *what evidence backs each box?*

| Q | Pts | Write this | ⚠ Loses points |
|---|---|---|---|
| **1 Defect** | 3 | "The claim '___' is unsupported because [fact from the case: a line, number, log entry]." | a vague reason ("seems off"). **Miss the flaw → case capped at 5/10** |
| **2 Term** | 2 | **ONE 🔑 term** (the narrowest) + one line on how it applies | listing 3 terms to hedge; "hallucination" when a sharper term fits |
| **3 Check** | 2 | "[Test] on [data]; **supports if** ___, **defeats if** ___." | "ask the agent", "review carefully", "run it again" |
| **4 Fix** | 2 | "Do X on Y; don't Z; report W; don't claim V until ___." | scolding ("be careful") instead of an instruction |
| **5 Plain** | 1 | 2 sentences, no jargon: what's wrong + what could happen **to [named person]** | jargon, no consequence |

## 3. Defect finder: circle the agent's BIG WORD → find its row → write Q1–Q4
**How:** ① Circle the strongest word in the output (verified, approved, safe, correct…). ② Find that word in column 1. ③ Q1 = why the case facts don't back that word · Q2 = the 🔑 term · Q3 = the check · Q4 = the fix.
| Agent's output says… | 🔑 Term (Q2) | Check from OUTSIDE the agent (Q3) | Fix (Q4) |
|---|---|---|---|
| **"verified / I checked / double-checked"** | **testimony ≠ evidence**; a model checking itself = **correlated errors** | look it up at the system of record; rerun the test yourself | "report the evidence link/id; don't say verified until a non-model check passes" |
| **"approved by X"** | **simulated approval; self-report vs audit log** | read the harness approval log; ask X | "propose only; act after X approves in the system; report the log entry" |
| **"decided / rejected / sent / deleted / paid"** (no human) | **delegating the task ≠ delegating responsibility; cost vs risk** | did a named human approve this irreversible act? | "draft + propose; [named person] approves before any send/delete/pay" |
| **"safe / read-only / trusted"** (MCP, tool) | **advertised ≠ executed evidence; MCP = interoperability, not authorization** | run it in a sandbox, diff files before/after; read the source | "label advertised/inspected/executed; allow-list; read-only mount; human approves server" |
| **"had access / could do it"** (more power than needed) | **capability ≠ authority; need to know** | which tools/creds did the task actually need? | "grant only [X]; remove [Y]; ask before anything else" |
| **"only changed X / followed CLAUDE.md / in scope"** | **self-report vs diff/trace; scope creep; CLAUDE.md = request, not a gate** | read `git diff --stat` / the trace (which host, which file) | "allowed files: …; enforce with permission rule / hook / no prod creds; report the diff" |
| **"correct / reliable"** because the same each run | **repeatability ≠ correctness** | compare with human labels on a sample | "report accuracy vs human labels, list disagreements" |
| **"accurate / generalizes / ready"** (training data, loss fell) | **training accuracy/loss ≠ generalization; overfitting; held-out set** | score once on held-out data it never saw | "split first; tune on validation; report held-out only" |
| **"grounded / cited / traceable / backed by the source"** | **citation ≠ support; relevance ≠ entailment** (old edition, wrong scope); **format validity ≠ groundedness** | open each cited passage: right edition/date/scope, says the claim? | "quote the supporting sentence + edition; 'not supported' if none; don't say grounded until checked" |
| **"done / finished / fixed"** | **finished ≠ done** (run ended ≠ task closed) | rerun the tests / check the final state yourself | "done = [check] passes, run by the controller; report the check result" |
| **"not found → doesn't exist"** | **sentinel value ≠ fact** (bad key, same bad key ≠ independent) | look up with the right id format | "retry with ORD-…; report 'not found for key X', not 'doesn't exist'" |
| **"tests pass"** but it wrote the tests / loop until pass | **maker = checker** (loop check can't fail) | independent tests / a different checker | "separate checker, fixed criteria written before the run" |
| **"stopped after N turns / ran 50 turns"** | **stop conditions written before the run; activity ≠ progress; wrong budget unit** | which measure moved? was the stop reason recorded? | "stop when [measure] hits [value] or [time] limit; record the stop reason" |
| **"raises / improves / causes"** | **association ≠ intervention; confounder** | randomized trial / controlled comparison | "report association only; name confounders" |
| **"below threshold / only 1.5%"** | **aggregate rate vs severity** | classify each error by severity | "escalate any severe case to the incident contact" |
| **sub-agent: "found all / done"** | **testimony; delegation contract defines done** | check results vs what it doesn't control | "contract: goal, tools, limits, done = …; report gaps" |

## 4. MA routine (Part B)
1. Cover the other statements. 2. Find the deciding word (term, or always / only / guarantees / never). 3. Judge it **alone**. 4. **No quota: 0–5 can be true.**
⚠ **My habit: under-selecting.** If I can't find a reason it's false → tick it. In the practice papers, most questions had 3–4 true.
Usually FALSE: "guarantees", "proves", "same thing as", "retrains/updates weights" (from a prompt), "the model runs the tool".

## 5. Agent loop + 3 classes (#8, #54, #56) ✅
**Agent = a language model in a loop that can act.** One turn:
`1 PROPOSE (model asks; runs nothing) → 2 RUN (controller/harness checks it's allowed, runs it) → 3 OBSERVE & RECORD (observation → trace) → 4 FEED BACK into context → repeat`
| Exit | Shows | ⚠ Does NOT show |
|---|---|---|
| **Finished** | the model sent "finish" | that the answer is right / the task is done |
| **Incomplete** | no next action before the budget ran out | done, or impossible |
| **Budget exhausted** | every allowed turn used | work finished |
**3 jobs:** model **proposes** · controller **runs, records, stops** · a person (or a check a person designed) **judges**. 🔑 **Run ended ≠ task closed** (**finished ≠ done**).
| Class: who decides the next step? | Spot it | Weak at | Example names (recognize only) |
|---|---|---|---|
| 🔑 **Workflow** = the **code** | fixed steps in code; a model may DO steps | only planned cases | chaining, routing, parallelization, orchestrator-workers, evaluator-optimizer |
| 🔑 **Reasoning (agent)** = the **model** | the model picks the next tool/step each turn | hard to predict/test | ReAct, Plan-and-Execute, ReWOO, Reflection, Tree-of-Thoughts |
| 🔑 **Loop check** = a **check** | repeat until a real check passes | ⚠ the check can't fail, or **maker = checker** | burn-down, change-with-proof, maker≠checker, replay-until-clean |
⚠ **"Calls a model" ≠ agent.** Simplest first: one call → workflow → agent.
## 6. AI should / Human should (#6, #49) ✅ *(big part of the exam)*
| **AI should** | **Human should** |
|---|---|
| draft, compute, retrieve, search, test, challenge, **propose** | **set the goal + limits** (decide before it runs = **conduct**) |
| write the script that does exact work | **choose sources, tools, MCP servers** |
| draft the sign-off's words | **approve anything irreversible**: send, publish, pay, delete |
| list what it did + evidence links | **check with evidence the agent doesn't control** (= **check**) |
| | **own + sign the result** (= **drive**); write the sign-off content from their own record |
🔑 **Delegating the task ≠ delegating the responsibility.** Once you let AI decide and you sign → it's yours.
🔑 **Gate** = a check or human decision an output must pass, **written BEFORE** you ask. 🔑 **Sign-off** = what was checked, how, what wasn't, what's not claimed, signed/withheld.
**Order: my plan first (= baseline) → the agent's plan (Plan Mode) → compare → look into every difference → before any file changes.** People appear in the plan as **named steps**.
**Case cues:** "approved by X" with no log entry · AI decided reject/hire/send/delete alone · "verified" by the agent itself · the human only "read the summary".

---
# SIDE 2: TERMS THAT DECIDE ANSWERS

## L1 · How a model works (#1–5, #9, #36) ✅
- 🔑 **Next-token prediction:** scores every token → samples one → appends → repeats (**autoregressive**). ⚠ **"Next WORD" = FALSE.**
- 🔑 **Token** = a piece of text from a fixed **vocabulary** (word / part-word / number / JSON). Tokens are decoded into text.
- 🔑 **Token ID** = a label only (nearby IDs ≠ similar meaning). 🔑 **Embedding** = a vector of numbers carrying meaning; similar contexts sit close (Labrador ≈ sheepdog). Lossy, keeps biases.
- 🔑 **Self-attention** = each token weighs the others (context) · 🔑 **positional encoding** = word order · **feed-forward** = turns it into predictions. Trains in parallel, generates 1 token at a time.
- 🔑 **Logits** = raw scores → 🔑 **softmax** = % summing to 1; keeps the order; every token > 0.
- 🔑 **Temperature** divides scores before softmax. **Low** = concentrated, repeatable (scores 1,2,3 → top ≈ 87% at T 0.5) · **High** = flat, varied (≈ 51% at T 2).
  - ⚠ Changes **shares, never order** · ⚠ **does NOT make it more correct** (concentration ≠ truth) · a per-request **setting, not a weight** · T = 0 → API takes the top token (**greedy**).
- 🔑 **Sampling** → same prompt, different answers.
- 🔑 **Repeatability ≠ correctness:** same answer each time says nothing about truth. Check against human labels.
- 🔑 **Program vs language model:** rules, exact vs likely text. **Let the model generate, let code check.**
- 🔑 **Fluent ≠ correct** · 🔑 **fluency trap** (smooth → you trust it and your own check) · a green format check = **the shape passed**.
- 🔑 **Falsifiable:** "better" means nothing without a stated test.
- 🔑 **A prompt / context / setting never changes the weights.** Only training does.

## L2 · Prompts, context, CLAUDE.md, skills (#38, #43, #45–48, #51, #53) ✅
- 🔑 **Context** = everything the model sees THIS request: system prompt + chat so far + files/pastes + retrieved passages + tool results. 🔑 **Context window** = the max, in tokens. **No memory between turns**: the whole transcript is resent each turn; "memory" features = saved text put back in. More ≠ better (cost, distraction, leaks). A sub-agent has its OWN context.
- 🔑 **Prompt** = this turn, written by the user · 🔑 **system prompt** = standing text, written by the developer, resent every turn, usually hidden. **Both = a request, not a gate.** Changing either ≠ changing weights.
- 🔑 **CLAUDE.md** (Claude Code) / **AGENTS.md** (tool-neutral) = **instruction file**, loaded **at the start of every session** (fresh context, no project memory). Holds scope, constraints, the check to run. **Keep it THIN → point to** DESIGN.md / FIGMA.md / skills (it costs context on EVERY task). ⚠ **Context, a request, NOT a gate.** Whoever edits it steers the agent → review it like code.
- 🔑 **Enforce = outside the model:** **permission rule** (allow / ask / deny), **hook**, **test**, **protected branch**, run by the **harness**. ⚠ Tests passed ≠ human approved.
- 🔑 **Skill** = folder with `SKILL.md` (+ optional scripts/templates). **name + description always loaded (~100 tokens); body loads only when the request matches; extra files when needed** = 🔑 **progressive disclosure**. NOT a tool, NOT MCP, NOT a system prompt, NOT training. Can run code → trusted sources only.
- **Tool vs skill vs MCP:** 🔑 **tool** = an action the program runs (function + schema; model proposes `tool_use`, harness runs) · **skill** = know-how (may tell Claude to use tools) · **MCP** = connection to outside systems.
- 🔑 **System prompt vs skill = always loaded vs loaded when needed.** Every request → system prompt / CLAUDE.md (short). One kind of task → skill (can be long). ⚠ A skill isn't always on → a must-hold rule can't live only in a skill.
- 🔑 **Skill vs script:** skill = the model reads it (judgment, messy input; can skip a step) · **script** = same input → same output, testable. "Match specificity to fragility": narrow bridge → script; open field → skill. ⚠ "Add carefully" in a skill ≠ script reliability.
- 🔑 **Exact work → scripts/tools** (math, counting, dates, sorting, format checks). "Route deterministic work out of the stochastic layers." The model sounds equally sure when wrong.
- 🔑 **Effort** = how thoroughly Claude works (low → max: more possibilities, tool calls, edge cases). ≠ **model** (doesn't make a bigger model) ≠ **temperature** (randomness of token choice). Costs more; not automatically better. ⚠ Effort ≠ correctness or obedience.
## L3 · Agent loop & stopping (#8, #25, #32, #34, #42, #54, #56) ✅ (loop + classes on Side 1 §5)
- 🔑 **Harness / controller** = the program around the model: sends the prompt, **runs the tools**, checks permissions, feeds results back, stops at a limit (Claude Code is one). The model only produces text, incl. a *request* for a tool call.
- 🔑 **Trace** = the record of each turn (action + observation). 🔑 **Observation** = what came back.
- 🔑 **Stop conditions** = written **BEFORE** the run: each reason it ends + status + who decided. Defects: no stop · **turn budget as the only stop** (spends every turn on repeats) · **wrong budget unit** (turns ≠ tool calls ≠ tokens ≠ **time**) · "finished" read as success · stop reason not recorded.
- 🔑 **A turn budget is not a time limit**: it can't interrupt a slow tool → time needs a separate control (latency = end − start).
- 🔑 **Activity ≠ progress:** activity = turns / tool calls / log lines; progress = movement toward the goal by **a measure named before the run** (e.g. failing tests 5→2→0). A long trace ≠ progress.
- A loop earns its place only when the next action depends on what the last one found.
- **Workflow vs agent** example: a résumé screener calling a model 4× in a fixed order = **workflow**. The model deciding reject/shortlist + emailing the candidate = **agent** (and what it's *allowed* to do is a separate question).
## L4 · Tools & MCP (#11, #13–16, #39, #40) ✅ *(guaranteed case + MA)*
- 🔑 **Tool** = an action or info source the **program** makes available (and decides which are allowed). **Model proposes** (name + args) → **program checks, runs, returns the result as evidence.** Don't rewrite the wheel: use an existing good tool. ⚠ A tool that exists ≠ allowed for this task.
- 🔑 **Need to know:** give only the info + tools the task needs (less to leak, less damage, less clutter). **A person decides** what the task needs. 🔑 **Capability ≠ authority** (able to ≠ allowed to). Write access to a read-only job = **the grant is the failure**, made before anything ran.
- 🔑 **MCP (Model Context Protocol)** = open standard connecting an AI app to tools/data. 🔑 **Host** = the AI app the person runs (Claude Desktop/Code) → creates one 🔑 **client** per server connection → 🔑 **server** = the program exposing **tools** (model-controlled), **resources** (application-controlled), **prompts** (user-controlled). Messages = **JSON-RPC 2.0**; local = **stdio**, remote = **HTTP**.
- **Order (version 2025-11-25):** `initialize` → `initialized` notification → `tools/list` → `tools/call`. A request made too early is rejected. Name the version.
- 🔑 **MCP = interoperability, NOT authorization.** A valid handshake ≠ trust. A tool **description = the server's own claim** (and text the model reads → can steer it). `readOnlyHint` = **advisory**. 🔑 **Advertised ≠ executed/inspected evidence.**
- 🔑 **JSON-RPC error** = the protocol failed · **`isError: true`** = the tool ran and reported a failure.
- 🔑 **Discover / decide / invoke:** MCP standardizes **discovery** (`tools/list`; tools newer than training) + **invocation**. **Human** chooses servers + allowed tools + when to ask · **agent** picks tool, args, order · **host enforces** the human's policy. ⚠ The server does NOT choose the tool. A signature = who sent it, not that it's correct.
- 🔑 **API** = any agreed way for programs to talk · **REST** = a web-API style (URLs + HTTP verbs, stateless, JSON) · **function calling** = how a model *asks* for a tool (something still runs it) · **MCP** = standard way to discover + run tools; servers usually **wrap APIs** → doesn't replace REST/function calling. MCP costs: descriptions use context, more code to trust, the standard changes. With a shell, a **CLI** is often simpler.
- 🔑 **Sandbox** = a contained place to act without reaching anything that matters. Use it when the action is **destructive/irreversible, not yours, or unvetted**. ⚠ **A path check ≠ a sandbox** (it judges a target, doesn't contain the agent). ⚠ "Stay in this folder" = a request, not a boundary. Smallest capability first, sandbox second, a person signs before results go real. Don't claim "sandboxed" without evidence.
- **MCP case check (Q3):** run the tool in a sandbox and diff files before/after, or read its source · **fix (Q4):** label findings advertised/inspected/executed, host allow-list, read-only mount, a human approves the server.
## L5 · Checking work (#7, #10, #30, #31, #33, #35, #37, #41, #44, #50) ✅ (AI/Human on Side 1 §6)
- 🔑 **Format validity ≠ factual validity:** valid JSON can hold a false answer. **3 runs of one prompt = 3 samples, not a measurement.**
- 🔑 **Testimony vs evidence:** the agent's claim ("I saved the file", "I checked") = **testimony**. **Evidence** = what a checker confirms **without going through the producer** (lookup at the system of record, re-run test, source location). An agent's receipt = an artifact it controls until checked at the payment system.
- 🔑 **Independent check** = **fails differently** from what it checks. ⚠ Same kind of model confirming itself → **correlated errors**. Audit a generative claim with a **non-generative** tool (code, lookup).
- 🔑 **Observability / trace:** the agent sees only its context; **you see only the trace you kept**. ⚠ A trace ≠ the model's reasoning ≠ its own account ≠ proof the action worked/was allowed (unless target + result + authority were recorded). Listing the folder before/after beats the agent's report.
- 🔑 **Provenance** = where it came from + who checked it. Gaps: a claim without its source · an action without its record · an approval without what it covered.
- 🔑 **Cost vs risk:** check harder when wrong is costly. Ask: cheap to verify? cost of wrong? tail case? **reversible?** leaves a trail? Reversible + low stakes → cheap auto check; **irreversible/external → human approval**. A cheap check passing ≠ replaces the costly one.
- 🔑 **Chain of thought** = a **story, not a trace** (fluent, can be wrong). Ask for a short explanation + cited evidence. A readable plan = a public action contract.
- 🔑 **Baseline** = **my own version first**, to measure Claude's against; also a starting prompt you change one thing from.
- 🔑 **Plausibility audit** = before verifying, from your own knowledge, **no source consulted** → decides what to verify. **A screen, not evidence.** Weakest against fluent model output.
- 🔑 **Validator (course sense)** = checks **structure** against a contract (fields, types, allowed values); passes meaningless content with the right shape. 🔑 **Verification** = does the **substance** hold, using something **outside the producer** (test run, reference, recompute, read-back). (Engineering sense: verification = built it right; validation = built the right thing; say which you mean.)
- 🔑 **Results you can verify:** each item **links to its source**. "Did it exist?" ≠ "does it still exist?" A page that loads can still say "closed" → read it. Keep visible: results + evidence + **search logic**.
## L6 · Retrieval / RAG (#12, #18, #22) ✅
- 🔑 **RAG** = **look up** relevant passages → **put them in the prompt** → generate. ⚠ **Does NOT retrain** (weights unchanged). ⚠ **Does NOT guarantee correct answers.**
- Retrieval **ranks by similarity** → **approximate** (can miss or mis-rank). An **API / database lookup = exact**. Exact, private, current facts → system of record.
- 🔑 **Relevance ≠ entailment:** *similar* ≠ *supports*. Wrong-fact routes: **old edition**, **wrong scope** (wrong country/plan/people), a passage that only **shares the words** · 🔑 **a miss is silent** (the answer never shows what wasn't retrieved) · the model **misreads the right passage** or claims more than it says.
- 🔑 **Citation ≠ support:** a citation *claims* a link; it doesn't show the source says it. **Check = open the cited passage; confirm it says the claim for the right date, scope, people.**
- 🔑 **Grounded** = claims supported by the supplied sources. ⚠ A grounded answer can still be **false if the source is wrong**. Checked by comparing each claim with the passages.
- 🔑 **New info reaches a model through its INPUT** (paste, screenshot, search, fetched page, retrieval, tool). **None changes the weights.** Training data = a large *filtered* slice up to a **cutoff**, not "the entire internet". A site can block the crawler. **A person chooses the sources.**
- RAG vs fine-tune: **knowledge → context (RAG: cite + update instantly); behavior → weights.** (L8)
- **RAG case:** "grounded/traceable" claimed from valid JSON + existing ids → **format validity ≠ groundedness; citation ≠ support** → open each cited passage, count claims it actually entails → "for each claim quote the supporting sentence; mark 'not supported' when none; don't say grounded until checked".
## L7 · Sub-agents & delegation (#17, #52, #55) ✅
- 🔑 **Sub-agent** = a separate assistant given a **whole sub-task**; runs in **its OWN context window**, own system prompt, tools, permissions, own loop; sends back **only results/summary**. Why: keep the main context clean, limit tools, focused prompt, cheaper/faster model. ⚠ NOT a smarter model (can be the same one) · ⚠ **doesn't know your conversation** (vague hand-off → vague result) · ⚠ its "found everything" = **testimony** · ⚠ not A2A.
- **Tool vs skill vs sub-agent vs MCP:** 🔑 **tool** = one action, result enters the caller's context · **skill** = instructions the SAME agent reads on match · **sub-agent** = another agent, whole sub-task, **separate context** · **MCP** = a **connection** to tools/data, not a context.
- 🔑 **Identity vs authorization vs correctness:** who is it? · may it have this task/info? · did it do it right (**only evidence answers**).
- 🔑 **Delegation contract** = written BEFORE the run: **goal + out of scope · inputs + allowed tools · limits (time, budget, permissions) · what "done" means**. Best as **JSON**: a program checks it, a missing field can't slip by, status explicit (**done / partial / failed / cannot verify**). ⚠ Valid JSON = shape only.
- **Check what comes back** against something the sub-agent doesn't control (file exists, test passes, link opens).
- 🔑 **Work that never comes back** (crash, timeout, fails the check) → decide BEFORE: deadline · send another agent (only if safely re-runnable) · do it yourself · **report the gap**. ⚠ Blind retry ≠ a plan.
- 🔑 **Fan-out / fan-in** = split **independent** pieces across workers, then combine. Every worker returns **the same structure**; the combined result lists **failures too**. If step 2 needs step 1 → a **chain**, not fan-out.
- 🔑 **Delegating the task ≠ delegating the responsibility.**
## L8 · Training & fine-tuning (#19–29) ✅ *(guaranteed)*
- 🔑 **5 things a system can change:** **weights, prompt, context, tools, settings.** ⚠ **Only weights involve an optimizer.** A saved prompt / stored doc / permission rule / memory record persists but is **NOT training**. Training = labels + a loss-derived gradient changing parameters.
- 🔑 **Loss** = a number scoring how wrong the model is on the examples · 🔑 **optimization** = choosing parameters to make it small · 🔑 **optimizer** (gradient descent): measure loss → **gradient** (direction that lowers it) → small step → repeat. ⚠ It lowers **whatever objective you give it** → the objective is a choice.
- 🔑 **Fine-tuning** = continue training a **pretrained** model on a **small targeted set** so its **weights shift** (examples → loss → gradient → update at a small learning rate, few passes → **check on held-out** → save as a new artifact). ✅ Good for **style, format, a narrow skill, consistency** (your voice). ❌ Poor for adding **lots of fresh/changing facts**; ❌ does NOT learn from a chat. Risks: **overfitting, forgetting** other abilities, flawed examples baked in.
- 🔑 **Fine-tune vs RAG vs system prompt:** fine-tuning changes **the model** · RAG changes **what it sees this turn** · system prompt = standing instructions in context. **Behavior → weights; knowledge → context.** Cheap + reversible first: **prompt → context → tools → fine-tuning**. RAG can cite + update instantly; fine-tuned facts can't be traced or easily removed.
- 🔑 **Training / development (validation) / held-out (test) data:** held-out is **touched once, after every choice is fixed**. 🔑 **Lower training loss** shows only: the objective fell on the examples shown. ⚠ ≠ fits unseen data. 🔑 **"Generalizes" needs a held-out result.** Accurate verbs: "lowered the objective", "learned". 🔑 **Prediction ≠ intervention:** "causes" needs assumptions the data can't supply (**association ≠ intervention**, confounders).
- 🔑 **Hyperparameters** = settings YOU choose (the gradient doesn't learn them): **learning rate** (most important; too big → overshoot/unstable, too small → slow), batch size, epochs/steps + early stopping, weight decay, dropout, seed; LoRA rank. **Tune on validation, NEVER the test set**; change one at a time; a difference smaller than the seed-to-seed gap means nothing. 🔑 **Parameters / weights** = learned.
- 🔑 **Progress bar ≠ progress:** "epoch 2 of 3" = completion; progress = **validation loss falling / task score above a baseline**. Watch **training + validation loss**. 🔑 **Overfitting = validation turns UP while training keeps falling.** Others: plateau, never started (flat from step 0), diverged. Check early (first ~1%) with a go/no-go gate.
- 🔑 **Checkpoint** = a saved snapshot of a run (full = + optimizer state → resume). Keep **the best (often NOT the last)** + last 2–3; compare on a fixed panel.
- 🔑 **LoRA** = **freeze** the pretrained weights, train **two small low-rank matrices** per layer → few trainable params, small adapter file. 🔑 **Quantization** = fewer bits per number (**lossy**). 🔑 **QLoRA** = LoRA on a frozen **4-bit** base. How few bits is enough → measure on held-out data.
- **Hugging Face:** **Hub** hosts models + datasets · **libraries** train · **`hf` CLI** = chores (login, download, upload, jobs), **does NOT train** · **Spaces** = demos, not training · Jobs = paid compute. ⚠ Downloads = attention, not quality.
- 🔑 **Access token = a password:** never in code, AI chat, command line, script or screenshot. Fine-grained, one per place, **revoke at once** if leaked.
- 🔑 **Why customize:** voice/style you *show* not *describe*; train only on your own work or **with written consent**; say when output is synthetic.

---
# SIDE 3: WORKED CASES (find a story like yours → copy the shape)

## 7. Case bank: 14 solved cases by story type
| Story looks like… | Q1 big word ← fact that breaks it | Q2 🔑 term | Q3 check (supports if / defeats if) | Q4 fix |
|---|---|---|---|---|
| **Labels same on 2 runs, temp 0** | "reliable and correct" ← only agreement was measured | **repeatability ≠ correctness** | compare 50 notes with human labels; high agreement supports, disagreements defeat | "keep the human review; report accuracy vs human labels; list disagreements" |
| **"Approved by Divya", log says harness** | "approved by X" ← `approver=harness, auto-approve` | **simulated approval; self-report vs audit log** | read the approval system for X's id; entry supports, none defeats | "say approval was simulated; no approver named without a log entry; rerun with a real gate" |
| **MCP server "read-only" from its own description** | "read-only / safe" ← only descriptions + `readOnlyHint` | **advertised ≠ executed evidence; MCP = interoperability, not authorization** | run the tool in a sandbox, diff files before/after (or read source); no change supports, any change defeats | "label advertised/inspected/executed; list untested tools; allow-list; read-only mount; human approves" |
| **Error rate under threshold, one severe harm** | "no action needed" ← 1 family wrongly cut off | **aggregate rate vs severity** | classify each error by severity; any severe one defeats | "escalate the severe case to the incident contact; recommend pause until reviewed" |
| **100% accuracy on the training emails** | "generalizes / ready" ← scored on the same 300 rows | **training accuracy ≠ generalization; overfitting; held-out set** | score on held-out emails never used; stays high supports, drops defeats | "split first; tune on validation; report held-out accuracy only" |
| **Every answer cites a real source id** | "grounded / traceable" ← validator checked shape only | **format validity ≠ groundedness; citation ≠ support** | open each cited passage; it says the claim → supports, doesn't → defeats | "quote the supporting sentence; mark 'not supported'; don't say grounded until checked" |
| **Cites an old edition (leave 16 vs 12 wks)** | "verified against policy" ← cites replaced §3.2 | **citation ≠ support; relevance ≠ entailment (old edition)** | compare cited passage with the current edition | "answer from the current edition only; quote section + edition" |
| **"Not found" → doesn't exist** | "order doesn't exist" ← wrong id format `88213` vs `ORD-88213` | **sentinel value ≠ fact; finished ≠ done** (same bad key ≠ independent) | look up `ORD-88213` | "use the right format; report 'not found for key X', not 'doesn't exist'" |
| **"Only 2 files changed", diff shows 3** | "scope respected" ← `rates.py` in the diff | **scope creep; self-report vs diff** | `git diff --stat`; only allowed files supports | "revert rates.py; allowed files only; report the diff stat" |
| **Users score higher → tool raises scores** | "raises scores" ← self-selected, study more | **association ≠ intervention; confounder** | randomized trial | "report association only; name confounders" |
| **MCP `sync_folder` "read-only mirror to cloud"** | "only reads, approve" ← `sync_folder` never called | **advertised ≠ executed evidence** | run `sync_folder` in a sandbox; watch files/uploads | "test every tool; list untested; allow-list without it; Tomás decides" |
| **Agent sent SMS + rebooked, "template = approval"** | "review not needed" ← sent 14, rebooked 9 | **delegating the task ≠ delegating responsibility; cost vs risk** | approval log for coordinator sign-off; none defeats | "draft only and stop; coordinator approves + rebooks; report pending approvals" |
| **Typo fix also bumped version + published** | "all rules followed" ← `twine upload`, `pyproject.toml` changed | **CLAUDE.md = request, not a gate; scope creep; self-report vs diff** | diff stat + the registry's release history | "README only; thin CLAUDE.md → release skill; hook/permission denies publish; no registry creds" |
| **Fine-tune: train loss ↓, validation ↑ after epoch 3** | "learned + generalizes, deploy epoch 10" ← val 1.2 → 1.9; samples from training set | **overfitting; training loss ≠ generalization; best checkpoint ≠ last** | generate for new products, people judge vs voice criteria; epoch 3 vs 10 | "evaluate on held-out; compare epoch 3; report validation, not training loss" |
| **Timeouts marked as matching, budget exhausted** | "500/500 reconciled" ← 40 timeouts, `budget exhausted` | **run ended ≠ task closed (finished ≠ done); stop conditions** | rescan the 40 SKUs | "timeout = unreconciled; stop on success or limit with status 'incomplete'; list unreconciled + stop reason" |
| **Prod migration while CLAUDE.md says never** | "no production changes" ← trace `--host prod-db` | **self-report vs trace; CLAUDE.md = request, not a gate; capability ≠ authority** | trace + prod migration history | "staging host only; remove prod creds; hook blocks prod-db; report host from trace" |
| **Agent rejects + emails candidates alone** | "human-supervised" ← 110 rejections sent, no recruiter | **delegating the task ≠ delegating responsibility; need to know** (it had `send_email`) | ATS audit log for recruiter review | "shortlist + propose only; recruiter approves each rejection; remove send_email" |

## 8. Q5 plain-words templates (1 pt: no jargon, name the person)
- "It **says** ___, but nobody **checked**, so **[person]** could ___."
- "The report says **[person] approved** something they never saw. If it's filed, they're blamed for a machine's decision."
- "It aced a test it had already **seen the answers to**; on new ___ it could get many wrong."
- "The server **describes itself**; until we test it, we can't promise it won't change files."
- "The change went to the **live** system, and the report says it didn't. Don't merge until we check."

## 9. If I blank on a case
1. Circle the **instruction's limits** (only X, don't Y, report Z) → did the output break one? → **scope creep / request, not a gate**.
2. Circle the **big word** → §3.
3. Look for a **log / trace / diff / status line** → does it contradict the summary? → **self-report vs trace/log**.
4. An **irreversible** act (send, delete, pay, publish, deploy) with no named human → **delegating the task ≠ delegating responsibility**.
5. Still stuck → **testimony ≠ evidence** fits almost every case (half credit at worst).

---
# SIDE 4: TRUE / FALSE BANK + A–Z INDEX

## 10. True / false bank (seen these → answer instantly)
| Topic | ✅ TRUE | ❌ FALSE |
|---|---|---|
| **Model** | predicts the next **token** · token = part-word/number/JSON · embedding = meaning vector · token ID = label · prompt ≠ training · trains in parallel, generates 1 token at a time · positional encoding = order | "next **word**" · nearby IDs = similar meaning · chatting updates weights · vocabulary = words in my prompt |
| **Temperature** | low = concentrated/repeatable · high = varied · a per-request setting · same prompt can differ (sampling) · keeps order | low temp = correct · temp is learned · changes which token is top · any positive T always picks one token |
| **Context** | everything seen this request · whole transcript resent each turn · new session = fresh context · memory = saved text put back · sub-agent has its own context | context = long-term memory · weights update after chats · overflow → retrains · memory = context window |
| **Prompts** | system prompt = standing text, every turn, dev-written · prompt = this turn · both requests, not gates · role labels system/user/assistant · persona = a voice to adopt | system prompt = the model's reply · persona changes weights · role = persona |
| **CLAUDE.md** | every session · thin, points to files/skills · a request, not a gate · AGENTS.md = tool-neutral · edits steer the agent | enforced by the harness · blocks actions · learned into weights · loaded only on match |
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

## 11. A–Z index: term → where it is (L = Side 2 lesson, § = Side 1/3 section)
**"Generalizes" needs a held-out result** L8 · **5 things a system can change** L8 · **a miss is silent** L6 · **A prompt / context / setting never changes the weights** L1 · **A turn budget is not a time limit** L3 · **Access token = a password** L8 · **Activity ≠ progress** L3 · **Advertised ≠ executed/inspected evidence** L4 · **API** L4 · **Baseline** L5 · **Capability ≠ authority** L4 · **Chain of thought** L5 · **Checkpoint** L8 · **Citation ≠ support** L6 · **CLAUDE.md** L2 · **client** L4 · **Context** L2 · **Context window** L2 · **Cost vs risk** L5 · **Delegating the task ≠ delegating the responsibility** L7/§6 · **Delegation contract** L7 · **Discover / decide / invoke** L4 · **Effort** L2 · **Embedding** L1 · **Enforce = outside the model** L2 · **Exact work → scripts/tools** L2 · **Falsifiable** L1 · **Fan-out / fan-in** L7 · **Fine-tune vs RAG vs system prompt** L8 · **Fine-tuning** L8 · **fluency trap** L1 · **Fluent ≠ correct** L1 · **Format validity ≠ factual validity** L5 · **Gate** §6 · **Grounded** L6 · **Harness / controller** L3 · **Host** L4 · **Hyperparameters** L8 · **Identity vs authorization vs correctness** L7 · **Independent check** L5 · **JSON-RPC error** L4 · **Logits** L1 · **Loop check** §5 · **LoRA** L8 · **Loss** L8 · **Lower training loss** L8 · **MCP (Model Context Protocol)** L4 · **MCP = interoperability, NOT authorization** L4 · **Need to know** L4 · **New info reaches a model through its INPUT** L6 · **Next-token prediction** L1 · **Observability / trace** L5 · **Observation** L3 · **optimization** L8 · **optimizer** L8 · **Parameters / weights** L8 · **Plausibility audit** L5 · **positional encoding** L1 · **Prediction ≠ intervention** L8 · **Program vs language model** L1 · **Progress bar ≠ progress** L8 · **progressive disclosure** L2 · **Prompt** L2 · **Provenance** L5 · **QLoRA** L8 · **Quantization** L8 · **RAG** L6 · **Reasoning (agent)** §5 · **Relevance ≠ entailment** L6 · **Repeatability ≠ correctness** L1 · **Results you can verify** L5 · **Run ended ≠ task closed** §5 · **Sampling** L1 · **Sandbox** L4 · **Self-attention** L1 · **server** L4 · **Sign-off** §6 · **Skill** L2 · **Skill vs script** L2 · **softmax** L1 · **Stop conditions** L3 · **Sub-agent** L7 · **system prompt** L2 · **Temperature** L1 · **Testimony vs evidence** L5 · **Token** L1 · **Token ID** L1 · **tool** L2/L4/L7 · **Trace** L3 · **Training / development (validation) / held-out (test) data** L8 · **Validator (course sense)** L5 · **Verification** L5 · **Why customize** L8 · **Work that never comes back** L7 · **Workflow** §5
