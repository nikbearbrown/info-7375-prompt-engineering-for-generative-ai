# The stranger-run preflight, part 1 (Claude Code, 2026-12-19). Run from the final-project folder,
# in a clean environment: env -i HOME=/tmp/fp-preflight/home PATH=/usr/bin:/bin:/usr/sbin:/sbin /bin/sh -x <this file>
# It follows "Running it from a fresh clone" in README.md, with ONE substitution: the clone's source is this
# computer's own repository (../../..), not GitHub, because the commits were not pushed yet. The clone uses
# the README's options (partial: no file contents until needed; sparse: only this folder is checked out).
# Python runs with outbound network denied. It writes only under /tmp/fp-preflight, which must not exist.
set -e
mkdir /tmp/fp-preflight /tmp/fp-preflight/home
git clone --no-local --upload-pack='git -c uploadpack.allowFilter=true upload-pack' --filter=blob:none --sparse ../../.. /tmp/fp-preflight/info-7375-prompt-engineering-for-generative-ai
cd /tmp/fp-preflight/info-7375-prompt-engineering-for-generative-ai
git sparse-checkout set fall-2026/yash-s/final-project
cd fall-2026/yash-s/final-project
git log --oneline -1
ls ..
echo "files of contents not downloaded (a partial clone): $(git rev-list --objects --missing=print --all | grep -c '^?')"
python3 --version
sandbox-exec -p '(version 1)(allow default)(deny network-outbound (remote ip "*:*"))' python3 -B -m unittest discover -s tests -v
