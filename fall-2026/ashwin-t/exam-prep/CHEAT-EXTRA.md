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
