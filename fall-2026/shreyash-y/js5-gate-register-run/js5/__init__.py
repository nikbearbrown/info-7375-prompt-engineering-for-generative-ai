"""JS5: the gate, the register and the supervised run, on top of Shreyash's JS4 agent.

Written by Claude Code after APPROVAL.md (0e8e8f5) and the tests (6dfa2a2). The decisions it
enforces are Shreyash's (inputs/answers-round1*.md); how each is computed is Claude Code's design.

  canon      canonical JSON, the fingerprint, one posting's identity
  state      the gate's records on disk: decisions, revocations, pause, ledger, run log, tracker
  gate       the approval predicate: evaluate, act, act_at_boundary
  proposal   building a proposal from a JS4 run, and rebuilding it at the effect boundary
  stage      the stage checks S1-S5 that turn Shreyash's reasons into rules
  evalset    the evaluation set C1-C8 (and two controls), before and after the stage checks
  retention  the retention lifecycle from REGISTER.md (dry run by default)
  register   reading register.json, the control plane"""
