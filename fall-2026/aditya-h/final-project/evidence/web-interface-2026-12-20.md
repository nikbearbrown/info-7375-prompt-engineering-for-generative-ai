# Web interface: what was added, what ran, what did not (2026-12-20)

**Who did what.**
- **Aditya:** asked on 2026-12-20, after the evaluation, for a working web interface in the final submission. He set the constraints: a separate presentation layer; no change to the frozen backend, prompts, corpus, grades, thresholds or evaluation evidence; mock mode without a key; live mode never exposed publicly; separate integration tests; clear labelling that the evaluation does not cover it.
- **Claude Code:** designed and wrote the interface (`productlens_web/`) and its tests (`web_tests/`), ran the checks below, and wrote this record.
- **Not yet done by Aditya:** using and testing the interface himself.

## Not covered by the evaluation
The evaluation (A vs C, blind grading, planted failures, controlled failures, independent audit) was run on the command-line backend **before this interface existed**. None of those results describe the web interface, and no new evaluation was run for it.

## What it is
A presentation layer, standard library only (`http.server`), with one HTML page, one stylesheet and one script. No framework, no build step, no external requests, no fonts or images from other sites.

- **Every action goes through the unchanged CLI**, started as a child process in the project folder:
  - starting a run: `python3 -m productlens run <SID> --no-prompt [--plant F3|F9]`;
  - every gate decision: `python3 -m productlens gate <run-id> --gate N --decision D --operator NAME --seen <sha256> --reason R`;
  - export verification: `python3 -m productlens verify <run-id>`.
- So the CLI's own code checks the hash, the operator name, the reason rules, blocking issues, the budget and the stop conditions. The web layer computes no label, gate outcome or budget, and writes nothing to `runs/` or `out/` (test W27).
- **The page only reads** what the backend writes: `state.json`, `events.jsonl`, `gate<N>.txt`, `partial.md` and the exported briefs.
- **The hash a decision quotes** is the one in `runs/<id>/gate<N>.txt`, shown on the page under the exact gate text it covers. The readable cards above it are a view of the same run, but the hash covers the text, not the HTML layout.
- **In the raw log**, decisions made in the browser appear as `via: cli`, because they go through the CLI's `gate` command.

## Frozen files: unchanged
- `productlens/`, its prompts, `corpus/`, `eval/`, `CONTRACT.md` and `packet/plan.md` were not edited.
- The prompt and configuration freeze (25 files) and the corpus freeze (15 files) both pass after the change (commands below).
- Contract test T13 checks that `productlens/*.py` has no network or shell capability. The web server is outside that package, so T13 still passes, but **the project as a whole now contains a network listener**. By default it binds to 127.0.0.1 only.

## Safety settings in the web layer
| Setting | Default | Notes |
|---|---|---|
| Bind address | 127.0.0.1 | `--public` binds 0.0.0.0 |
| Live mode | off | `--allow-live` turns it on, locally only. It asks for the same typed `yes` and name as the terminal, and passes them to the CLI. It cannot be combined with `--public` (W21) |
| Host header | localhost names only | Blocks DNS-rebinding pages. Public mode accepts any host |
| POST body | JSON only | A cross-site form cannot send JSON without a CORS preflight, which the server never grants (W23) |
| Page headers | CSP `script-src 'self'`, `X-Frame-Options: DENY`, `nosniff`, `no-referrer` | W26 |
| Public demo | mock only, runs not listed | At most 300 stored runs, and 10 new runs per visitor address per 10 minutes. The address is the last `X-Forwarded-For` entry, an assumption, since Render does not document the header |

## What ran (by Claude Code, 2026-12-20)
In a scratch copy of the working tree, so no run touched the repository's `runs/` or `out/`:
```bash
python3 -m unittest discover -s web_tests -t .
```
Observed: `Ran 23 tests` and `OK`, on Python 3.13.3 and on Python 3.9.6.

