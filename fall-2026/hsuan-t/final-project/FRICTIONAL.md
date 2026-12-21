# FRICTIONAL — final project

My decisions while building this project, 2026-12-19 to 2026-12-20, in my own words from my chat with
Claude. Each entry gives my words (原話), an English translation of them, what happened, and the
commits. The English lines under "My words" are translations of the Chinese quoted below them;
"What happened" and "Trace" are compiled from the task log and git history.
Earlier work on this agent (JS1-JS5) is logged in the FRICTIONAL.md of my JS1-JS5 course folders.

## 1. Years: no years written means pass, and the title is not turned into years

**My words:** If it is not something I clearly banned in the profile, a job that writes no years
just passes. Don't convert the title into years.

> 原話：「c2 只要不是我有在 profile 明確禁止的 沒有寫年資的就直接放行 不用換算成年資」

**What happened:** Claude's first labelling rule had a C2 rule: Senior / Staff / Lead in the title
counts as more than 4 years. I **rejected** it. Only words I ban in the profile cut a title.
Later, Claude's draft had left out two rules from my JS3 filter (a ceiling below my years cuts,
and the largest number counts); those went back in (D21).

**Trace:** `00372b8` (D19), `26aa111` (D21), [labels/LABELING_RULE.md](labels/LABELING_RULE.md)

## 2. The fake persona is a pain, but I kept it

**My words:** Judging with this fake one is quite a pain. Was it committed to the cloud? Can I
switch to my own résumé, but you don't commit it? ... Keep Aarav, and put the skill list at the
top of the cards.

> 原話：「用這個fake one 的去判斷蠻麻煩的誒，這個有commit 到雲端嗎？ 我能換成我自己的履歷嗎 但你不要幫我commit? 這樣可以嗎」「維持 Aarav，把技能清單加到卡片最上面」

**What happened:** Claude said the brief keeps real data off the submission. I **accepted** that
and kept the fictional Aarav, and I **modified** the cards: his skills go at the top so I can
label faster.

**Trace:** [labels/make_cards.py](labels/make_cards.py), [personas/](personas/)

## 3. Target roles are strict, and the program helps with title spellings

**My words:** If I didn't write AI in target roles, shouldn't it be cut? I think we can be
stricter: if the user didn't write it, cut it; if they wrote it, keep it. That is closer to what
the user really filled in.

> 原話：「如果我在 target role 里面没有写 AI 的话，那不就应该刷掉吗？ 我觉得可以严格一点，这样子使用者没写就刷掉，写了才留着，比较真实还原使用者填的资料。」

Then: clean the title first (spaces, odd spellings), then judge. A non-native speaker, and even a
native speaker, doesn't know every title that counts as software engineering. Instead of making
the user search and type each one, give a list: pick software engineering and its titles are added
to target roles. The user reviews it and deletes what they don't want.

> 原話：「那可以让 AI 介入一下嗎，把 title 整理，去掉这种空格，或是奇怪的表示方式，然后再判断…与其叫使用者自己一个一个上网搜，然后自己打，我们可以提供一个 list， 就是如果你选软体工程的话，他就帮你把这个 list 加到这个 target role…那使用者可以自己去 review 一下，然后他可以自己再做删减的动作。」

**What happened:** Claude had suggested a broad list; I chose strict (D22). The role catalog and
title normalization were my idea; code does the title cleaning, not AI (D23). Claude removed
"systems / product / application engineer" from the catalog because they matched AI and security
titles.

**Trace:** `3f09c43` (D22), `ef21aec` (D23), [data/role_catalog.json](data/role_catalog.json)

## 4. The first 40 labels were too easy, so I labelled 20 more

**My words:** Done labelling, but there was little to argue about: they were all cut by title or
years, basically none for the job content. So for the code's judgment this doesn't mean much.
... OK, then give me 20 more.

> 原話：「標完了，但這次都比較沒有爭議，都是標題或是年資不服 就被刷掉了， 基本上没有碰到，因为 工作内容描述而被刷掉的。所以这个对程式码判断来说好像没有太大的意义」「喔 行 那再給我20 筆吧」

**What happened:** Batch 1 had 2 apply out of 40, so a held-out set would hold about 1 apply. Batch 2
took 20 postings that pass steps 1-2. Then all 60 were split dev 30 / held-out 30 before any tuning.

