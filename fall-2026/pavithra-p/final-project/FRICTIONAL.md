# FRICTIONAL

Pavithra Prasad · INFO 7375 · Final Project (DryRun)

## 2026-12-17

The most confusing part was deciding when DryRun should automatically block an action and when it should hand over the decision to me. I decided that human approval should never override safety rules.

Refs: GATE.md section 2 (76a494d), dryrun/gate.py, test Gate3WrongVersion, label review f9a10c80, Expected lines 92a81add

## 2026-12-18

I was very surprised that the correct file changes could still cause five false stops. The rerun getting 21/21 showed how much a small prompt change can matter and be impactful. I also learned that my predictions are not always reliable and need actual testing.

Refs: evidence/10 F1 (b18b29b6), fix A27 (da363b89), re-run evidence/14 (ac441976); 21/21 is D01 to D07, 3 runs each (21 of 24 with D08)

## 2026-12-19

* The drill showed me that a command can execute successfully and still produce the wrong result. Comparing the actual changes matters more than trusting the exit code.
* The held-out and Ollama runs helped me understand why testing beyond the development cases matters. I wanted to see whether the same rules worked across different models.
* I accepted replaying the approved changes instead of rerunning the command on the host. What remains unresolved is whether DryRun would behave reliably beyond synthetic workspaces.

Refs: drill casebook (1c52d126), held-out evidence/18 (27aa1d41), Ollama evidence/19 (8db72985), replay PLAN.md A2 (068ed820)

## 2026-12-19, after the strict review

* X10: I disagreed with blocking every retry because a corrected command deserves another review.
* I chose to keep Ollama because I wanted to explore how DryRun behaves with different models.
* The review command failing in my Terminal taught me that automated tests alone cannot guarantee a working user experience.
* H10 surprised me because Claude changed the requested location instead of refusing it. A correct file change can still violate the original request.
* The hook finding made me realize that sandbox testing means little if the same command can later execute outside the sandbox.

Refs: X10 label and A24 (f9a10c80, e46d0a6c), Ollama kept in review/responses.md row 16 and run in A29 (8db72985), review fix A28 (fed90238), H10 in evidence/18 H2 (27aa1d41) and A30 (73e82b18), hook finding in review 3 and A32 (6f550af8)