The 23 tests (W01–W30, numbered with gaps) cover:
- the full mock run through both gates, with the export checked and `verify` passing;
- the wrong hash, refusal and deferral paths, refusing at Gate 2, and the F3 downgrade;
- run listing and partial runs;
- live mode refused when not enabled, and public mode staying mock-only;
- the public server's rate limit by forwarded address, with live refused and no runs listed (W30);
- the typed live confirmation, decisions on live runs refused by a mock-only server (W29), JSON-only POSTs, the Host check, id and path validation, and the page headers;
- the landing page's links and assets;
- the rule that the web layer writes no files (W27).

Each test class copies `productlens/` and `corpus/` into a temporary folder and drives a real server over HTTP.

Afterwards, the existing checks:
```bash
python3 -m unittest discover -s tests -t .
```
Observed: `Ran 67 tests`, `OK`.
```bash
python3 corpus/verify_corpus.py
```
Observed: `all 15 frozen files match`, `10 scenarios, 44 sources, 0 failures`.
```bash
shasum -a 256 -c eval/PROMPT-CONFIG-FREEZE.sha256
```
Observed: 25 lines, all `OK`.

**Browser walkthrough (Claude Code, mock only, scratch copy).** Claude Code went through the whole journey in the in-app browser:
1. the landing page;
2. the one-click example;
3. Gate 1, including a refusal without a reason (blocked on the page, and by the backend);
4. Gate 2;
5. the exported brief and `verify`;
6. the new-research page, the runs list, a missing page, and the About page;
7. phone width (375 px).

The console showed no errors. Fixes made during the walkthrough:
- a style clash on the progress steps;
- gate decision buttons that the keyboard could not reach;
- repeated text on the gate screens;
- a title that wrapped on phones;
- a start button that sat far below the fold.

The test operator name was "Claude Code (web test)". These were Claude Code's test decisions in a throwaway copy, not Aditya's approvals.

## What did not run
- **No live run through the web interface.** Live mode in the browser was tested only up to the confirmation check (W22). No model call was made.
- **Not checked:** use by Aditya or by anyone other than Claude Code; a stranger run on the web interface; screen-reader testing or a formal accessibility audit; load testing; browsers other than the in-app one.

## Limits that stay as they were
The interface does not fix any documented limitation; see [ROADMAP.md](../ROADMAP.md).
- **Shown more clearly, not fixed:** claims are rendered as escaped cards, so the R1 fake-label line cannot appear in the readable view (it still can in the exact gate text and in `brief.md`); caveats appear under each claim; and the Sources tab marks approved sources that no agent read (R11).
- **Fixed by the scenario:** product, feature and objective come from the 10 reviewed scenarios. The page shows them read-only, because the backend has no custom intake.
- **Stopping the server mid-run** stops the CLI child process, and the run stays marked `running`, as with Ctrl+C in the terminal.
- **The typed operator name** is not authentication, on the web as in the terminal.

