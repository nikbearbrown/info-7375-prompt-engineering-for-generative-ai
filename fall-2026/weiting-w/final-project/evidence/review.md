I'll pull the code out of the bundle and run the scanner and gates on a few cases, so the findings rest on observed behaviour rather than reading alone.

I extracted the code and ran the scanner and gates on test inputs. Findings marked (ran it) come from observed behaviour. The rest come from reading the code. They're ordered from most to least serious. The four areas you asked about are mixed together in the ranking, and each finding says which area it belongs to.

Serious

1. A G2 approval isn't tied to a run, a project, or how much was covered — report.g2_payload, gate.status, report.review (gates) (ran it)
The G2 fingerprint covers only the list of findings. It leaves out the project, exit, partial, scripts_not_checked, skipped and index_unreadable. An empty findings list therefore has the same fingerprint (4f53cda18c2b…) for every project. I approved a clean run on project A, then ran project B into the same output folder until it stopped at budget with 10 of 40 scripts unread. review marked B as Reviewed. This affects any run that finds nothing, which is the case where a reviewer is most likely to sign off. Why it matters: §8 says approval is bound to "that exact list", but a reviewed report is read as "this project was checked". Fix: fingerprint the whole report, or at least project path, run id, exit, partial, the coverage lists and the findings. Confidence: high.

2. Animator.StringToHash is always treated as a parameter name — scan.scan, CONTRACT §3 (scanner, and the contract itself is wrong) (ran it)
StringToHash is just as often used for state names and full paths, for example Animator.StringToHash("Base Layer.Idle") compared against shortNameHash/fullPathHash or passed to Play. Each of those becomes a false error. This pattern is common in real projects, so I'd expect it to be one of the largest sources of false positives. Fix: treat a StringToHash argument as an error only if it matches neither a parameter nor a state name. That means also indexing state names from .controller files, which would let you check Play/CrossFade too. Confidence: high.

3. Definitions outside Assets/ aren't indexed, so valid names come back as errors — index.build_index, loop.tool_list_files (scanner)

Unity's built-in shaders (_Color, _MainTex, _Glossiness on the Standard shader) and URP/HDRP shaders that live in Packages/ (_BaseColor, _BaseMap) aren't in the index. material.SetColor("_Color", …) is therefore an error.
Global and HLSL-only properties used through Shader.PropertyToID (for SetGlobalFloat, CommandBuffer, compute shaders) are never in a Properties block. I confirmed that _GlobalWind is reported as a shader_prop reference that will be an error.
The Input System's default actions asset lives in a package, so actions["Move"] with default PlayerInput actions is flagged.
Embedded packages under Packages/ are skipped for both scripts and definitions.

Rule 4 already handles built-in tags and layers. Nothing does the same for shaders or packages. Confidence: high.

4. A string inside a nested call gives a false unverifiable on a clean file — scan._classify (scanner) (ran it)
animator.SetBool(Animator.StringToHash("Run"), true) produces two references. One is a correct check of Run. The other is unverifiable with the name Animator.StringToHash("Run"), because _classify treats any argument containing " as an expression. The same happens with material.SetFloat(Shader.PropertyToID("_X"), v). By §2, any finding on a clean file is a false positive. Fix: if the argument is itself a checked call, let the inner check stand and emit nothing for the outer one. Confidence: high.

5. Variables and constants are dropped without a trace, which breaks rule 7 and misses real typos — scan._classify (contract mismatch and scanner) (ran it)
Rule 7 says a variable argument gives unverifiable. The code returns None, so it produces no finding and isn't listed under "Calls not checked". As a result, const string P = "Jmup"; animator.SetTrigger(P); produces nothing at all. The same goes for CompareTag(Tags.Player) with a constants class, which is one of the most common Unity styles. This conflicts with both rule 7 and rule 5's promise that "nothing is skipped silently". Fix: resolve const/static readonly string fields in the same file (cheap, and it catches real errors), and list everything else as unverifiable or not checked. Reporting every hash variable this way would be noisy, so you may need to amend the contract wording. Confidence: high.

