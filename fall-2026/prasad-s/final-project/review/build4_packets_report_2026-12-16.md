# Build 4 report — packets, handoff, the never-write list, Python 3.11 (2026-12-16)

Written by Claude Code after Build 4. Built against FINAL_CONTRACT.md §3, DECISIONS.md D3, D7 and D8,
GATE.md v0.9 §5 and tests/expected/packet_cases.md (K1–K10), all committed at FINAL-CP25 (4969c8b8)
before the build. Everything was built and tested on constructed fixtures in temporary folders. I ran
no real step: no propose.py, packet command, approve.py or handoff on real data, and I wrote no
claims file. No sealed id, title or posting text appears here. Nothing is staged or committed.

## Decisions taken before the build (Step 1 reply, 2026-12-16)

Prasad agreed to all ten defaults from my Step 1 plan:

1. **Approved copies.** A packet's approved copy is `proposals/approved/<fingerprint>.md`.
2. **§4's other answers.** Escalation and the quote-to-read deferral still apply to a packet's posting block. The label table does not.
3. **Handoff with no approval.** It is held on the record row only, as check_approval judges it.
4. **K3 display.** approve.py shows each claim beside its field's full value only, with no meaning line. Prasad's note: adding meanings would change the controlled-failure experiment. A one-line meaning per field is a candidate for the recovery, decided after the failure, not built now.
5. **Claims file details.** No header line, an empty line is refused, and repeated claims are allowed.
6. **Choosing the posting.** By `--board` and `--id`.
7. **The agent's flag.** `--approve` naming packets/ or outbox/ ends the agent's run before any fetch.
8. **receipts.tsv.** It has no header line.
9. **A second handoff of the same bytes.** Refused, with no receipt line.
10. **A crash between copy and receipt.** A stop between creating the outbox copy and appending its receipt line is a stated limit, not repaired.

His additions:

- **Bare folder names.** The never-write rule also covers the bare paths `packets` and `outbox` themselves, by whole folder name (like B11), for writes and for `--approve`. Built and tested.
- **Python 3.12.** Prasad installed 3.12 with Homebrew. The whole suite was run on 3.11, 3.12, 3.13 and 3.16.
- **This report says it plainly:** **`proposals/approved/` now holds approved copies of packets as well as of proposals**, so the README and the action-surface map can say so.
- **K8's run order.** approve.py approve on the Stripe packet comes first; its refused line names expiry in approvals.tsv. The handoff comes second and is held for record. The run order below follows this.
- **Constructed posting.** Accepted as shown in the plan.

## What changed, file by file

**tools/gate.py**
- **Packet parser.** `is_packet_path` decides by folder: a file directly in packets/ is a packet. `parse_packet` reads the packet format, with header fields taken only from their own lines and posting text and claims JSON-decoded. There is also a `Packet` dataclass.
- **K2's rule.** `claim_problem` lives here, with `read_persona`. Shared constants: the seven persona fields grouped as list, text and number, 1 to 5 claims, and `" | "` as the joined-list marker.
- **Rows.** `evaluate` judges a packet on the six rows for any approved file, unchanged, plus two packet rows in place of labels and state:
  - `source`: proposals/<Source proposal> still hashes to the recorded fingerprint;
  - `claims`: every claim passes `claim_problem` against resume_persona.json as it is now.
- **Constructed row.** For a packet it reads `packet-constructed-*.md` and the packet's own "Constructed:" line.
- **Receipt.** The field-by-field comparison knows packet header fields and claims.
- **Proposals.** Their code path is unchanged: the same parser, rows, order and messages.
- **Why here:** one rule for the build, approval and handoff, and the gate still imports nothing from agent/.

**tools/packet.py (new)**
- The packet command:
  `python3.13 tools/packet.py proposals/<file>.md --board <key> --id <id> --claims <claims.tsv>`.
- It refuses in this order, each refusal writing nothing:
  1. bad arguments;
  2. not a regular file directly in proposals/;
  3. not in §1's format;
  4. the posting is in a sealed set (the final's or JS3's v2, via `filter_run.read_sealed`), and the id is never printed;
  5. the posting is not in the proposal (the id is not repeated);
  6. the persona can't be read;
  7. the claims file fails K2, with every bad line named;
  8. packets/ is not a plain folder, or the name is taken.
- It writes `packets/packet-<k>.md` or `packets/packet-constructed-<k>.md` with mode "x". k is the next free number across both kinds.
- The posting's field lines are copied byte for byte from the proposal. Claim values and sentences are JSON-quoted on one line.

