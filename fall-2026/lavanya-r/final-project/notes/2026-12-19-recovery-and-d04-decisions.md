# Recovery, signal approvals and the d04 fix (Lavanya R, 2026-12-19)

Written after the first approved dev-and-failure run (out/dev-2026-12-19-b), before any
change to signals or prompts. Saved unchanged.

1. A. Replay the real f16 receipt with a seeded `fail` verdict. Show the result before and after the fix. Record the five real Claude judgments separately so the seeded failure is clearly identified.
2. Approve all three phrases.
   * Network `Temporary failure in name resolution`
   * Network `Failed to establish a new connection`
   * Warning `DeprecationWarning`
3. (b) Fix d04. Give Claude the project's relative file paths and working directory so it can distinguish a wrong filename from a runner problem. Verify cited paths against the actual file list.

I approve this development change. Show the new gate before rerunning. Keep the held-out set sealed throughout tuning.
