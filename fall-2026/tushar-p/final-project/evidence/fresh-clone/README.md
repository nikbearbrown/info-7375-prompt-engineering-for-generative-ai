# T7.2 fresh-clone run (Dec 13, 2026)

- **File:** [`20261213-t72-session.txt`](20261213-t72-session.txt), Tushar's terminal session, saved by `script` (22:46:08 to 22:54:18 ET, Dec 13, 2026, on Tushar's Mac, macOS arm64).
- **Copied verbatim:** SHA-256 `d5e945530b18b895582c4b8d5df12e55e8a3b19ccedbbf0db31dfa7e6610ced9`, the same as the original. It still has the terminal's colour and cursor codes; `less -R` shows it readably.
- **Checked before copying (Claude Code, Dec 13, 2026):** no API key or other secret. The key's exact value was searched for (0 matches), and so were the patterns `sk-ant`, `api_key`, `secret`, `token`, `password` and `bearer`. The hits were demo.sh's line `ANTHROPIC_API_KEY is set (value not shown)`, Docker's build log naming a registry pull token (no value), and `apg show`'s token count. None is a secret. Nothing was removed.

**Labels:**
- **model output:** the one real run of task 001 with `claude-haiku-5-5`, run `20261214T034743Z-8be0a34b`
- **human observation:** Tushar answered the gate (`approve`) at the terminal
- **fixture output:** the clone, the image build, the cluster creation, `./bin/apg show`, `ls out/<run_id>`, and `go test ./...`

**What it shows**, in order:
1. `git clone` of `6dffcf8` into `~/Desktop/apg-fresh`.
2. `./demo.sh`:
   - it rebuilt `apg-sandbox:dev` ("not found; building it"), with every build step `CACHED`
   - it created cluster "apg" ("cluster apg not found; creating it"); the node read `podPidsLimit: 256`
   - it ran `./bin/apg run 001`; the gate showed the diff and Tushar typed `approve`
   - result: `001  PASS  steps=5  reason=check_passed  gate=approved  trace=traces/20261214T034743Z-8be0a34b.json`
3. `./bin/apg show 20261214T034743Z-8be0a34b`.
4. `ls out/20261214T034743Z-8be0a34b`, which listed `approved.patch`.
5. `go test ./...`: `ok` for all 10 packages.

**Copied alongside:**
- the trace: [`../traces/20261214T034743Z-8be0a34b.json`](../traces/20261214T034743Z-8be0a34b.json)
- the approved patch: [`../patches/20261214T034743Z-8be0a34b.approved.patch`](../patches/20261214T034743Z-8be0a34b.approved.patch). Its SHA-256, `cbdbe61d2d21…`, equals the `diff_sha256` the gate showed and recorded.

The full write-up is in [docs/08-artifact.md, "Fresh clone (T7.2)"](../../docs/08-artifact.md#fresh-clone-t72).
