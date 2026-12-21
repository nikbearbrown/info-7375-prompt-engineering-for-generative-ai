# Data boundary: ProductLens AI

Aditya Hasija · written: 2026-12-14 · gate document 2 of 6 · links: [brief](brief.md), [action-surface-map](action-surface-map.md), [plan](plan.md)

> **Provenance:** the answers below are Aditya's own text, typed in chat on 2026-12-14 (interview round 2) and copied word
> for word by Claude Code (the table was converted from tab-separated text to Markdown, with the wording unchanged).
> Claude Code wrote the headings and questions. Raw copy: [round 2](../interview/round-2-raw.md).

## 1. Inventory: labels, retention and deletion

| Data | Label | Retention and deletion |
|---|---|---|
| Scenario inputs | Synthetic | Retained with the project for reproducibility. Deleted when no longer required. |
| Source excerpts | Public | Retained with the project, subject to source permissions. Removed if permission or copyright concerns arise. |
| Planted-error copies | Synthetic | Retained as evaluation evidence, clearly labelled as intentionally incorrect. Deleted when no longer required. |
| Model outputs and briefs | Synthetic | Retain selected outputs as evaluation evidence. Delete unnecessary drafts within 30 days of submission. |
| Run logs | Internal | Retain sanitized evaluation logs with the project. Delete unnecessary raw logs within 30 days of submission. |
| Gate approval records | Internal | Retain sanitized records with the project to demonstrate accountability and traceability. |
| Claude Code transcripts | Internal | Keep locally until course grading is finalized, then delete when no longer needed. Never commit full transcripts. |
| Grading sheets | Internal | Retain evaluation scores and methodology with the project. Delete unnecessary working copies after grading. |

Deletion means removing the relevant local files and repository copies where applicable. If sensitive information is accidentally committed, it must also be removed from Git history; deleting the latest file alone is insufficient.

## 2. Copyright and terms

I am comfortable storing a maximum of 25 words per source, or fewer if the source has stricter restrictions, unless its license explicitly permits more. Each excerpt must include its source URL, title and access date. If the source's terms prohibit quotation, I will exclude it and find an alternative.

## 3. What leaves the machine (live mode)

I am comfortable sending synthetic scenario inputs, approved public excerpts and the necessary sanitized model outputs, including planted errors during evaluation, to Anthropic in live mode. Personal information, confidential company data, credentials, raw transcripts, internal logs, approval records and grading sheets must not be sent.

## 4. Transcripts

Full Claude Code transcripts will remain on my local machine. Only relevant, dated and sanitized excerpts demonstrating important decisions, failures or corrections will be included in the repository, provided this is permitted by the assignment.

## 5. People

Individual customer and reviewer names, usernames, contact information and other identifying details should be excluded from the corpus. If removing identifying information changes a quotation's meaning or prevents reliable verification, I will exclude that excerpt entirely.

## 6. Additions after the independent audit (Claude Code, 2026-12-20)

*Not Aditya's words. Written by Claude Code at Aditya's instruction (audit finding 17): "Expand the data-boundary documentation to include the omitted data categories and external AI consultation. Record local Claude configuration loading as not checked rather than assuming it is safe." It records current practice and does not change sections 1–5.*

**Data the inventory in section 1 did not list:**

| Data | Label | Current handling |
|---|---|---|
| Operator names in gate records and exports | Personal (Aditya's own name) | Stored in the committed gate records of preserved runs and printed in approved exports ("Approved at Gate 2 by …"). Masked in everything Claude Code printed, and hidden from the reviewer. |
| `corpus_raw/` full-page copies of public sources | Public, third-party copyright | Never committed (`.gitignore`); a temporary exception recorded in [DECISIONS.md](../DECISIONS.md); to be deleted after submission. |
| Blind-grading key (`eval/blind/.key.json`) | Internal | Committed only after the grades, failure cases and analysis script (351d0a2), so the unblinding can be audited. |
| Evaluation ledger (`eval/ledger.json`) | Internal | Committed. It holds call counts and reported costs, with no personal data. |
| Independent reviewer report | Internal | Committed verbatim in [evidence/audit/](../evidence/audit/reviewer-report.md). The reviewer's probe scripts were in a session scratch folder and are not preserved. |

**A recipient section 3 did not cover:**
- **ChatGPT (OpenAI).** Aditya: "I consulted ChatGPT about the grading guidelines, a separate reference assessment and potential failure cases."
- Section 3 authorises sending data only to Anthropic, so this consultation falls outside it, and it is disclosed here.
- What was shared with ChatGPT was not recorded.

**Not checked:**
- Whether `claude -p` loads the user's or project's `CLAUDE.md`, settings or MCP servers in live mode.
- ProductLens passes `--tools ""` and checks only the prompt it builds itself. Anything the CLI adds from local configuration is outside that check.
- This is recorded as not checked, not assumed safe.

## 7. Addition after the evaluation: the web interface (Claude Code, 2026-12-20)
Not in Aditya's interview answers. Recorded so that the boundary covers the hosted demo.

| Item | Label | Where it goes | Retention and deletion |
|---|---|---|---|
| Local web interface (`python3 -m productlens_web`) | as for the CLI | Reads and writes the same `runs/` and `out/` on this machine. Binds 127.0.0.1 | as for the CLI |
| Hosted demo (https://productlens-ai-demo.onrender.com/) | **public** code; **synthetic** mock output | Render (hosting) and Cloudflare (in front of it). No key, no Claude login, no evaluation runs; only what is in the GitHub repository | Runs are lost whenever the free service restarts, redeploys or spins down. Deleted by deleting the service ([DEPLOY.md](../DEPLOY.md)) |
| Names and reasons typed by visitors at the demo's gates | **personal** if a visitor types a real name, otherwise **unknown** | Stored in that run's files on Render; visible to anyone with the run's link | As above. The page asks visitors not to enter personal information |
| Visitor IP addresses | **personal** | Held in the demo server's memory for 10 minutes for the rate limit, never written to disk. Render and Cloudflare also see request metadata under their own policies, which were not reviewed | Memory: 10 minutes or until restart. Their logs: not checked |

**Not checked:**
- Render's and Cloudflare's own retention of request logs;
- any privacy notice for visitors to the hosted demo, which has none.