Medium

6. G1 is enforced by the caller, not by the Policy — policy.check_request, claude.ask, loop.tool_suggest_model, policy.check_driver_request (permission policy, G1)

check_request takes a boolean, g1_approved. The loop passes the literal True, so the Policy never sees a gate record or a fingerprint. Any caller that passes True sends.
check_driver_request never sees the request body, so the Policy can't tell a request carrying file paths from one carrying code. "The driver never sends code" depends on driver.py being careful, not on the Policy.
The fingerprint is computed over a sorted, re-serialised payload, not over the bytes actually sent. The request also includes a system prompt that the approver never sees. §10 promises "those exact bytes".

The §6 claim that "every network call goes through one Policy object" is true but doesn't buy much. Fix: have the Policy take the body bytes and the out folder, recompute the hash, and check gate-g1.json itself. Confidence: high.

7. The policy lets the agent write its own gate decisions, and the typed prefix doesn't show anyone read the request — policy.WRITABLE_NAMES, gate.decide (permission policy, gates) (ran it)
gate-g1.json and gate-g2.json are on the agent's own list of writable files. Today no loop tool writes them, but nothing at the policy level stops it. The "type the first 12 characters" step also proves less than it seems: the full fingerprint is printed in g1-request.json and g2-request.json, and the G2 fingerprint also appears in trace.jsonl. Anything that can run a shell can approve without anyone reading. Fix: give decide its own writer that the agent's Policy instance can't use, and say plainly that the gates stop accidents, not someone with write access to the output folder. Confidence: high.

8. With --driver claude, at most 30 scripts are ever checked — loop.ask_driver, config/budget.json (budget, model authority) (ran it)
Every script read costs one driver call, and the driver limit is 30. On a 40-script fake project the run stopped at budget after 30. Amendment A2 raised the script limit to 500 for 200–300-script projects but left driver_calls at 30. On Chop Chop or Boss Room, Claude would therefore pick which ~10% of the scripts get checked, from file paths alone. The report does honestly mark the run partial. Fix: charge driver calls per decision batch, or raise the limit, or state the limit in the README. Confidence: high.

9. Redirects and proxies bypass the network policy — claude.ask, ClaudeDriver.choose (permission policy)
urllib follows 301/302/303 redirects. When it rebuilds the request it copies the headers= dict, including x-api-key, to whatever host the redirect points at. It also honours HTTPS_PROXY. The Policy only checks the first URL. Fix: build an opener with a redirect handler that refuses all redirects. Confidence: medium. The redirect-and-header behaviour is real in CPython, but an actual redirect from api.anthropic.com is unlikely.

10. Unexpected exceptions skip both the report and the trace — loop.run (bug)
run catches only BudgetExhausted, PolicyRefused, GateBlocked, OSError and RuntimeError. If any of these happen, no report and no trace are written, and the user gets a traceback:

a malformed .inputactions file, or one with a BOM, raises JSONDecodeError, which is a ValueError;
a non-dict object in a .shadergraph raises AttributeError;
"answers": 5 from the model raises TypeError in parse_answer.

This also undercuts §5's claim that every exit is recorded. Fix: add a final except Exception that sets exit="error" and still writes the trace. Confidence: high.

11. Claude can suggest any defined name, and the verifier only checks that it exists — suggest.verify_fix, loop.tool_suggest_model (model authority: too much)
The rule suggester is limited to 2 edits. The Claude suggester has no limit. If Claude answers _Metallic for _Colr, or swaps the ids between items, every answer passes the verifier because each name exists. "The model never decides a name exists" is true, but the model does decide which real name to show as the fix, and the report gives it the same suggested fix label as a rule suggestion. Fix: also reject any model fix beyond some distance, or label model fixes as lower confidence in the report. Confidence: high.

