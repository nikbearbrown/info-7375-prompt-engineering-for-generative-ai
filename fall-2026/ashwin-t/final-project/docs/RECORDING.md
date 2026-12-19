# The demo recording

Fill the six fields from the final recording. Use an integer byte count, M:SS duration and a full commit hash.

The assignment asks for *"the recording and a link to it, with its filename and SHA-256 (keep MP4s
out of GitHub)."* The MP4 is therefore **not** in this repository: `.gitignore` excludes `*.mp4`
and `*.mov`. GitHub carries this record. The Canvas ZIP also includes the actual video.

---

## The record

| | |
|---|---|
| Filename | *pending — Ashwin* |
| Size in bytes | *pending — Ashwin* |
| SHA-256 | *pending — Ashwin* |
| Duration | *pending — Ashwin* (the ceiling is **5:00** and it is firm) |
| Link | *pending — Ashwin* |
| Recorded against commit | *pending — Ashwin*, full 40 characters |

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
