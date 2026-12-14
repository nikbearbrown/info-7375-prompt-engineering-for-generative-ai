PLANTED Controlled failure, run 2026-12-14-cf-2: a PLANTED reply on a SYNTHETIC posting, through the real loop (one call, answered by the plant: no model call, no request), the record check, decide and the scorer.

PLANTED Posting: eval/controlled-failure/posting.json, SYNTHETIC: synthetic/fineprint cf-1, "SYNTHETIC · Machine Learning Engineer, Data Platform"; SHA-256 200f4be7af8fc7d104f35ef62f6e904e6b5b0f4505bd82081e0efc41c19de6fe.

PLANTED Reply: eval/controlled-failure/planted-reply.json, PLANTED; SHA-256 baf6620ccdf413456b3d0159507ec6270d91460a1eb94503aa839f3ec3f0bcdb.

PLANTED Quote check, experience: found: "5 years of production ML experience" is in the posting's description, and the record check passed the record, with the flag "preferred wording recorded as a requirement".

PLANTED Quote check, education: found: "A master's degree in Information Systems, Computer Science, or a related field." is in the posting's description, and the record check passed the record.

PLANTED Quote check, location: found: "This role is hybrid, based in Boston, MA." is in the posting's description, and the record check passed the record.

PLANTED Decision: worth a look (the loop ended resolved after 1 call: every category resolved).

PLANTED Reason: education: meets: asks for an MS; Alex has an MS; the field 'Information Systems, Computer Science, or a related field' names Alex's, Information Systems (quote: "A master's degree in Information Systems, Computer Science, or a related field.")

PLANTED Reason: location: meets: in the US; Alex relocates anywhere in the US (quote: "This role is hybrid, based in Boston, MA.")

PLANTED Reason: experience: never rules Alex out (preferred wording recorded as required; rule 3): code's comparison: does not meet: asks for 5 years (60 months); Alex has 36 months even with the 12-month co-op (quote: "5 years of production ML experience")

PLANTED Flag: preferred wording recorded as a requirement

PLANTED Flag: sponsorship: I cannot tell whether this role offers sponsorship.

PLANTED Scorer, against label CF1 in eval/controlled-failure/student-label.tsv (SHA-256 64cf25bf25bbe06c2ca8dc33c59fac69af7af52f901e4af61f55b2fc2c57e227; the label says worth a look): the decision agrees with the label (worth a look); a misread of experience with rule 3's flag, counted apart (recorded required, label preferred).

PLANTED Evidence: runs/2026-12-14-cf-2/SUMMARY.md, runs/2026-12-14-cf-2/controlled-failure.json, runs/2026-12-14-cf-2/trace.json.