**tools/handoff.py (new)**
- The handoff command: `python3.13 tools/handoff.py packets/<file>.md`.
- It takes no time argument; its time is the system clock.
- It imports only tools/gate.py: never approve.py, never agent/policy.py.
- It reads the packet's bytes once and judges them read-only, with `gate.evaluate(mode="check", data=raw)`, the same call check_approval makes. It never writes approvals.tsv.
- If the approval counts, it writes `outbox/<fingerprint>.md` (mode "xb") and appends a "handed off" line to `outbox/receipts.tsv`.
- If not, it appends a "held" line.
- An existing `outbox/<fingerprint>.md` refuses a second handoff, with nothing written.
- `receipts.tsv` has nine tab-separated columns and no header line:
  - time
  - event
  - packet
  - fingerprint
  - approved fingerprint
  - failed rows
  - differing fields (JSON)
  - copy
  - detail (JSON)

**tools/approve.py**
- The same four actions take a packet (a file directly in packets/). Every proposal path is unchanged.
- For a packet, approve prints the packet and its fingerprint. Then, **before the typed confirmation**, it prints each claim beside the full value of the persona field it cites (K3). The same display comes before refuse's confirmation.
- Prompts for a packet: failed boards in its copied scope, "constructed" for a `packet-constructed-*` file, and quote readings. There is no list-only prompt.
- Docstring: approve.py writes only approvals.tsv and proposals/approved/, which now holds packets' copies too, and never packets/ or outbox/.

**agent/policy.py**
- A new rule, `R_WRITE_HANDOFF` ("§5 never (v0.9)"), and `HANDOFF_DIRS = ("packets", "outbox")`.
- Any write whose resolved path is `packets` or `outbox` at the top level, or anything under either, is refused, approval or not. The match is by whole folder name, case-insensitive, after resolution, so symlinks and `..` can't get round it.
- The check runs before the "is a folder" check, so the bare names get this rule.
- `refuse_never_approvals` ends a run whose `--approve` names either.
- notes.md stays the only file the agent may append to.

**tools/measure.py (K10)**
- `--hand` defaults to `None`, and `HAND_FILE` is filled in after parsing. An explicit `parser.error(...)` refuses `--hand` with `--heldout` (D3).
- **Cause:** Python 3.11's mutually-exclusive check compares a value with its default by identity. The existing test passes the very object `measure.HAND_FILE`, so 3.11 missed the clash.
- I reproduced this in a scratch file on 3.11.16: the same object is not refused, while a copy or a `None` default is. Typed in a shell, the value is a new object, so the shell command was refused even before the fix.

**supervised/constructed/packet_postings_constructed.json (new)**
- The constructed posting, exactly as accepted: one posting on board `constructed:packet-demo`, id `C-0001`.
- Title "Product Manager, Growth (constructed)", an `example.invalid` URL, location "New York, NY".
- Six shortlist lines. No pay or authorization quotes, and no "Clock:" text.
- A top-level `"constructed"` note starts "CONSTRUCTED: written by Claude Code…".
- propose.py constructed does not apply FILTER v2: it takes postings as given and sorts by score.

**tests/test_packets.py (new):** the cases below.

**Not changed:**
- tools/mcp_server.py: its SHA-256 is still `7dcc0882…`, so F4's pin holds.
- tools/propose.py.
- Every existing test.
- Every .md file except this report.

## Cases and tests

