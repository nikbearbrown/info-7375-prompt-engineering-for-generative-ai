#!/bin/bash
# Clean-clone self-test (D10): fresh clone from GitHub into an empty folder, then the README's steps, word for word.
# No .env, no API key in the environment, a new virtual environment.
set -u
W="/Users/HemanthRayudu/.claude/jobs/0a58a6ce/tmp/clean-clone"
rm -rf "$W"; mkdir -p "$W"; cd "$W" || exit 1
unset ANTHROPIC_API_KEY ANTHROPIC_AUTH_TOKEN FAIRRATE_MODEL
step() { echo; echo "===== $(date '+%H:%M:%S') \$ $*"; }

step git clone --filter=blob:none --no-checkout --depth 1 https://github.com/nikbearbrown/info-7375-prompt-engineering-for-generative-ai.git repo
git clone -q --filter=blob:none --no-checkout --depth 1 https://github.com/nikbearbrown/info-7375-prompt-engineering-for-generative-ai.git repo || exit 2
cd repo
git sparse-checkout set fall-2026/rayudu-h/final-project && git checkout -q || exit 3
echo "commit: $(git log -1 --format='%h %ci')"
cd fall-2026/rayudu-h/final-project || exit 4
ls -a

# README "Set up", word for word
step python3.12 -m venv .venv;              python3.12 -m venv .venv || exit 5
step source .venv/bin/activate;             source .venv/bin/activate
step pip install -r requirements.txt;       pip install -q -r requirements.txt 2>&1 | tail -3
step python -m pytest -q;                   python -m pytest -q 2>&1 | tail -2

# README "Run it without a key (replay mode)", word for word
step python -m fairrate verify-seal;        python -m fairrate verify-seal
step python -m fairrate eval --set practice; python -m fairrate eval --set practice 2>&1 | grep -E '"right"|"wrong_number"|"wrong_outcome"|"cost_usd"|Stopped|saved'
step python -m fairrate eval --set test --again; python -m fairrate eval --set test --again 2>&1 | grep -E '"right"|"wrong_number"|"wrong_outcome"|"cost_usd"|Stopped|saved'
step python -m fairrate check bills/controlled/CF1.jpg   "(answers typed: a, r)"
printf 'a\nr\n' | python -m fairrate check bills/controlled/CF1.jpg 2>&1 | grep -E 'GATE|FLAGGED|^Run |model calls'
step python -m fairrate check bills/practice/P001.pdf    "(answers typed: a, a)"
printf 'a\na\n' | python -m fairrate check bills/practice/P001.pdf 2>&1 | sed -n '/^Run /,$p'
step "test set still marked run once:";      cat evals/TEST-RUN.json
step "no key was used:";                     test -f .env && echo ".env EXISTS" || echo "no .env in the clone"; test -f spend.json && cat spend.json || echo "no spend.json (nothing spent)"
echo; echo "===== done $(date '+%H:%M:%S')"
