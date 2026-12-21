// Runs only the held-out intent cases (intents.heldout.test.ts), from apps/web, with the web
// app's Vite config (its YAML plugin loads config/explore.yaml). Not part of make check: the
// web app's own include list is src/** and scripts/** (apps/web/vite.config.ts).
import base from "../../apps/web/vite.config.ts";

export default {
  ...base,
  test: { ...base.test, include: ["../../eval/heldout/*.heldout.test.ts"] },
};