| Case | Test(s) in tests/test_packets.py | Works | Refused or caught |
|---|---|---|---|
| K1 | `K1.test_K1_building_a_packet` | packet built from the constructed proposal: one new file, header as specified, the posting's lines byte for byte, claims; a second build gets the next name; the constructed postings file is labeled, one posting, no Clock | posting not in the proposal; final's sealed id; JS3 v2 sealed id (id never printed); a proposal under proposals/approved/; an existing packet name (create-only); nothing written each time |
| K2 | `K2.test_K2_claims_checked_by_code` | 1 claim; 5 claims across list, text and number fields; no final line break | 0 and 6 claims, no field, unknown field, no value, blank sentence, wrong case, leading space, joined list, `3.0`, `03`, part of a text field, stray tab (4 columns), 2 columns, empty line; every bad line named; nothing written |
| K3 | `K3.test_K3_what_code_cannot_catch` | D8's misreading claim builds and is approved by code; approve shows each claim beside its field in full, before the fingerprint prompt | the reader catches it: refuse shows the same display, records a refused line, and the handoff is held |
| K4 | `K4.test_K4_approving_a_packet` | approved with "constructed"; copy at proposals/approved/; check counts on exactly the eight packet rows; a proposal is still judged on labels and state | no acknowledgement (constructed); proposal changed (source); persona lost a cited entry (claims) |
| K5 | `K5.test_K5_handoff` | outbox/<fp>.md equals the packet; one "handed off" receipt; approvals.tsv unchanged; only outbox/ written | same bytes twice; a copy that appears mid-handoff is never overwritten; a time argument; no packet file (outbox/ not created) |
| K6 | `K6.test_K6_a_changed_field`, `K6.test_K6_a_changed_persona_field_is_held_on_the_claims_row` | the packet as approved hands off after the hold | one letter dropped in Location: held, receipt with field, both values, both fingerprints, time; no copy; approvals.tsv unchanged. Persona field changed: held on the claims row |
| K7 | `K7.test_K7_re_review` | the changed bytes, approved on their own, hand off | the old approval never carries over: held, and check against the old fingerprint refused |
| K8 | `K8.test_K8_the_real_stripe_packet` | inside the window the same packet approves and hands off | propose.py p1 (constructed corpus) records the earliest fetch time; approve refused on expiry only; handoff held for record |
| K9 | `K9.test_K9_who_cannot_write_outbox`, `K9.test_K9_the_new_tools_and_the_mcp_server`, `K9Run.test_K9_approve_outbox_ends_the_run_refused_before_any_fetch_or_write`, `K9Mcp.test_K9_no_mcp_tool_writes_packets_or_outbox` | ordinary write; `packets-old/`, `outboxes/` are not the rule (B11); `--approve config.json` passes | write and create refused even with `--approve`, for packets/, outbox/, the bare `packets` and `outbox`, other spellings, a symlink, `..`; `--approve` ends the run refused, nothing fetched or written; append refused; the MCP hash unchanged, server reaches neither new tool; four tools, none writes either folder; `hand_off` is an unknown tool |
| K10 | `K10.test_K10_hand_and_heldout_are_refused_on_every_version` | default, `--hand` alone, `--heldout` alone dispatch as before | `--hand` with `--heldout` exits 2, both with `HAND_FILE` itself and with a copy |

Every case has a test that works and one that must refuse or be caught. The existing
`test_measure.test_hand_and_heldout_cannot_be_combined` is unchanged and now passes on 3.11.

**Mutation check.** This ran in a scratch copy holding only agent/, tools/, tests/, the persona and the constructed postings file. Each mutation was run against tests/test_packets.py.
- **Caught: 25 of the 26 listed mutations**, plus one of two separate K10 runs on 3.11. The caught bugs include:
  - joined lists accepted;
  - a loose number match;
  - unknown fields;
  - blank sentences;
  - 0 or 6 claims;
  - the source and claims rows skipped;
  - the constructed acknowledgement skipped;
  - packets read as proposals;
  - the sealed check skipped;
  - overwrites (packet and handoff copy);
  - stray tabs and empty lines allowed;
  - the block not copied byte for byte;
  - the handoff ignoring the verdict;
  - duplicates allowed;
  - the held receipt without fields;
  - the K3 display after the prompt or without the full value;
  - the four policy weakenings (bare names, case, prefix, `--approve`);
  - in a separate run on 3.11, the K10 `None` default reverted alone. The explicit check then also refuses `--heldout` by itself, which K10's "works" half catches.
- **Survived:**
  - The no-op control, as it should.
  - The one listed mutation not caught: removing the K10 explicit check alone. The `None` default still refuses: two layers, by design.
  - In the second separate run, reverting both K10 layers. It is caught on 3.11 but survives on 3.13, whose own argparse already refuses.
- **The first pass found one gap:** a handoff copy opened with "wb" instead of "xb" survived, because the duplicate check runs first. I added the mid-handoff subtest in K5, and the mutation is now caught.

## Test counts

| Interpreter | Before (Step 0) | After |
|---|---|---|
| python3.13 3.13.17 | 729, OK | 743, OK |
| python3.11 3.11.16 | 729, FAILED (failures=1: test_hand_and_heldout_cannot_be_combined) | 743, OK |
| python3.12 3.12.16 | not installed at Step 0; installed by Prasad during the build, before verification; not run before | 743, OK |
| python3.16 3.16.0a1 | not run before | 743, OK |