12. Input System lookups ignore case, but the checker doesn't — CONTRACT §3 rule 1, index.parse_input_actions (contract and scanner)
As far as I know, InputActionAsset name lookup (FindAction, actions["…"]) ignores case. If so, actions["jump"] is a false error. Tags, shader properties and animator parameters do care about case. Confidence: medium. Check this against the Input System documentation for your version.

13. Old-format .shadergraph files yield no names — index.parse_shadergraph (scanner)
Graphs saved by older Shader Graph versions are a single JSON object with properties inside serialised strings, and no object whose m_Type ends in GraphData. The parser returns an empty set, so every property is a false error. Confidence: medium.

Lower

14. The time limit can be exceeded by minutes — loop._charge. Time is checked only before a tool runs. The driver HTTP calls in decide (up to 3 retries × 60 s timeout) and the model call (60 s) aren't covered, so the "120 s" limit can be passed by about 4 minutes. Confidence: high.

15. Calls the scanner misses entirely (scanner):

GameObject.FindGameObjectWithTag, the singular form, which is very common, is missing from both the contract and the code (ran it).
Material.SetInteger/GetInteger, the current API, are dropped without being listed, because the receiver type is known but the method isn't in MATERIAL_METHODS (ran it).
SetMatrix, the Set*Array methods, SetBuffer, gameObject.tag = "X", tag.Equals("X") and FindActionMap aren't checked.

Confidence: high.

16. Names are pooled across the whole project — Index. A typo that happens to be a valid parameter in a different controller, or a property in a different shader, isn't caught. This is a design limit and belongs in the README. Confidence: high.

17. Comment stripping breaks after the char literal '"' — scan.strip_comments (ran it). On if (c=='"') {} // a.SetTrigger("Old"), the commented-out call is scanned and reported. Confidence: high, though the pattern is rare.

18. Receiver types are looked up across the whole file, ignoring scope — scan._receiver_types. If Material anim and Animator anim both appear in one file, whichever comes last wins, and the call gets the wrong kind. Confidence: high, but it's rare.

19. parse_choice reads "move": true as move 1 — driver.parse_choice (ran it). bool is a subclass of int, so true passes the isinstance check. Confidence: high.

20. Smaller differences between the contract and the code (contract mismatch):

Listing files and checking existence (rglob, exists) and all reads of the output folder skip the Policy.
§2 lists 3 output files, but 7 are written.
The exits model_unavailable, gate_pending and gate_stale aren't in §5.
The tool names differ from §6 (list_scripts/read_file/suggest_claude in the contract vs list_files/read_script/suggest_model in the code).
The code checks extra Material methods that §3 doesn't list.
defer --recheck-after is never enforced, and a G1 approval never expires.

Confidence: high.

21. Shader Properties parsing edge cases — index.parse_shader. Property names without a leading _ are missed, and so is a Properties { … } block written on one line. Both lead to false errors. Confidence: medium.

How much the model decides (question 4)

The suggester has too much authority; that's finding 11. The driver has very little authority, and that design holds up. It can only pick a number from a list the code builds, stop is refused while work remains, and it never sees code. The trouble is that its one real choice, the order in which scripts are read, only matters when the budget runs out, and with driver_calls: 30 the budget runs out on almost every project (finding 8). Script paths in a third-party project are also text the model reads. A file named to push the model toward invalid choices can cause three refusals and end the run as refused. That's a cheap denial of service, though it can't cause harm beyond stopping the run.

Areas where I found nothing wrong
The path checks in Policy: paths are resolved before comparing, the parent-chain comparison isn't fooled by out-evil, a symlink out of Assets is refused, and an output folder that overlaps the project is refused.
The rule suggester's edit distance (adjacent swaps count as 1) and its handling of ties.
G1 checking content just before the send: the payload isn't changed between require_approved and the call.
The Git LFS pointer handling.

If you fix findings 1, 4 and 5, also add an eval case for each so the fix can be shown to work.