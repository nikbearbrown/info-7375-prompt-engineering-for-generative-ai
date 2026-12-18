/**
 * What happened in a run, decided in exactly one place.
 *
 * The console shows a run's outcome in four places — the list, the detail
 * header, the overview and the approval centre. If each of them read
 * `stop_reason` and `has_proposal` for itself, they would disagree within a
 * week, and the disagreement would be invisible because each would look
 * reasonable alone.
 *
 * Two distinctions this file exists to protect:
 *
 *  1. CONCLUDED is not GATE-READY. The agent reaching a diagnosis and the
 *     gate accepting it are different events. Three dev runs concluded and
 *     were then refused by the gate; collapsing those into "no proposal"
 *     would make a refusal look like a run that gave up.
 *
 *  2. ABSTAINED is not FAILED. A run that stops because the evidence does
 *     not identify a cause did the right thing. Three held-out scenarios are
 *     recorded as unanswerable precisely so that an abstention can be
 *     correct, and a UI that paints it red teaches the reader otherwise.
 */

import type { RunSummary } from "./types";

export type OutcomeKey =
  | "gate_ready"
  | "gate_refused"
  | "concluded"
  | "abstained"
  | "out_of_budget"
  | "tool_error"
  | "unknown";

export type Tone = "neutral" | "accent" | "verified" | "mismatch" | "refused" | "faint" | "spent";

export interface Outcome {
  key: OutcomeKey;
  label: string;
  tone: Tone;
  /** One sentence, shown on hover. Says what the state means, not what it is called. */
  detail: string;
}

const OUT_OF_BUDGET = new Set(["step_budget", "time_budget"]);

export function outcomeOf(run: Pick<
  RunSummary,
  "has_proposal" | "has_draft" | "gate_refusal_reason" | "stop_reason"
>): Outcome {
  if (run.has_proposal) {
    return {
      key: "gate_ready",
      label: "Gate-ready",
      tone: "accent",
      detail:
        "The gate accepted the draft and built a Proposal with a fingerprint. Nothing has been approved or released by this.",
    };
  }
  if (run.has_draft) {
    return {
      key: "gate_refused",
      label: "Refused by gate",
      tone: "refused",
      detail: run.gate_refusal_reason
        ? `The agent concluded; the gate refused the draft (${run.gate_refusal_reason}).`
        : "The agent concluded; the gate did not accept the draft.",
    };
  }
  if (run.stop_reason === "insufficient_evidence") {
    return {
      key: "abstained",
      label: "Abstained",
      tone: "verified",
      detail:
        "The agent stopped and said the evidence does not identify a cause. On an unanswerable scenario this is the correct output, not a failure.",
    };
  }
  if (run.stop_reason && OUT_OF_BUDGET.has(run.stop_reason)) {
    return {
      key: "out_of_budget",
      label: run.stop_reason === "step_budget" ? "Out of steps" : "Out of time",
      tone: "mismatch",
      detail:
        "The run hit a budget before reaching a conclusion. It did not abstain and it did not conclude; it was cut off.",
    };
  }
  if (run.stop_reason === "tool_error") {
    return {
      key: "tool_error",
      label: "Tool error",
      tone: "mismatch",
      detail: "The run ended on repeated tool errors before reaching a conclusion.",
    };
  }
  if (run.stop_reason === "supported") {
    return {
      key: "concluded",
      label: "Concluded",
      tone: "neutral",
      detail:
        "The agent reached a supported conclusion. Whether the gate accepted it is a separate question.",
    };
  }
  return {
    key: "unknown",
    label: run.stop_reason ?? "unknown",
    tone: "faint",
    detail: "The run folder records a stop reason this console does not have a name for.",
  };
}

/* ----------------------------------------------------------- selection */

export type SelectionKey = "selected" | "excluded" | "undeclared";

export const SELECTION_LABEL: Record<SelectionKey, string> = {
  selected: "Evaluation run",
  excluded: "Development record",
  undeclared: "Undeclared",
};

export const SELECTION_TONE: Record<SelectionKey, Tone> = {
  selected: "accent",
  excluded: "faint",
  undeclared: "mismatch",
};

export const SELECTION_DETAIL: Record<SelectionKey, string> = {
  selected:
    "eval/RUN-MANIFEST.json names this run as the result for its scenario. It counts.",
  excluded:
    "A preserved development attempt, failure or demonstration. The manifest excludes it with a stated reason, and it does not count toward any result.",
  undeclared:
    "On disk but not named in eval/RUN-MANIFEST.json. Until the manifest says which scenario it answers, it is not a result.",
};

/* -------------------------------------------------------- gate decision */

export type DecisionKey =
  | "none"
  | "approved"
  | "invalidated"
  | "spent"
  | "released"
  | "expired";

export const DECISION: Record<DecisionKey, { label: string; tone: Tone; detail: string }> = {
  none: {
    label: "Awaiting review",
    tone: "faint",
    detail: "No person has approved this proposal.",
  },
  approved: {
    label: "Approved",
    tone: "verified",
    detail:
      "A person approved this exact fingerprint, and the live fingerprint still matches it.",
  },
  invalidated: {
    label: "Invalidated",
    tone: "mismatch",
    detail:
      "The evidence moved after approval, so the live fingerprint no longer matches the approved one. Release refuses.",
  },
  spent: {
    label: "Spent",
    tone: "spent",
    detail:
      "This approval was refused at release once and is permanently dead. It says nothing about where the evidence stands now: the evidence may since have been restored to the exact bytes that were approved, and the approval is still dead (C-015).",
  },
  released: {
    label: "Released",
    tone: "accent",
    detail: "The approved action was released.",
  },
  expired: {
    label: "Window expired",
    tone: "mismatch",
    detail: "The approval window closed before release. A fresh review is required.",
  },
};