## Deployed site checks (2026-12-20)
**Who did what.** Aditya deployed the site on Render from his own account (https://productlens-ai-demo.onrender.com/), from commit 27ebb28. Claude Code ran these checks against the live site at about 22:38–22:41 UTC, with the test operator name "Claude Code (deploy check)". Those were test decisions on throwaway mock runs, not Aditya's approvals.

**Passed:**
- **Serving:** the landing page returned 200 in 0.49 s. The server reported `Python/3.13.5` behind Cloudflare.
- **Same files:** `/`, `/app.css` and `/app.js` are byte-identical to `productlens_web/static/` at 27ebb28 (SHA-256 compared).
- **Headers:** CSP `script-src 'self'`, `X-Frame-Options: DENY`, `nosniff` and `no-referrer` are present.
- **Public and mock-only:** `/api/config` reports `public: true` and `allow_live: false`. A live start was refused with 403 ("live mode is not available in the public demo"), and every model call on the site reported mode `mock` and model `mock-fixtures-v1`.
- **Data:** 10 scenarios and 44 sources load.
- **Full seeded workflow (S01, F3), through the API:**
  - the Gate 1 hash matched the sha256 of the gate text served;
  - a wrong hash was refused ("hash mismatch"), with 0 model calls;
  - after Gate 1: 7 calls at $0 and 12 tool calls, none refused;
  - K9 was downgraded to `hypothesis` with `number_not_in_quote:35%`;
  - all 9 supported claims are verified, and each quote is a substring of its source excerpt;
  - after Gate 2, the run `succeeded` and `verify` printed "export matches the Gate 2 approval";
  - `brief.html` returned 200 with no script. `brief.md` downloaded as an attachment with MOCK and SEEDED labels, 4 sources with licences, and the same approved hash as Gate 2.
- **Refusal:** a run refused at Gate 1 ended `refused_gate1`, and its export returned 404.
- **Isolation:**
  - `/api/runs` returned `[]` throughout;
  - a foreign `Host` is accepted, by design in public mode;
  - unknown runs and export names returned 404, and a form-encoded POST returned 415;
  - path traversal returned 400 or 404;
  - `/eval/blind/grades.csv`, `/.env` and `/.git/config` returned 404.
- **No credentials:** a scan of the page, script, config, scenarios and a run response for key, token, secret and password patterns, or server paths, found only corpus text about passwords and the word "Anthropic" in the live-mode description.
- **Browser:** the deployed landing page rendered correctly. The in-app browser fell back to the local server partway through, so the interactive pass was rerun locally in the same `--public` mode, on files identical to the deployed ones:
  - all page anchors and the 10 example cards work, and the public banner and the personal-information hint show;
  - both gates pass, and export and `verify` succeed;
  - runs are not listed, live mode is disabled, and the About page says live runs are impossible in the public demo;
  - at 375 px there is no horizontal overflow on any page, and the menu opens and closes.

**Failed on 27ebb28, then fixed (647b9b2):**
- **The per-visitor rate limit did not hold on Render.** Twelve run starts with different `X-Forwarded-For` values all returned 201. So the last entry of that header is set by the client, not appended by Render, as DEPLOY.md had warned was unverified.
- **The fix:** read Cloudflare's `CF-Connecting-IP` (then `True-Client-IP`) first, with W30 extended to cover it.
- **Status:** live since Aditya's redeploy of 647b9b2; confirmed on the site (below).

**After Aditya's redeploy of 647b9b2 (checked by Claude Code at about 22:45–22:48 UTC):**
- **Same files:** `/` matches 647b9b2 byte for byte (`/app.css` and `/app.js` were unchanged by that commit). The page now says "Mock mode" rather than "Runs offline" and links the hosted demo.
- **Rate limit, checked through the public endpoint:**
  - a request carrying a client-supplied `CF-Connecting-IP` is rejected by Cloudflare itself (HTTP 403, "error code: 1000");
  - requests faking `True-Client-IP` and `X-Forwarded-For`, with a different value on every request, were still counted as one visitor: runs 4–10 from Claude Code's address returned 201 and the 11th returned 429 ("too many new runs from this address");
  - a plain request then also returned 429. **The vulnerability is resolved on the live site.**
- **Final smoke test:**
  - all six routes returned 200, `public: true`, `allow_live: false`, and no runs listed;
  - an S03 mock run passed both gates: 12 claims, 9 supported, all verified, every quote in its source, mode `mock`, $0;
  - it `succeeded`, with "export matches the Gate 2 approval"; both exports returned 200, and the Markdown carries "MOCK: not a model output";
  - a gate decision on the finished run was refused by the CLI ("run is succeeded, not waiting at Gate 1");
  - live refusal was checked on the site before the redeploy. `backend.py`, which refuses live mode, is unchanged between 27ebb28 and 647b9b2.
- **Remaining hosting limitations** are listed in [DEPLOY.md](../DEPLOY.md#hosting-limitations-that-remain-not-fixed-development-is-frozen).

**Left on the site:** about 20 mock test runs from these checks. The free tier's filesystem is wiped when the service restarts or spins down.
