# Smoke run 1: the first end-to-end SEEDED run, on a scratch copy of this folder (not the real notes)

Run 20261130T222139Z-SEEDED at about 17:23 EST on 2026-11-30, in a copy of this folder made outside the repo, with the
code as of commit ba5fa43d plus the uncommitted watcher, claims, checks, edges, report and
check-report modules. The real notes in runs/memory/ were not touched. Files here are copied unchanged.

It worked end to end: both watchers wrote, B's first write was rejected as stale and it re-read (no
overlap) and wrote v0002, every edge held and check-report passed. It also showed three things the code
then changed, before any real run:

1. The instruction-text flag fired on a real Klaviyo sentence, "You are an AI-native technical leader
   who stays hands-on ..." (greenhouse:klaviyo:8004625003). That is not an instruction: the pattern
   "you are an AI" was too wide. Narrowed to "you are an AI assistant/agent/model/...".
2. The sponsorship check failed 4 of 5 "not stated" claims on the EEO sentence "We do not discriminate on
   the basis of race, ethnicity, citizenship, ...". Non-discrimination text is not a statement about work
   authorization. The check now skips sentences that are non-discrimination boilerplate, and still reads
   every other sentence with the wider term list.
3. The location check failed Linear's Product Engineer (ashby:linear:0c7c2e26-...). Two reasons, one real:
   - real: one of the claim's four supporting quotes is the pay sentence ("For US-based candidates, the
     expected cash compensation range for this role is $174,000—$245,000."), JS3's false friend 4. The
     check now fails a location claim whose quote is about pay, not place.
   - not a restriction: "This role is open to candidates based in North America" includes Boston, and
     "connect in person through team off-sites" is not a place of work. North America is now an accepted
     place; a sentence about how work is done that names no place is reported for a person to read
     ("not checked") instead of failing the claim.
