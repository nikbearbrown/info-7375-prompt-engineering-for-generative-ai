/**
 * Tests for the rules this interface is not allowed to break.
 *
 * These are not snapshot tests of how things look. They are assertions about
 * what the interface may and may not say, because the ways this project can
 * mislead someone are specific and nameable: showing a number where nobody
 * has scored anything, collapsing a wall clock that contained an hour of
 * machine sleep into one figure, rendering "not measured" and "no" the same
 * way, or putting an approve button in a browser when the gate refuses a
 * non-tty on purpose.
 *
 * A regression in any of those would still render beautifully.
 */

import { render, screen, within } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import { Unscored, Meter, Badge } from "../components/ui";
import { FingerprintStrip } from "../components/FingerprintStrip";
import { StepDetail } from "../components/StepDetail";
import type { GatePayload, Step } from "../lib/types";
import { seconds, shortHash } from "../lib/format";

const BASE_GATE: GatePayload = {
  run_id: "r",
  state: "valid",
  has_proposal: true,
  proposal_id: "pr-0001",
  approved_fingerprint: "1840cf232a7c30863acc20d3c03c0eafaf4c961589695a28832c8db414e21dfa",
  live_fingerprint: "1840cf232a7c30863acc20d3c03c0eafaf4c961589695a28832c8db414e21dfa",
  matches: true,
  inputs: [
    { name: "diagnosis", approved: "d", live: "d", changed: false },
    { name: "action", approved: {}, live: {}, changed: false },
    { name: "evidence_version", approved: "e", live: "e", changed: false },
    { name: "world_version", approved: "w", live: "w", changed: false },
  ],
  changed: [],
  citations: [],
  approval: null,
  window: { state: "open", expires_at: "2026-12-17T17:40:24Z", basis: "approval", seconds_left: 600 },
  gate_refusal: null,
  formula: "sha256(diagnosis + action + evidence_version + world_version)",
  note: "",
};

const INVALID_GATE: GatePayload = {
  ...BASE_GATE,
  state: "invalid",
  matches: false,
  live_fingerprint: "21b4146f54ff7bdee2d1205ad75ae89fcc78f8d69c79b9a3bc2e5e03d25de644",
  inputs: BASE_GATE.inputs.map((input) =>
    input.name === "evidence_version" ? { ...input, live: "e2", changed: true } : input,
  ),
  changed: ["evidence_version"],
};

describe("unscored is a state, not a number", () => {
  it("renders no digits", () => {
    const { container } = render(<Unscored />);
    expect(container.textContent).toMatch(/unscored/i);
    expect(container.textContent).not.toMatch(/\d/);
  });

  it("says it is not a pass", () => {
    render(<Unscored />);
    expect(screen.getByTitle(/not a pass/i)).toBeInTheDocument();
  });

  it("a meter with nothing measured says so rather than showing an empty bar", () => {
    const { container } = render(<Meter value={null} max={100} />);
    expect(container.textContent).toMatch(/not measured/i);
  });

  it("a meter with no ceiling does not divide by zero into 0%", () => {
    const { container } = render(<Meter value={10} max={0} />);
    expect(container.textContent).toMatch(/not measured/i);
    expect(container.textContent).not.toMatch(/0%/);
  });
});

describe("the fingerprint strip", () => {
  it("names every one of the four inputs", () => {
    render(<FingerprintStrip gate={BASE_GATE} />);
    for (const name of ["diagnosis", "action", "evidence_version", "world_version"]) {
      expect(screen.getByText(name)).toBeInTheDocument();
    }
  });

  it("reads VALID when nothing moved", () => {
    render(<FingerprintStrip gate={BASE_GATE} />);
    expect(screen.getByText(/VALID — inputs unchanged/)).toBeInTheDocument();
    expect(screen.queryByText(/fresh review required/i)).not.toBeInTheDocument();
  });

  it("reads INVALID and names what changed when one input moved", () => {
    render(<FingerprintStrip gate={INVALID_GATE} />);
    expect(screen.getByText(/INVALID — approval no longer applies/)).toBeInTheDocument();
    expect(screen.getByText(/fresh review required/i)).toBeInTheDocument();
    expect(screen.getAllByText("evidence_version").length).toBeGreaterThan(0);
  });

  it("does not claim world_version changed when only evidence did", () => {
    render(<FingerprintStrip gate={INVALID_GATE} />);
    const explanation = screen.getByText(/Signed against/).textContent ?? "";
    expect(explanation).toContain("evidence_version");
    expect(explanation).not.toContain("world_version");
  });

  it("shows both fingerprints, not just the live one", () => {
    render(<FingerprintStrip gate={INVALID_GATE} />);
    expect(screen.getAllByText(shortHash(BASE_GATE.approved_fingerprint)).length).toBeGreaterThan(0);
    expect(screen.getAllByText(shortHash(INVALID_GATE.live_fingerprint)).length).toBeGreaterThan(0);
  });

  it("offers no approve or release control", () => {
    render(<FingerprintStrip gate={BASE_GATE} />);
    for (const label of [/approve/i, /release/i, /sign/i]) {
      expect(screen.queryByRole("button", { name: label })).not.toBeInTheDocument();
    }
  });

  it("says there is nothing to approve when no proposal was built", () => {
    render(<FingerprintStrip gate={{ ...BASE_GATE, state: "no_proposal" }} />);
    expect(screen.getByText(/nothing to approve/i)).toBeInTheDocument();
  });
});

