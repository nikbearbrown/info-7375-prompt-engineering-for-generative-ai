# 01 · Brief

I built Readback for PMs who rely on AI judges to apply a rubric consistently. My LIVE run with a SEEDED C2 variant shows the problem: on ES2010b, one judge used a narrower window around “the cited point” than the other. Their split survived regrade and produced the only WORDING card. [C2 report](../out/planted-dev/vague-C2/report.html).

I own the wording decision and the gate in this project. Teams whose features are graded, and users who rely on those features, can be affected when a score reflects a judge's interpretation rather than the intended rule. [Gates](05-gates.md).

I set the SEEDED pass bar at five of five planted clauses detected and zero of five control false flags. I compared agreement on the approved C2 rewrite against the SEEDED base across six held-out meetings. Agreement fell from 6/6 to 4/6. [Held-out result](../out/heldout-eval/result.json). Neither measure establishes rubric correctness. [Evaluation plan](../EVAL-PLAN.md).

I use Readback to stress-test existing clauses. I would avoid relying on it to certify a feature, fill in missing requirements, make high-stakes decisions, or send confidential inputs to a provider. [Data boundary](02-data-boundary.md).

I kept the general rubric input format from the October pitch and tested it on AMI recaps. I narrowed three planned judges to two from one family and cut C1 human labels. I returned to the rubric problem after considering direct recap fact checking. I also changed the film appendix's rule: Readback can now propose a limited wording edit, while I retain approval. [Film appendix](../_source/APPENDIX-METHODS-EVAL.md) · [Design](../DESIGN.md).

[← Previous: README](../README.md) | [Next: Data boundary →](02-data-boundary.md)
