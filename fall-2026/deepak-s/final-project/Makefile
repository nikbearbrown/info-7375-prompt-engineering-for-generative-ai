# Talking Tactile. Run from the repo root.
API := services/api
WEB := apps/web
UV := uv run --project $(API)

.PHONY: dev api web install test test-api test-web lint typecheck eval check synthetic-sheet preflight demo-live demo-mock demo-sheets results final-verify heldout controlled-failure

install:
	@command -v lou_translate > /dev/null || { echo "liblouis is missing: brew install liblouis"; exit 1; }
	cd $(API) && uv sync
	cd $(WEB) && npm ci

# api on :8000, web on :5173. Ctrl-C stops both.
dev:
	@trap 'kill 0' INT TERM; \
	(cd $(API) && uv run uvicorn app.main:app --reload --port 8000) & \
	(cd $(WEB) && npm run dev) & \
	wait

api:
	cd $(API) && uv run uvicorn app.main:app --reload --port 8000

web:
	cd $(WEB) && npm run dev

test: test-api test-web

test-api:
	cd $(API) && uv run pytest

test-web:
	cd $(WEB) && npx vitest run

lint:
	cd $(API) && uv run ruff check . && uv run ruff format --check .
	cd $(WEB) && npx eslint . --max-warnings 0

typecheck:
	cd $(API) && uv run mypy
	cd $(WEB) && npx tsc -b --noEmit

eval:
	$(UV) python eval/run.py

# The synthetic figure through S3 to S5, into data/synthetic/ (print.pdf to print and trace).
synthetic-sheet:
	cd $(API) && uv run python -m app.synthetic.sheet

# INFO 7375: the 56 frozen deterministic held-out cases (eval/heldout/deterministic-cases.md),
# offline, on the mock client: 45 API cases (run_deterministic.py), then the 11 intent cases
# (intents.heldout.test.ts), then one summary of all 56, per group (summary.py). Passes when every
# case has a row and the only cases that miss their frozen expectation are the two recorded in
# packet/evidence.md. Not part of make check. The live held-out questions are not here.
heldout:
	out=$$(mktemp -d); \
	(cd $(API) && PYTHONPATH=. uv run python ../../eval/heldout/run_deterministic.py | tee $$out/api.jsonl); \
	(cd $(WEB) && HELDOUT_OUT=$$out/intents.jsonl npx vitest run --config ../../eval/heldout/vitest.config.mjs); \
	$(UV) python eval/heldout/summary.py $$out/api.jsonl $$out/intents.jsonl; \
	status=$$?; rm -rf $$out; exit $$status

# The controlled failure (packet/pre-mortem.md): a check goes stale after an outline edit.
# Mock replays, no network, $$0. Not part of final-verify.
controlled-failure:
	cd $(API) && PYTHONPATH=. uv run python ../../eval/failure/stale_check.py

# Everything the pre-commit hook runs for product code.
check: test lint typecheck

# INFO 7375: make check, make eval, make heldout, the four e2e scripts (when Chrome is installed),
# the course packet validator, the draft guard and the link checker, offline, with raw logs in
# packet/evidence/raw/ and one summary table; non-zero on any failure (scripts/final_verify.py,
# spec in packet/artifact.md).
final-verify:
	python3 scripts/final_verify.py

# Before a demo or a take: OK or FAIL per check, non-zero on any FAIL (scripts/preflight.py).
# PREFLIGHT=--live adds the live smoke, one call per Meta model; PREFLIGHT=--log a redacted raw log.
preflight:
	python3 scripts/preflight.py $(PREFLIGHT)

# The API, the phone's web server and the Gate B page, under caffeinate -i; prints the iPhone URLs.
demo-live:
	sh scripts/demo.sh live

# Mock mode only: the heart and the Commons brain published as the question eval published them,
# into data/, so typed questions get their recorded answers (app/demo_sheets.py). Fresh clone.
demo-sheets:
	cd $(API) && env -u LIVE MOCK_META=1 uv run python -m app.demo_sheets

demo-mock:
	sh scripts/demo.sh mock

# The phone measurements (eval/gate-b/: the Gate B JSON, latency.csv, voice-latency.csv) into
# eval/gate-b/RESULTS.md, the TBDs in README and docs/submission, and the tracker's metrics.
results:
	python3 scripts/results.py
