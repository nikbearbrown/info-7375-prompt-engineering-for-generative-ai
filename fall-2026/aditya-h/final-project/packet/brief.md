# Brief: ProductLens AI

Aditya Hasija · written: 2026-12-14 · gate document 1 of 6 · links: [data-boundary](data-boundary.md), [plan](plan.md), [gates](gates.md)

> **Provenance:** every answer below is Aditya's own text, typed in chat on 2026-12-14 (interview round 1; sections 4 and 9 revised in round 2) and copied word for word by Claude Code. Claude Code wrote the section headings and the questions. Raw copies: [round 1](../interview/round-1-raw.md), [round 2](../interview/round-2-raw.md).

## 1. The need

PMs often struggle to determine whether a feature is worth investing time and engineering resources in, especially during early-stage discovery. From my October 25 test, I identified the need for a more structured research process where claims can be traced back to evidence rather than simply trusting a convincing ChatGPT response.

## 2. Who owns it

I own ProductLens AI and its workflow for this project. In a real organization, the product manager responsible for the feature would own the workflow and be accountable for the decisions made using its output.

## 3. Who is affected

The engineering team, designers, business stakeholders and end customers are indirectly affected by the findings, as they influence what gets prioritized and built. Authors of the cited sources are also affected if their research is misrepresented or taken out of context.

## 4. What success looks like

A successful brief contains key findings, risks, success metrics and at least one actionable experiment with a measurable success threshold. Every supported claim must have a quotation verified against its original source, and any numbers in the claim must appear in the quotation. The evaluator checks whether the evidence actually supports the claim's meaning, which is then reviewed by the human at Gate 2. Assumptions must be clearly labelled, and both human approvals must be recorded before the final brief is exported.

*Revised 2026-12-14 (round 2) after Claude Code pointed out that code can check a quote exists but not that it supports the meaning. Original wording: [round-1-raw](../interview/round-1-raw.md).*

## 5. What makes the result unacceptable

A brief is unacceptable if it contains fabricated sources, misleading statistics, unsupported claims presented as facts, unresolved contradictions or experiments without measurable outcomes. Removing all useful findings just to achieve perfect evidence-verification scores is also a failure.

## 6. What it is not for

ProductLens must never make a final go/no-go decision, access confidential company or personal data, conduct real A/B tests, access external accounts beyond the explicitly authorized model connection, or automatically publish its findings. It is a decision-support tool, not a decision-making authority.

## 7. When it would be inappropriate to use

ProductLens should not be used for high-stakes medical, legal, financial or regulatory decisions, or decisions affecting specific individuals. It should also not be used when the available evidence is insufficient, outdated or irrelevant to the proposed feature.

## 8. What decision stays human

ProductLens always hands the research findings, risks, assumptions, recommended metrics and experiments back to the PM. The decision to build, reject, prioritize or further investigate a feature must always remain with the human.

## 9. What changed since the pitch, and why

My original October 14 pitch was the AI Product Failure Lab, which focused on identifying potential product failures. By October 25, I had evolved the idea into ProductLens AI, a broader research and decision-support tool for PMs. The November film and PRD expanded this into a web-based platform. For the final project, I narrowed the scope to a Python-based CLI with a frozen evidence corpus, specialized research agents, deterministic validation and human approval gates. I wanted to prioritize reliability, measurable evaluation and human control over building a polished interface within the limited time available.

*Revised 2026-12-14 (round 2) to correct the pitch dates. Original wording: [round-1-raw](../interview/round-1-raw.md).*