**Trace:** `8539379` (batch 1), `508fa43`, `c049ff3` (batch 2), `e7e0a95` (split)

## 5. Concepts count at step 6, proven by tools

**My words:** Add concepts like this, for example having worked with pub/sub or P2P networking:
less technical, but it is what you tell people you built. ... A table of the tools each concept
uses, and a match means pass. For example, if a job wants chart analysis, having used Grafana is a
strong signal. ... I think we can do it now, because I am labelling these 20 by that standard, and
the first 40 were mostly cut early, so they shouldn't be affected.

> 原話：「把这种概念加进去，比如说接触过PopSub， 都是接触过 P2P networking engineering 这种比较非技术的，但是是一个概念」「比如说如果之前要有分析图表的能力，那用过 Grafana就算是一个很强烈的讯号，是吧」「我觉得可以先做，因为我现在这20笔标的方式就是按照那样子的标准去做的。」

Then I noticed: this makes it stricter again. A matched skill counted before; now concepts add a
new way to be missing.

> 原話：「那现在这样的判断方式，等于是又变得更严格了。」「恩 A（去掉重複）」

**What happened:** Claude recommended writing concepts as future work because of the deadline; I
**rejected** that and built it now (D25). Claude found a double count ("machine learning frameworks
such as PyTorch" counted twice) and offered A (count once) or B; I chose A (D26).

**Trace:** `885b4ac` (D25), `f692eb0` (D26), [data/concept_evidence.json](data/concept_evidence.json)

## 6. Résumé depth stays with me at the gate (unresolved)

**My words:** If a JD wants high-throughput, low-latency distributed experience and the résumé only
says he took a distributed systems course, strictly it should not fit; even if he applies, his
chance is low. Does the code look at the résumé for this? ... So the code can only cut the clearly
unqualified? ... Then keep it like this for now.

> 原話：「如果 JD 要求 hight-throughput, low-latency 的 distribution experience, 履历就说他上过 distribution system的课。那这种状况严格判断来说应该不符合…所以就算他投递了，被选上的几率也不高。」「那先維持這樣吧。」

**What happened:** The code reads only the skill list, not work or projects. Letting Claude judge
depth would break "AI reads, code decides", so depth is judged by me at the gate (D27). This is
still open: 3 of the 9 wrong applies in held-out are depth cases, and one seeded trap fooled the
agent this way.

**Trace:** [EVAL_REPORT.md](EVAL_REPORT.md) §5-§6

## 7. Recovery review of the planted bad quote

**My words:** Of course it has to be checked. If the original sentence is not found, the AI made it
up, so the user must be told and decide. ... Ask again once, then check again. After asking again,
only if it is still the same, hand it to the user. Checking that the number matches is also a good
extra step. But how do we check it? Isn't it all done by the AI?

> 原話：「那當然要檢查啊 如果沒有查到原始句子 就代表ai 亂編的，那就要報給使用者知道，讓使用者自己去判斷」「重新問一次之後 如果還是依樣，才交給user 判斷。檢查數字是否一致也是不錯的額外步驟。但要怎麼確認啊？ 不都是ai 在做嗎？」

**What happened:** Claude explained the number check would be code reading the digits in a quote
already found in the posting. Both of my changes touch the decide code, which is frozen after
held-out, so they are future work.

**Trace:** `06a4e7f`, [failure/RECOVERY_REVIEW.md](failure/RECOVERY_REVIEW.md)

## 8. Judging the audit myself: two "docs only" answers were not enough

**My words:** Fix what should be fixed; only bring me what really needs discussion. ... (F11) That
is not OK. Test it separately: run them through the prefilter and see if it agrees, so my labels
mean something. (F12) A failed fetch is not retried? Then what? This feels like it needs fixing.

> 原話：「你把該修的都修，真的要跟我討論的再拿出來」「那不行啊 那你要單獨測一下，把他們放過 preflight 看看這樣的情況下是否一致，這樣我標的才有意義」「抓失敗 不會重是嗎？ 那怎麼辦呢 這感覺要修誒」

And on years (F13): with 2 years of work, up to 4 is fine; "4+" is still OK; 5+ is a stretch. No
lower limit is needed; new-grad-only jobs are cut by another rule. On prompt injection: it doesn't
matter, this app has nothing worth injecting.

> 原話：「最高是4年。如果说5年以上或者是4+的话，就比较勉强。4+的话还可以啦，但的确不需要有下限」「prompt injection 那个没差，这个 app 没什么好 inject 的」

**What happened:** I judged all 17 findings one by one ([docs/09-audit-note.md](docs/09-audit-note.md)).
For F11 and F12 Claude had only changed the docs; I **rejected** that. F11 got a check on batch 1:
the prefilter cut 31 postings and I had labelled all 31 skip. F12 got one retry. I **rejected** the
prompt-injection part of F17.

**Trace:** `1f95e0c` (F11, F12), `2155c39`, [evidence/f11-prefilter-vs-labels.txt](evidence/f11-prefilter-vs-labels.txt)

## 9. Trying it on my own résumé, and the gate that took one answer for 20 jobs

**My words:** Can I try it? If I switch to my résumé, I run it once and see what jobs it picks.
... Why the whole list? If there are jobs I want and jobs I don't, do I approve or refuse? ... Make
it a checkbox per item: approve, refuse or defer. What do you think, or what do you recommend?

> 原話：「那我能試用看看嗎？ 教我怎麼用 如果要換成我的履歷 是跑一次 我看篩出來的工作如何」「为什么是整份清单呢？如果里面有我要的，然后又有我不要的，那我到底要 approve 还是 refuse？」「修成 讓每一個選項後面都有 checkbox. 是 approve, refuse or defer 你看可好？ 還是你推薦怎麼做」

**What happened:** My résumé stays in `personal/`, which git ignores; Claude added `--persona` for
that. The live run read 40 Cloudflare postings and called 36 apply. Claude called the whole-list
gate a design flaw and first advised writing it as a known limit; I wanted it fixed. I **modified**
Claude's answer and Claude **modified** mine: per card, as I asked, but by typing card numbers at
the terminal instead of checkboxes, because a file can be edited by any program and would skip the
"a real person typed it" rule.

**Trace:** `f0782ef` (`--persona`), `6290151` (per-card gate), [GATE.md](GATE.md) §5

## 10. What I learned

**My words:** I learned that you cannot trust AI output. We need a human way to check it, and that
is the most valuable thing right now. AI produces output very fast, but how do you know it is
right? Having a person compare its output one item at a time is not reasonable or practical. So we
have to find a way to prove the AI's output is reliable. That is like proving things in natural
science with code: code is a fixed process. We turn our idea into logic, then cross-check, and see
how well it matches. That can serve as a reference and lets the user use it with more peace of mind.

> 原話：「我觉得就学到不能相信AI的输出。我们需要用人为的方式去验证那这个才是现在最有价值的事情。AI产出速度产得很快，但是你要怎么知道它产的输出是对的？那与其让人针对它的输出一个一个去比对这种不合理的或是不实际的想法，我们就要想办法证明 AI的产出是可靠的。那就会像我们在自然科学的用code去证明，因为 code是一个固定的流程，把我们的想法做成一个逻辑，然后交叉比对。看匹配度高不高。这就可以作为一个参考，让使用者用的也比较安心」

## 11. After running it on my own résumé

**My words:** Running it on my own résumé, I think it is quite good, because it truly reflects the
data I filled in. If you want a slightly stricter filter, write it stricter and don't add
everything. The more you write on your résumé, the more jobs match on the surface. Whether you can
really do the job is up to you. So it depends on the user's own habits. I think it is quite good.

> 原話：「目前用我自己的履歷跑下來，我覺得還不錯。因為它就真實反映了我填進去的資料。所以你想要嚴苛一點點的過濾，你就寫得嚴格一點，不要把所有東西都加進去。因為就等於說你履歷寫得越多，那表面上match的職位就越多嘛。那你是不是真的你能夠勝任的那就得看你自己了。所以這就是根據使用者自己的習慣。所以我覺得還不錯」

## 12. Still unresolved

- Held-out precision is 0.50, under my 0.70 line ([EVAL_REPORT.md](EVAL_REPORT.md) §1).
- Years written only under "You might thrive" (ISSUES 3.1) and ML / security titles passing the
  title check (9.1) cause wrong applies; left unchanged so the held-out result stays clean.
- Résumé depth (entry 6).
- On my own résumé, 36 of 40 were apply: for someone with many skills the rules cut little.