describe("truncation has three states", () => {
  const step = (truncated: boolean | null): Step => ({
    step: 1,
    at: "2026-12-17T15:27:25Z",
    kind: "tool_call",
    thought: null,
    tool: "read_logs",
    allowed: true,
    evidence_added: [],
    telemetry: {
      prompt_chars: 2639,
      prompt_char_budget: 12185,
      prompt_tokens: 717,
      input_token_ceiling: 7168,
      truncated,
      completion_tokens: 53,
      latency_s: 4.091,
      load_duration_s: null,
      prompt_eval_duration_s: null,
      eval_duration_s: null,
      served_by: "ollama",
      call_deadline_s: 240,
      evidence_total: 0,
      evidence_included_full: 0,
      evidence_included_ref: 0,
      evidence_omitted: 0,
      evidence_omitted_ids: [],
      evidence_duplicates_dropped: [],
      prompt_over_budget: false,
      model_error: null,
    },
  });

  it("measured false reads no", () => {
    render(<StepDetail step={step(false)} />);
    expect(screen.getByText("no")).toBeInTheDocument();
  });

  it("measured true reads yes", () => {
    render(<StepDetail step={step(true)} />);
    expect(screen.getByText("yes")).toBeInTheDocument();
  });

  it("never measured does not read no", () => {
    render(<StepDetail step={step(null)} />);
    expect(screen.getByText(/not measured/i)).toBeInTheDocument();
    expect(screen.queryByText("no")).not.toBeInTheDocument();
  });

  it("a run with no telemetry at all says unknown is not zero", () => {
    const bare: Step = { ...step(null), telemetry: null };
    render(<StepDetail step={bare} />);
    expect(screen.getByText(/not the same as zero/i)).toBeInTheDocument();
  });
});

describe("a suppressed repeat is shown, not hidden", () => {
  it("explains why the step produced nothing", () => {
    const step: Step = {
      step: 4,
      at: "2026-12-17T15:28:00Z",
      kind: "repeat_suppressed",
      thought: "Let me read the deploys again.",
      tool: "read_deploys",
      allowed: true,
      evidence_added: [],
      repeat_of_step: 2,
      telemetry: null,
    };
    render(<StepDetail step={step} />);
    expect(screen.getByText(/repeat of step 2/i)).toBeInTheDocument();
    expect(screen.getByText(/evidence had not changed/i)).toBeInTheDocument();
  });
});

describe("duration formatting", () => {
  it("does not round a sub-second latency to zero", () => {
    expect(seconds(0.024)).toBe("0.02s");
    expect(seconds(0.024)).not.toBe("0s");
  });

  it("renders an hour-long wall clock as hours, not 4100s", () => {
    expect(seconds(4100)).toBe("1h 08m");
  });

  it("renders nothing measured as a dash, not a zero", () => {
    expect(seconds(null)).toBe("—");
    expect(seconds(null)).not.toBe("0s");
  });

  it("shows twelve characters of a fingerprint, the number the gate asks for", () => {
    expect(shortHash(BASE_GATE.approved_fingerprint)).toHaveLength(12);
    expect(shortHash(BASE_GATE.approved_fingerprint)).toBe("1840cf232a7c");
  });
});

describe("provenance is visible, not implied", () => {
  it("a live badge names the model", () => {
    render(<Badge tone="accent">live · qwen2.5:7b</Badge>);
    expect(screen.getByText(/qwen2\.5:7b/)).toBeInTheDocument();
  });

  it("the invalid strip still shows the window so a reader can see it is moot", () => {
    const { container } = render(<FingerprintStrip gate={INVALID_GATE} />);
    expect(within(container).getByText(/window/i)).toBeInTheDocument();
  });
});
