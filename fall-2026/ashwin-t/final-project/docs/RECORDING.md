# The demo recording

Fill the six fields from the final recording. Use an integer byte count, M:SS duration and a full commit hash.

The assignment asks for *"the recording and a link to it, with its filename and SHA-256 (keep MP4s
out of GitHub)."* The MP4 is therefore **not** in this repository: `.gitignore` excludes `*.mp4`
and `*.mov`. GitHub carries this record. The Canvas ZIP also includes the actual video.

---

## The record

**Recorded 2026-12-20.** Five of the six values below are measured from the file itself and are
final. The sixth, the link, is the only one still outstanding and is the last thing that has to be
filled in before `scripts/package_canvas.py` will build the Canvas ZIP.

**The table below is parsed by `scripts/package_canvas.py`, not just read.** Its regex is
`^\| ([^|]+?) \| ([^|]+?) \|$` and it compares each cell to the file byte for byte -- so no
backticks, no units, no parenthetical notes inside a cell. The 5:00 ceiling is firm; the duration
cell holds only `M:SS`.

| | |
|---|---|
| Filename | Thankachan_Ashwin_INFO7375_FinalProject_demo.mp4 |
| Size in bytes | 11406493 |
| SHA-256 | cdbb54c054d63485393d323809daaaf36d5bfcab71e9bd1be2ca4f1381054ad8 |
| Duration | 3:21 |
| Link | https://drive.google.com/file/d/1CISmH0jFzW28NUKfLtf05k3t-VsKh62q/view |
| Recorded against commit | 20cddd43a47f3765d53d8487be4ad8d0a3f37c59 |

The link opens Google Drive's preview page; the file downloads from the button there. Anonymous
download and a SHA-256 match against the original were verified independently on 2026-12-20, which
is the check the "How a grader checks this" section below describes.

### How this file got its shape

The camera wrote a `.mov`. `scripts/package_canvas.py` requires an `.mp4`, so the recording was
converted; the values above describe the converted file and nothing else. Two things were found
while checking it and are recorded here rather than left for a grader to notice:

- The original filename misspelled the author's surname. The submitted file does not.
- The source carried non-monotonic timestamps in **both** streams -- the recording was assembled
  from more than one take. A straight remux would have shipped them. The file above is a full
  re-encode (H.264 + AAC, 1080p30) which decodes with no warnings; a full-resolution frame was
  compared afterwards to confirm the terminal text is still legible.

The narration was reviewed independently against the picture on 2026-12-20: the replay beat names
deploy `dp-0007` and reads six of eight steps with eight evidence records, the live investigation
names `dp-0002`, the evaluation figures are stated correctly, and the NARROW decision is said out
loud. No re-recording was required.

```bash
# produces the filename, the size and the hash in one line each
ls -l tracecase-demo.mp4
shasum -a 256 tracecase-demo.mp4
```

## How a grader checks this

1. Download the file behind the link.
2. Run `shasum -a 256` on it.
3. Compare with the string in the table above.

If those two can disagree, the checksum is decoration. That is the whole reason the hash is
committed here rather than typed only into Canvas.

## Ordering, and why it matters

`docs/PACKAGING.md` stage 1 step 5 says to fill this in **and commit it before stage 3**. The
Canvas ZIP is built by `git archive ... HEAD`, which reads the commit rather than the working
directory. A hash written into the working tree after the ZIP was built would be present on GitHub
and absent from the ZIP, and the GitHub-posting rubric scores *"what you submit matches what is
posted"* separately from the code.

`python3 scripts/claimcheck.py` will not catch a blank left here — it checks that links resolve,
not that a table has been filled in. The stage-4 packaging command validates all six table values.

## What the recording has to show

From [`DEMO-SCRIPT.md`](DEMO-SCRIPT.md), which is timed at 236 seconds of narration against a
300-second ceiling: the loop, the three tools, the human gate, and the result — including that the
result is poor. The assignment's wording is *"the recording shows what it claims."*

One disclosure belongs on camera and is written into the script: the gate beat runs through
`scripts/gate_sandbox.py`, which executes the **real** gate implementation against a **temporary
copy** of the preserved evidence, so that a demonstration cannot write into the submission's audit
history. That is stated aloud rather than left for someone to notice.
