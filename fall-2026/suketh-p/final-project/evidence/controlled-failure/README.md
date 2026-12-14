# The controlled failure: console logs

Each log starts with the exact command, run from the project folder, followed by its output and `exit=N`. The home folder is shown as `~`. Every line the command prints starts with PLANTED: the reply is a planted fault and the posting is synthetic (`eval/controlled-failure/README.md`). No model call and no request is made.

| Log | What ran | Result |
|---|---|---|
| [2026-12-14-cf-1.txt](2026-12-14-cf-1.txt) | The student's premortem, before the recovery: the planted reply (`4e838ede`) on the CF1 posting, scored against the student's CF1 label (`bfbf4076`). Rule 3's words are `("preferred",)`. | As predicted: the quote is found and passes the record check; Alex is ruled out (60 months asked, 36 with the co-op); the scorer reports a miss, a false exclusion and a misread of experience (recorded required, label preferred). Evidence in `runs/2026-12-14-cf-1/`. |
| [2026-12-14-cf-2.txt](2026-12-14-cf-2.txt) | After the recovery (`7ed4cfa5`, rule 3 names "nice to have" and its spellings): the same planted reply on the same CF1 posting (the same SHA-256 as cf-1), scored against the same label. | As the premortem's accepted fix requires: the quote is found and the record passes with rule 3's flag; the decision is worth a look and agrees with the label; the misread of experience (recorded required, label preferred) is counted apart under rule 3's flag. Evidence in `runs/2026-12-14-cf-2/`. |
