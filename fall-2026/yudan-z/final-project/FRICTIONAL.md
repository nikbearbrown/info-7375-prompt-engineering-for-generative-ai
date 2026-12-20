# FRICTIONAL — where it was hard, in order

Yudan Zhou · 2026-12-19 to 2026-12-20. Each row points to the commit where it shows. My own words are quoted in Chinese, as I typed them, with a translation.

| When (ET) | What happened | Commit |
|---|---|---|
| 12-19 16:52 | I first chose to write new rules and label 40 new postings myself. Then I asked "这些之前不是有吗" ("didn't we already have these?"). We reused my JS3 and JS5 labels and deleted the new sheet. | `337b418` → `60ca89e` |
| 19:33 | The plan, fixtures and tests were committed before any code. The failing test run at that point was **not saved**; only the commit order shows it. | `60ca89e` |
| 19:38 | The live run's career links did not open for me ("链接打不开" — "the links won't open"). Claude saved the full text of the 10 postings to `FULL-TEXT.md` so I could read them. | `0a13dba` |
| — | Long messages mixing English and Chinese confused me. I said "以后语言不要混" ("don't mix languages from now on"). It still happened several times after that. | — |
| 20:28 | I said "10需要美国人不可以" ("10 needs a U.S. person, not OK"). Claude checked the text: the sentence is in item 9. I confirmed "是9" ("it's 9"). Items 1–6 I had read in JS5 on 12-13; I kept that judgement. | `883ab9a` |
| — | Claude tried to show that `decide` refuses Claude by running it from its own shell. The tool's safety check blocked it. That check rests on unit tests only. | — |
| 20:36–20:41 | A separate review found 21 problems; 7 were real bugs, including one that let a hand-written record count as my approval. All fixed with new tests. | `4b83508`, `aae8bf8` |
| 20:52 | Clean-clone test: the first command failed because my Desktop is not where the command assumed. | `f732d5c` |
| 20:53–21:10 | I asked "我不念只操作行吗" ("can I just operate, without reading aloud?"). I chose text captions instead of my voice. Captions went from English to English + Chinese and back to English only. | `88d1408` → `207ae74` |
| 21:13–21:26 | Three takes: the first showed my Windows user name; the second skipped the passphrase because memory had already removed the item; the third is submitted. | `c998393`, `3a41b44`, `583511a` |
| — | I first wanted to skip GitHub because many classmates had not used it. After hearing it is in the brief, I decided to upload. | — |

## What I would do differently

- Read every proposed posting again, not only the new ones.
- Ask for short messages in one language from the start.
