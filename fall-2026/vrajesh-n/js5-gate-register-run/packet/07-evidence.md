# 07 Evidence

- The JS4 evidence matrix names a check for each claim about a posting and says whether it was run.
- The JS5 evaluation set tried to embarrass the agent: 34 of 44 traps skipped by the rule alone, 6 of 6 suspicious keeps kept (fooled), 6 of 6 controls kept.
- The claim graph recomputes every claim in the final report from saved records. One claim with no record was removed.
- 49 tests and 24 of 24 mutations are saved as outputs.

- [JS4 evidence matrix](../../js4-plan-evidence-memory/evidence-matrix.md) | expect: "Tool evidence matrix"
- [Evaluation results](../results/eval-results.md) | expect: "Items the agent kept but should have skipped"
- [Claim graph](../claim-graph.md) | expect: "UNSUPPORTED"
- [Mutation checks](../review/5-mutation-checks.txt) | expect: "24 of 24 mutations caught"
