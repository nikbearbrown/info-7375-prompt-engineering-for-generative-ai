# FRICTIONAL

Honest log of what I tried and what happened. Dates are Eastern time.

## 2026-12-13 — a classmate's file truncated in my clone
A `git pull` that evening left one large JSON file in another student's folder cut off
at 1.7 MB of 5.7 MB. Found on 12-18 when `git status` showed it modified. Restored with
`git checkout -- <file>`. Learned: never run `git add .` from the repository root.

## 2026-12-18 — two clones
I had cloned the course repository twice (`~/Documents/GitHub/...` and
`~/Downloads/course-repo`). Claude first put the files in the wrong one; I caught it.
The Documents copy was never committed.

## 2026-12-19 — push rejected
`git push` was rejected because classmates had pushed in the meantime. Fixed with
`git pull --rebase` and pushing again.

## 2026-12-19 — the order of writing vs committing
The cases and my own held-out cases were committed first (884d7f91), then the contract and
premortem, then the code. But Claude drafted the code in its own workspace while I was
still reviewing the contract. Git shows the code *entered the repository* after the
contract; it does not show it was *written* after. I am saying so here rather than
letting the commit order imply more.

## Unresolved
> **[Weiting: add anything still open, and what you changed in the contract or cases.]**
