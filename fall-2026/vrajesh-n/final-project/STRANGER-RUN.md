# Stranger run

## The stranger's run

Vrajesh's account, verbatim (typed 2026-12-21 in the Round 1 question page; `packet/vrajesh-answers-round1.txt`):

> well i did asked 2 type of user
> 1) Techincal - For technical user who is software engineer it was easy for him to go through the setup and readme although he used claude to setup and stuff, but still it took him so long to setup he did stuck in some place like he was not able to understand the process like my filters at fits where very staggered, which i eventually solved other thing was that before the system was more like installing lot of dependencies and stuff and usually based in windows like library and stuff however the person i asked wass using mac so it caused that they need to understand and ask claude again and agin with those library fixes
> 2) Non Techincal  - Non techincal guy studying Regulatory affairs was not able to understanbd most of the thing from readme he was not able to start the app at all , i  did asked him and send link of my github and aksed him to use claude to undderstand and install still not able to use then i decided to make a complete weebsite and host it with extension so then they were able to easily understand and go through the project
>
> so my previous project wass this "https://github.com/Vrajesh-works/proxa"

Facts around it (Claude, from the git history):

| | |
|---|---|
| Who | Two people, both by Vrajesh's account above: a software engineer (technical) and a student of Regulatory affairs (non-technical). Neither built Proxa |
| Machine | The technical user was on a Mac; the other machine is not recorded |
| Date | Not recorded; before the hosted site, so before 2026-12-20 |
| Which version | The earlier repository, https://github.com/Vrajesh-works/proxa, run from its README. **The final version here has not had a stranger run** |
| Where they got stuck | Technical: the fit filters were confusing; Windows-centred dependency setup on a Mac, fixed by asking Claude again and again. Non-technical: could not start the app from the README at all, even with Claude's help |
| What changed because of it | A hosted website with the extension, so nothing has to be installed from a terminal: hosting `2a3af2c`, `529bf3c`; filters rebuilt in C14 `d1d98e1`; a one-click connector instead of a terminal install, C15 `025c62c`; self-update, C17 `cdf4513` |

## Fresh-clone run by Claude (not a stranger)

On 2026-12-21 Claude (Opus 5.5) cloned the public repository into an empty folder on the build machine and ran the
README's commands: Node 22.15.1, npm 11.7.0, Git 2.49.0; commit `3875d5b`; `npm test` 190 of 190; `npm run eval` 22
caught, 4 known gaps, 0 other misses; `npm run serve` (on port 8090, because 8080 was in use) served the landing page,
the app, the privacy page and the scripts. Log: `evidence/66-fresh-clone-claude.txt`.

What this does not show: it ran on the machine that built the project (Node, Git and Chromium already installed), by
the builder's assistant, who knows the README. It did not load the extension, install the connector or sign in.
