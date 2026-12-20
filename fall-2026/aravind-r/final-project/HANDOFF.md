# Before building Readback

Review [CONTRACT.md](CONTRACT.md), especially the call and revision limits, quote normalization, and CLI names. Fill in [PREMORTEM.md](PREMORTEM.md) before implementation and update [SOURCES.md](SOURCES.md) with your actual changes and checks.

In the Readback project folder, run:

```sh
PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s tests/contract -v
shasum -a 256 data/ami/split.json
```

Expect missing implementation imports in the first test run. A red run establishes the implementation boundary; it does not demonstrate any behavior. The contract tests use real AMI text for grounding and temporary directories for all run output. Use the fixture provider only. The explicit APIs in the tests are proposals to review before implementation (including `readback.loop.run`, `readback.gate.Gate`, and `readback.heldout.HeldoutAlreadyStarted` as public entry points).

The expected split checksum is `67347a590ebff4b084693d90201c45b7051f7a22644bb03d3e052c70202ba85a`.

Draft verification against the converter-only package discovered 16 tests. All 16 stopped at expected missing implementation imports; no behavioral assertion, model call, or held-out run took place.
