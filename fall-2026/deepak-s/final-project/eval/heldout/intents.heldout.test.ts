// The frozen held-out cases H-IN-1 to H-IN-11 (eval/heldout/deterministic-cases.md).
// Written by Claude Code on Dec 18, 2026, after the freeze commit f1e4c39. The freeze covers
// the cases and their expected outcomes, not this runner. Not part of make check: run by
// make heldout (eval/heldout/vitest.config.mjs). With HELDOUT_OUT set, writes one JSON row
// per case to that file. The first run (Dec 18, 2026) used a copy of this test placed in
// apps/web/src/explore/ for the run; raw output in packet/evidence/raw/.
import { readFileSync, writeFileSync } from "node:fs";
import { expect, it } from "vitest";
import { EXPLORE } from "../../apps/web/src/shared/config";
import { parseRegions, touchableOnly } from "../../apps/web/src/shared/regions";
import { parseIntent, similarity } from "../../apps/web/src/explore/intents";
import { RegionIndex } from "../../apps/web/src/explore/regionIndex";

const ROOT = new URL("../../", import.meta.url).pathname;
const OUT = process.env.HELDOUT_OUT ?? "";
const heart = touchableOnly(
  parseRegions(JSON.parse(readFileSync(`${ROOT}fixtures/qa/heart_v4_regions.json`, "utf8"))),
);
const INDEX = new RegionIndex(heart, EXPLORE);
const MIN = EXPLORE.intents.min_label_similarity;

interface Want {
  kind: string;
  region?: string;
  name?: string;
}
const CASES: [string, string, Want][] = [
  ["H-IN-1", "hush", { kind: "stop" }],
  ["H-IN-2", "pardon", { kind: "repeat" }],
  ["H-IN-3", "go on please", { kind: "more" }],
  ["H-IN-4", "what part is this", { kind: "here" }],
  ["H-IN-5", "help me find the left atrium", { kind: "where", region: "r13" }],
  ["H-IN-6", "guide me to the aortic arch", { kind: "where", region: "r10" }],
  ["H-IN-7", "where is la", { kind: "where", region: "r13" }],
  ["H-IN-8", "where is the left ventrical", { kind: "where", region: "r14" }],
  ["H-IN-9", "where is the pancreas", { kind: "where_unknown", name: "pancreas" }],
  ["H-IN-10", "stop the heart", { kind: "ask" }],
  ["H-IN-11", "where is the right abcdum", { kind: "where", region: "r5" }],
];

it("matches the frozen intent cases", () => {
  const rows = CASES.map(([id, said, want]) => {
    const got = parseIntent(said, INDEX.regions, MIN);
    const actual: Record<string, unknown> = { kind: got.kind };
    if (got.kind === "where") {
      actual.region = got.region.id;
      actual.name = got.name;
    }
    if (got.kind === "where_unknown") actual.name = got.name;
    const pass =
      got.kind === want.kind &&
      (want.region === undefined || (got.kind === "where" && got.region.id === want.region)) &&
      (want.name === undefined || ("name" in got && got.name === want.name));
    const row: Record<string, unknown> = { id, pass, said, expected: want, actual };
    if (id === "H-IN-11") {
      row.scores = Object.fromEntries(
        INDEX.regions.map((r) => {
          const names = [r.label, r.region.abbrev].filter((n): n is string => !!n);
          return [r.id, Math.max(...names.map((n) => similarity("right abcdum", n)))];
        }),
      );
      row.min_label_similarity = MIN;
    }
    return row;
  });
  if (OUT) writeFileSync(OUT, rows.map((r) => JSON.stringify(r)).join("\n") + "\n");
  expect(rows.filter((r) => !r.pass).map((r) => r.id)).toEqual([]);
});
