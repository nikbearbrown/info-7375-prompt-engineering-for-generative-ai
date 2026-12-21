# Labeling rule — how a posting is hand-labeled for the final project

- **Rule:** Isaac's decisions — the JS1 labeling rule (steps 1–5 below), D7 (cut by
  must-haves, with a reason), D9 (skills: count missing **Required** skills, 3 or more → skip),
  D12 (labels `apply` / `skip`, 40 postings, 20 held-out).
- **Wording:** drafted by Claude on 2026-12-19 from those decisions.
- **Approved by Isaac before the first label:** 2026-12-20, confirmed in chat before labelling (rule commit `578e7c7`, labels `8539379`); changed during labelling by D21–D26
- **2026-12-20 (D19, Isaac):** [C1] and [C3] kept. [C2] replaced: no years written → pass, the
  title is not turned into years; only the title words the profile bans cut (step 1).
- **2026-12-20 (D21, Isaac):** step 5 gets back two JS3 FILTER v2 rules the first draft left out:
  a ceiling below 2 years → skip; several numbers → the largest.
- **2026-12-20 (D25, Isaac):** step 6 also counts Required concepts, met by any tool in
  `data/concept_evidence.json` (table drafted by Claude). Batch 2 was labeled with this standard.
- **2026-12-20 (D23, Isaac):** target_roles filled from a role catalog (`data/role_catalog.json`,
  drafted by Claude) and titles normalized by code before step 1 (`data/title_abbreviations.json`).
- **2026-12-20 (D22, Isaac):** step 1 is strict on `target_roles`: the title must name one of
  them; a role the user did not write (AI, ML, research, network) is cut.
- Replaces the JS1 rule (`labels/LABELING_RULE.md` in the working repository) for the final
  project only. The JS1 file stays unchanged as the record of JS1–JS3.

## Point of view

Judge as Aarav Patel, the fictional persona:
[résumé](../personas/aarav-patel.resume.json), [profile](../personas/aarav-patel.profile.json).
Read what the JD means, not whether words match.

## Steps

Go in order. **The first step that fails → `skip`; stop reading.** All six pass → `apply`.

1. **Title.** The title names one of Aarav's target roles (profile `target_roles`, the full list
   is at the top of `label_cards.md`; filled from the role catalog groups software engineering,
   backend, platform and infrastructure, devops and sre, D23). Word order is free, and spellings
   count the same: Back-End = Backend, Sr. = Senior, SWE = software engineer. None of them → skip, even if the work sounds close (for example AI, ML, research,
   network, security engineering) (D22: strict, what the user did not write is cut). A title with
   a word the profile bans (`exclude_title_words`: senior, staff, principal, lead, manager,
   director, head, quant, sales, intern, frontend, contract) → skip (D19). The title names a
   target role but the JD shows the work is not engineering (for example selling) → skip.
2. **Location.** In the US, or US remote, or one of several locations is in the US. No location
   written, or only "Remote" with no country → pass.
3. **Sponsorship.** Aarav needs visa sponsorship. The JD says it will not sponsor, in any words
   ("unable to sponsor", "must be authorized to work without sponsorship", "US citizens only",
   security clearance required [C1]) → skip. Not mentioned → pass.
4. **Salary.** A salary is given and its top is below Aarav's minimum (`min_salary`, $75,000 a
   year) → skip. Not given → pass.
5. **Years.** Only years the JD writes count; no years written → pass. The title is never
   turned into years (D19).
   - **Too many:** the JD asks for more years than Aarav has plus his stretch (2 + 2 = 4), so 5 or
     more years → skip. Several numbers → the largest is the requirement ("5+ years, including 3+
     years of infra" → 5). A range counts as its first number ("3–5 years" → 3). (JS3 FILTER v2)
   - **Ceiling too low:** the JD caps experience below Aarav's 2 years ("no more than 18 months",
     "0–1 years") → skip. "New grad" alone is not a ceiling. (JS3 FILTER v2 A, D21)
6. **Skills (D9).** List the **Required** skills: named technologies (languages, frameworks,
   databases, cloud platforms, tools) under Requirements / Minimum qualifications / "You have",
   or in the body when there is no such section. Count how many are **not** on Aarav's résumé
   (`skills[].keywords[]`; the same tool under another name counts, e.g. Postgres = PostgreSQL,
   Golang = Go). **3 or more missing → skip.** 0–2 missing → pass.
   - "One of Java, Go or Python" is one requirement; it is met if Aarav has any of them.
   - Preferred / Nice to have / Bonus skills are **not** counted.
   - **Concepts (D25):** a Required concept written in general words (for example "distributed
     systems", "machine learning", "CI/CD") counts when it is in the concept table
     (`data/concept_evidence.json`). It is met when Aarav has ANY tool the table lists for it
     (distributed systems: Kafka counts). Not met → one missing, counted together with missing
     tools. A general word that is not in the table is still not counted.
   - **No double count (D26):** when the JD also requires a tool from that concept's own list
     ("machine learning frameworks such as PyTorch"), count only the tool: one requirement is one
     missing item.
   - No named Required skills and no table concepts at all → 0 missing → pass.

## Added by Claude, for Isaac to confirm before labeling

These are not in Isaac's earlier decisions. Isaac keeps, changes or deletes each one before the
first label.

- **[C1]** A required security clearance counts as "will not sponsor" (clearances need US
  citizenship).
- ~~**[C2]** Senior / Staff / Principal / Lead / Manager in the title counts as more than 4 years.~~
  Replaced by Isaac (D19): see step 1 and step 5.
- **[C3]** Step order: skills moved from step 3 (JS1) to step 6, because counting Required skills
  takes longest. Order changes only which step a skip names, never apply vs skip.

## What to write for each posting

In `labels.csv`:

| Column | What goes in it |
|---|---|
| `label` | `apply` or `skip` |
| `step` | The step that failed (1–6), or `-` for apply |
| `missing_required` | Step 6 only: the missing Required skills, separated by `;` |
| `reason` | One line: why, and the JD sentence that decided it (copy a few words) |
