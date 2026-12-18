/**
 * The outcome vocabulary, pinned.
 *
 * These are not tests of rendering. They are tests of the four distinctions
 * the console is built on, each of which is easy to collapse by accident and
 * each of which would be a lie about the project if collapsed:
 *
 *   concluding  is not  being accepted by the gate
 *   abstaining  is not  failing
 *   invalidated is not  spent
 *   a run folder is not an evaluation result
 */

import { describe, expect, it } from "vitest";
import {
  DECISION,
  outcomeOf,
  SELECTION_DETAIL,
  SELECTION_LABEL,
  SELECTION_TONE,
} from "../lib/outcome";

const base = {
  has_proposal: false,
  has_draft: false,
  gate_refusal_reason: null as string | null,
  stop_reason: null as string | null,
};

describe("concluding is not being accepted by the gate", () => {
  it("a draft the gate accepted is gate-ready", () => {
    const out = outcomeOf({ ...base, has_proposal: true, has_draft: true, stop_reason: "supported" });
    expect(out.key).toBe("gate_ready");
  });

  it("a draft the gate refused is NOT reported as 'no proposal'", () => {
    const out = outcomeOf({
      ...base,
      has_draft: true,
      stop_reason: "supported",
      gate_refusal_reason: "action_not_grounded",
    });
    expect(out.key).toBe("gate_refused");
    expect(out.label.toLowerCase()).toContain("refused");
    expect(out.detail).toContain("action_not_grounded");
  });

  it("a refusal and a run that never concluded get different keys", () => {
    const refused = outcomeOf({ ...base, has_draft: true, stop_reason: "supported" });
    const cutOff = outcomeOf({ ...base, stop_reason: "step_budget" });
    expect(refused.key).not.toBe(cutOff.key);
  });

  it("gate-ready never claims anything was approved or released", () => {
    const out = outcomeOf({ ...base, has_proposal: true, has_draft: true });
    expect(out.detail).toMatch(/nothing has been approved or released/i);
  });
});

describe("abstaining is not failing", () => {
  it("an abstention is not given a failure tone", () => {
    const out = outcomeOf({ ...base, stop_reason: "insufficient_evidence" });
    expect(out.key).toBe("abstained");
    expect(out.tone).not.toBe("refused");
    expect(out.tone).not.toBe("mismatch");
  });

  it("the abstention wording says it can be the correct output", () => {
    const out = outcomeOf({ ...base, stop_reason: "insufficient_evidence" });
    expect(out.detail).toMatch(/correct output/i);
  });

  it("running out of budget is NOT an abstention", () => {
    for (const reason of ["step_budget", "time_budget"]) {
      const out = outcomeOf({ ...base, stop_reason: reason });
      expect(out.key).toBe("out_of_budget");
      expect(out.detail).toMatch(/did not abstain/i);
    }
  });
});

describe("invalidated is not spent", () => {
  it("spent says it is permanent; invalidated does not", () => {
    expect(DECISION.spent.detail).toMatch(/permanently/i);
    expect(DECISION.invalidated.detail).not.toMatch(/permanent/i);
  });

  it("spent explains that restoring the evidence does not help", () => {
    // The wording changed on 2026-12-18 and the requirement did not. Ashwin
    // restored the planted evidence and ap-0001 stayed dead, so the copy can
    // no longer speak of restoration as hypothetical -- but it must still say
    // that restoration does not bring the approval back.
    expect(DECISION.spent.detail).toMatch(/restored/i);
    expect(DECISION.spent.detail).toMatch(/still dead|permanently dead/i);
  });

  it("spent does not claim anything about where the evidence stands now", () => {
    // The bug this pins: until 2026-12-18 every spent approval also had a
    // mismatched fingerprint, so "spent" and "the evidence moved" were
    // interchangeable in the copy and nobody noticed. They are not the same
    // claim, and ap-0001 is now the counterexample -- spent, with the
    // evidence restored to the exact approved bytes.
    expect(DECISION.spent.detail).not.toMatch(/the evidence (has )?moved/i);
    expect(DECISION.spent.detail).not.toMatch(/no longer matches/i);
  });

  it("spent has a tone of its own, not shared with any other decision", () => {
    const others = Object.entries(DECISION)
      .filter(([key]) => key !== "spent")
      .map(([, value]) => value.tone);
    expect(others).not.toContain(DECISION.spent.tone);
  });
});

describe("a run folder is not an evaluation result", () => {
  it("only 'selected' is labelled as an evaluation run", () => {
    expect(SELECTION_LABEL.selected).toMatch(/evaluation/i);
    expect(SELECTION_LABEL.excluded).not.toMatch(/evaluation/i);
    expect(SELECTION_LABEL.undeclared).not.toMatch(/evaluation/i);
  });

  it("an undeclared run is flagged, not quietly treated as selected", () => {
    expect(SELECTION_TONE.undeclared).toBe("mismatch");
    expect(SELECTION_DETAIL.undeclared).toMatch(/not a result/i);
  });

  it("the excluded wording says it counts toward nothing", () => {
    expect(SELECTION_DETAIL.excluded).toMatch(/does not count/i);
  });
});

describe("an unrecognised stop reason is shown, not hidden", () => {
  it("passes the raw reason through rather than inventing one", () => {
    const out = outcomeOf({ ...base, stop_reason: "something_new" });
    expect(out.key).toBe("unknown");
    expect(out.label).toBe("something_new");
  });

  it("a run with no stop reason at all is unknown, not successful", () => {
    const out = outcomeOf(base);
    expect(out.key).toBe("unknown");
    expect(out.tone).toBe("faint");
  });
});