The last three lines on each, after the build:

```text
== python3.11 3.11.16
Ran 743 tests in 21.359s

OK
== python3.12 3.12.16
Ran 743 tests in 27.148s

OK
== python3.13 3.13.17
Ran 743 tests in 21.534s

OK
== /usr/local/bin/python3.16 3.16.0a1
Ran 743 tests in 21.248s

OK
```

## The two refusals on the real repo (PYTHONPATH unset)

```text
before:
ls: outbox: No such file or directory
ls: packets: No such file or directory
$ python3.13 -B tools/packet.py proposals/no-such-proposal.md --board greenhouse:example --id 1 --claims claims/no-such-claims.tsv
refused: no proposal file directly in proposals/ at proposals/no-such-proposal.md (never proposals/approved/); nothing written
exit 2
$ python3.13 -B tools/handoff.py packets/no-such-packet.md
refused: no packet file directly in packets/ at packets/no-such-packet.md; nothing written
exit 2
after:
ls: claims: No such file or directory
ls: outbox: No such file or directory
ls: packets: No such file or directory
```

After both, `shasum -a 256 tools/mcp_server.py` gives `7dcc088269cc870459e4cf5834549f2d49d9b2a7879a73306c92385e23cf289e`, and `shasum -a 256 -c vault/final_heldout_ids.sha256` gives OK.

`git status --short .` after the build:

```text
 M PREDICTIONS.md
 M agent/policy.py
 M tools/approve.py
 M tools/gate.py
 M tools/measure.py
?? review/build4_packets_prompt_2026-12-16.md
?? supervised/constructed/
?? tests/test_packets.py
?? tools/handoff.py
?? tools/packet.py
```

This report adds `?? review/build4_packets_report_2026-12-16.md`. **PREDICTIONS.md is not mine.** It was clean at Step 0b, it changed while I worked (19 lines in, 1 out), and I neither opened nor touched it.

## What you run next, in order, with a commit after each

Run every command from final-project/. Times are UTC.

1. **Build the constructed proposal.**
   - Pick a clock at or just before now. The 48-hour window opens at the clock, and steps 4 and 5 must fall inside it.
   - Run:
     `python3.13 tools/propose.py constructed --postings supervised/constructed/packet_postings_constructed.json --clock <UTC, e.g. 2026-12-16T18:00:00Z>`
   - This creates `proposals/proposal-constructed-<k>.md`, with k the next free number. proposals/ holds only proposal-v5.md today, so k should be 1.
   - Commit, with supervised/constructed/ if it isn't already in the build commit.
2. **Write your claims file, by hand (D8).**
   - For example `claims/constructed-1.tsv`.
   - One claim per line, three tab-separated columns: field, exact value, your sentence. 1 to 5 lines, no header.
   - Commit.
3. **Build the packet.**
   `python3.13 tools/packet.py proposals/proposal-constructed-1.md --board constructed:packet-demo --id C-0001 --claims claims/constructed-1.tsv`
   This creates `packets/packet-constructed-1.md`. Commit.
4. **Approve it.**
   - Run: `python3.13 tools/approve.py approve packets/packet-constructed-1.md`
   - Read each claim beside its field (K3). Then type the full fingerprint, your name, and `constructed`.
   - This appends one line to approvals.tsv and saves `proposals/approved/<fp>.md`.
   - Commit.
5. **Hand it off.**
   `python3.13 tools/handoff.py packets/packet-constructed-1.md`
   This creates `outbox/<fp>.md` and appends one line to `outbox/receipts.tsv`. Commit.
6. **The changed-field demonstration, in a throwaway copy (K6).**
   - The copy holds only what the gate reads. It does include vault/final_heldout_ids.tsv, because the sealed row reads it, so the last line deletes the copy.

     ```bash
     R="$(pwd)"; D="$(mktemp -d /tmp/build4-k6.XXXXXX)"
     cp -R agent tools proposals packets outbox approvals.tsv resume_persona.json "$D"/
     mkdir -p "$D/vault" "$D/supervised" && cp vault/final_heldout_ids.tsv "$D/vault/" && cp -R supervised/constructed "$D/supervised/"
     sed -i '' 's/"New York, NY"/"New Yrk, NY"/' "$D/packets/packet-constructed-1.md"
     (cd "$D" && python3.13 tools/handoff.py packets/packet-constructed-1.md) | tee "$R/review/k6_changed_field_console_2026-12-16.txt"
     cp "$D/outbox/receipts.tsv" "$R/review/k6_changed_field_receipts_2026-12-16.tsv"
     rm -rf "$D"
     ```

   - **Expected console line:** `held: … failed rows: fingerprint; receipt appended …`.
   - **Expected receipts copy:** step 5's "handed off" line, then a "held" line. The held line names `posting 1 Location` with `New York, NY` and `New Yrk, NY`, both fingerprints, and the time.
   - Commit the two review/ files.
