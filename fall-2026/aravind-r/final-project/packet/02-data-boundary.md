# 02 · Data boundary

I use public meeting data and constructed examples for live evaluation. I keep personal review and submission materials separate.

| Data | Class and origin | Access, transfer and retention |
|---|---|---|
| AMI transcripts, summaries and selection metadata | Public corpus material. CC BY 4.0. [Attribution](../data/ami/meetings/README.md) | Used locally. Live judges receive only the context allowed for their clause. Source copies remain in the repository. |
| Ten recap JSONs and `items.jsonl` | Synthetic model outputs derived from public meeting material. [Provenance](../data/ami/PROVENANCE.json) | Locally available and potentially included in live prompts. Kept with the evaluation inputs. |
| Constructed PRD, system prompt, rubric and cases | Synthetic evaluation materials. [AMI inputs](../data/ami/rubric-v0.md) · [Frozen cases](../eval/planted-cases.json) | Rubric text used in live grading leaves the machine. The PRD and feature prompt are provenance for recap generation. |
| Judge and analyst requests and replies | Project evaluation records derived from the above | Live `claude -p` sends permitted content to Anthropic. Public inputs were selected for that purpose. Provider retention was not independently verified. |
| Ledgers, reports and cards | Evaluation records with public excerpts and generated results | Local by default. Selected evidence is tracked. The original LIVE dev ledger includes an absolute macOS path containing a local account name and directory layout. That is personal metadata. The preserved ledger is hash-chained and was not redacted. Later runs use relative paths after `3a64a28be`. |
| Cache and live-call state | Internal operational files | Local and ignored via `out/`. Clear the cache locally when no longer needed. Preserve the state for an active evaluation so the budget and one-shot record remain meaningful. |
| Private chat context and session transcripts | Personal | I keep these outside the project submission and do not publish them with the packet. |
| Stranger notes | Personal | Atharva Kadhe consented to his name, two browser screenshots and a redacted terminal transcript. Raw logs and identifying screenshots stay out of the repository. |
| Demo recording | Personal voice and screen plus project evidence | Published unlisted on YouTube ([https://youtu.be/tgfhNJm-b7c](https://youtu.be/tgfhNJm-b7c)); the file stays local and out of GitHub. |
| Authentication material | Personal or internal | Auth stays with the configured provider tooling. No credentials belong in the repository or in saved evidence. |

If I delete local output, tracked copies and remote history still remain. The original dev ledger is hash-chained, so editing its path in place would invalidate verification. [Dev ledger, seq 1](../out/dev-live-1/ledger.jsonl) · [Permissions](03-action-surface.md).

[← Previous: Brief](01-brief.md) | [Next: Action surface →](03-action-surface.md)
