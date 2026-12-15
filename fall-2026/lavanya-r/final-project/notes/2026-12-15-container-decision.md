# Container design decision

**Lavanya R · 2026-12-15, before the runner existed.** Choice between (A) one throwaway container per README run and (B) a fresh container per step carried over by snapshots.

**A** — One throwaway container per README run preserves files and dependencies between steps while keeping the entire run isolated from the host.

This changes the October brief's wording ("each step in a fresh container"): the container is now fresh per README run, not per step.