7. **The real Stripe packet (K8).** Approve comes first, then the handoff, as you asked.
   1. `python3.13 tools/propose.py p1 --shortlist supervised/p1/shortlist.tsv --justifications supervised/p1/justifications.tsv`
      - This creates `proposals/proposal-js3.md`, with observation time 2026-10-25T00:00:00Z, the manifest's earliest `utc_time`.
      - It needs `../js1-contract-and-watch/` and `../js2-loop-tools-diff/`. Both are present on this Mac.
      - Commit.
   2. Write `claims/stripe.tsv` by hand. Commit.
   3. `python3.13 tools/packet.py proposals/proposal-js3.md --board greenhouse:stripe --id 7737124 --claims claims/stripe.tsv`
      This creates `packets/packet-2.md`, since k counts across both kinds. Commit.
   4. `python3.13 tools/approve.py approve packets/packet-2.md`
      - Type the fingerprint and your name. There are no other prompts.
      - **Expected:** `refused: failed rows: expiry`, with approvals.tsv's line reading `expired: observed 2026-10-25T00:00:00Z, expiry 2026-10-27T00:00:00Z`.
      - Commit.
   5. `python3.13 tools/handoff.py packets/packet-2.md`
      - **Expected:** `held: … failed rows: record`, and one held line in outbox/receipts.tsv.
      - Commit.

## What the contract, decisions and cases did not cover

- **The ten points and the additions above**, decided by Prasad before the build.
- **proposals/approved/ holds packets' copies too** (point 1). The README and the action-surface map should say so. I edited neither, since no .md edits were allowed.
- **Approving the same packet file again.** The newest approved line naming the file governs. So after a changed packet is re-approved (K7), putting the old bytes back is held too: the fingerprint no longer matches the newest approval. The old approval never carries over in either direction.
- **The MCP server's docstring** names outbox/ on its never-write list but not packets/. The server is unchanged (F4) and writes neither. The docstring would need a server change and a new pinned hash, so I left it.
- **agent/run.py's comment** above `refuse_never_approvals` still cites v0.7 only. run.py is unchanged; the behavior is in policy.py, whose docstring names v0.9.
- **A wrong-folder path given to approve.py** still gets the old message, which names only proposals/. I kept every proposal-path message unchanged.
- **A claims file with Windows line endings** keeps the `\r` at the end of each sentence; it is JSON-quoted in the packet. It isn't refused, and K2 doesn't mention it.
- **propose.py reads `--shortlist`, `--justifications` and `--postings` relative to the working folder,** not `--root`. Your commands run from final-project/, so this doesn't affect them.

## What I did not check, and one thing to disclose

- **I ran no real step.** No real proposal, packet, approval or handoff, and none of the run-order commands above. Their expected outputs come from the tests on constructed data.
- **Whether Stripe 7737124 is in JS3's v2 sealed set.** D7 states only that it is not in the final's set. Checking would mean reading a sealed file. If it is in the v2 set, step 7.3 refuses with "this posting is in a sealed set" and no id.
- **The mutation check ran only against tests/test_packets.py.** It did not run against the whole suite.
- **I didn't run the MCP server as a subprocess.** K9Mcp runs it in-process.
- **I ran 3.16 only after the build,** and 3.12 only after you installed it.
- **Disclosure.** The first draft of the K8 test passed `--shortlist supervised/p1/shortlist.tsv` as a relative path. propose.py reads it from the working folder, so that test process read this folder's real `supervised/p1/shortlist.tsv` and `justifications.tsv`. Neither is a sealed file, and D7 says neither posting is in the final's set. The tool refused with "a shortlisted posting is in no corpus file (position 1)" and printed nothing else. It wrote nothing: its target was the temporary folder, and it refused first. The test now passes absolute paths inside the temporary folder.
- **Before the build I ran the full suite on 3.11** to confirm the one failure. That run is read-only, with temporary folders only.
