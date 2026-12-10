# TRIAL RUN BEFORE THE PREMORTEM: an order slip, preserved

- **What this folder holds:** the output of `python3 -m js5 run --name planted_naive_workplace --plant naive-workplace`.
- **Who ran it, and when:** Claude Code ran it once, as a smoke test of the planted path, on 2026-12-10, a few minutes before 04:06Z.
- **Why that is a slip:** the run came **before** the premortem was written and checkpointed. The assignment, and Aditya's instructions, require the premortem first.
- **What this does to the prediction:**
  - The core result is no longer a blind prediction: the checker reports `CONTRADICTED` on S50's "Fully remote (United States)".
  - [`packet/pre-mortem.md`](../../../packet/pre-mortem.md) says so.
  - It locks only predictions that had **not** been observed when it was committed.
- **Nothing here was edited.** The files were moved unchanged from `out/runs/planted_naive_workplace/`.
