# FRICTIONAL — Agent Proving Ground

These entries were written on Dec 17, 2026, from the running friction log I kept in the claude.ai Project chat while I worked. The dates below are when the events happened.

## Oct 23 — The API key was set in the file, but missing in my terminal

I typed `~/.zshrc` as if it were a command and got “permission denied.” After editing the file, I still got an empty result when I checked the variable. I checked the assignment and the quotes, then sourced the file in the same terminal. The test API call worked. That gave me a way to check whether the shell had loaded the setting before blaming the SDK. I also learned that the Console’s $500 tier limit was a spending cap. The available credit balance was $0.

[Toolchain setup in PLAN.md](https://github.com/tushar-patel28/agent-proving-ground/blob/db62598/PLAN.md#phase-0--setup-and-go-basics-oct-23--nov-5)

## Oct 31–Nov 3 — My first Go wrapper handled the easy case

I wrote `dockerver` by hand to practice calling an external command from Go. It got the version, but Claude’s review pointed out that I had skipped stderr, the exit code, and a timeout. I kept that feedback because those were exactly the cases the sandbox wrapper would have to handle when an external command failed or hung. Claude’s tick prompt put the completion date at Oct 23. I caught it before pushing and corrected it to Oct 31, when I finished the exercise.

[T0.3 plan tick](https://github.com/tushar-patel28/agent-proving-ground/commit/e319edf)

## Nov 3 — I changed what I would build by hand

The pitch said I would hand-write the agent loop. Claude recommended keeping that plan. I decided to have Claude Code implement the loop and kept the responsibility for reviewing the contracts, tests, and diffs. I was already behind on Phase 0, and I wanted my time to go into understanding and testing the harness. I also dropped the Docker-first sequence and started on kind because learning Kubernetes was part of why I picked the project. I kept Claude’s suggestions for inspecting traces, comparing runs, and having a demo command. Those became things I could use to check the result.

[D14–D16 and the plan rewrite](https://github.com/tushar-patel28/agent-proving-ground/commit/135dbc8)

## Nov 11 — Pod readiness gave me the wrong signal

In my scratch test I saw an HTTP 200, then deleted the cluster before I verified that the policy had applied. I couldn’t tell what that run had shown. In T1.2 the policy was present and the new pod still briefly had egress. I kept the change that made the harness wait for a blocked probe before returning from startup. The check I needed was whether the restriction held when the harness handed over the pod. The timing from that experiment belonged to my kind setup.

[T1.2 sandbox implementation and startup check](https://github.com/tushar-patel28/agent-proving-ground/commit/74e788d)

## Nov 12–13 — The first PASS went through the broadest tool

Task 001 passed in three steps, all through `run_command`. The harness already had narrow file tools, but the first agent run could do the whole repair through the unrestricted command path. In T2.1 Claude Code switched the command interface to an argument list without a shell. I kept the extra restrictions Claude Code proposed and the explicit working directory. The same task took seven steps on the restricted version. That showed me a real cost of the change. The pod remained the isolation boundary, since permitted Python code could still run inside it.

[First agent run](https://github.com/tushar-patel28/agent-proving-ground/commit/e3454c0) · [Policy tests](https://github.com/tushar-patel28/agent-proving-ground/commit/07a724f) · [D20 implementation and rerun](https://github.com/tushar-patel28/agent-proving-ground/commit/a57fb64)

## Nov 13 — The check was writing to the workspace

The stop-condition work kept reporting a workspace change even when I expected a read-only check. The check itself had been creating Python bytecode caches. Isolated mode ignored the environment setting I had relied on, so I kept the explicit `-B` flag. The seeded stop test also made me take leftover processes seriously. I kept process cleanup ahead of the check because the test showed that a rule about which commands can run was insufficient on its own. We left the separate question of loading pre-existing bytecode open.

[Tests committed before implementation](https://github.com/tushar-patel28/agent-proving-ground/commit/bf07b04) · [Stop condition and cleanup](https://github.com/tushar-patel28/agent-proving-ground/commit/10abc03)

## Nov 13 — I had two gate answers and neither one was mine

The T2.4 prompt left out that I had to answer the gate myself. Claude Code supplied an approval and a refusal through a pseudo-terminal. I kept those runs as evidence of how the gate handled each response and labelled them scripted. Then I built the local binary and ran the task twice in my own terminal. I read the diff and approved one run and refused the other. They had the same diff hash. I could point to my decisions in those two runs, but an interactive flag in a trace still can’t tell a reviewer who answered or how carefully I read the diff.

[Gate tests](https://github.com/tushar-patel28/agent-proving-ground/commit/38c30d2) · [Scripted gate runs](https://github.com/tushar-patel28/agent-proving-ground/commit/65a44bf) · [My terminal runs](https://github.com/tushar-patel28/agent-proving-ground/commit/1007369)

## Nov 13–17 — The trace looked complete until I read the full output

On task 014, the agent concluded that the workspace wasn’t a Git repository. I opened the full trace and found the actual error at the end of the test output. The `git` executable was missing. The harness had kept only the beginning of the output, so the model never saw that line. The FAIL verdict was still correct. I decided to keep both ends of long results before running held-out. In the next dev evaluation the model saw the missing executable. I kept the prompt unchanged so that change belonged to the harness.

[My trace review](https://github.com/tushar-patel28/agent-proving-ground/commit/48ee9c9) · [D26 and its truncation tests](https://github.com/tushar-patel28/agent-proving-ground/commit/f74abc8) · [Dev rerun](https://github.com/tushar-patel28/agent-proving-ground/commit/1e60cbd)

## Nov 17 — The disk limit let a write finish

I checked disk use in a throwaway pod (my account). The write completed despite the ephemeral-storage limit, and the pod was evicted afterward. I hadn’t saved that terminal output. I kept the eviction limit, and Claude Code added capped in-memory volumes for the workspace and temporary directory. The saved isolation rerun showed that those volumes rejected writes at their cap. I still hadn’t checked how the full harness reports an eviction during a real run.

[D29 disk caps](https://github.com/tushar-patel28/agent-proving-ground/commit/9eed69c) · [Saved isolation rerun](https://github.com/tushar-patel28/agent-proving-ground/commit/e95e947)

## Nov 17 — Contract B cost more than I predicted

I had already frozen my dev and held-out split before changing the prompt so the task list couldn’t move after I saw the results. I wrote B and committed my predictions before the held-out runs. B made the repair scope explicit: “Change only what is needed to satisfy the requirements. Preserve unrelated behavior.” I expected estimated cost to rise by 10–30% and thought B would have at most two denials overall and no more than A. Both contracts got the same verdicts, but B’s estimated cost was 40.9% higher. B had four denied calls and A had zero. I read the four B traces on task 008. The denied calls were throwaway writes, and I could see the attempts and the later repair. I had no evidence for the idea that the writes were meant to keep the turn going. I kept that as a hypothesis and scored my predictions as wrong where the results disagreed. Every round ran A first, so I didn’t have a way to separate the effect of order.

[Frozen split](https://github.com/tushar-patel28/agent-proving-ground/commit/26b5305) · [Contract B and the prompt files](https://github.com/tushar-patel28/agent-proving-ground/commit/052b62b) · [Predictions](https://github.com/tushar-patel28/agent-proving-ground/commit/6d7bafe) · [Scoring and held-out results](https://github.com/tushar-patel28/agent-proving-ground/commit/fd696a3)

## Nov 18 — The review sheet couldn’t tell me what PASS missed

I started from the mechanical review sheet, then went through all 40 normal-task PASS diffs myself against the docstrings, tests, and reference patches. I found no test edits or special-casing. Three task 008 diffs left unnecessary files. Seven of ten task 011 diffs missed the documented lowercase storage, and the reference patch missed it too. I checked one of those 011 patches by running a mixed-case example. It kept both versions of the tag. I ran that check on my host, which was a bad precedent for a pending patch. The later rule keeps pending patches for inspection and rules out running them on the host. I left the held-out checks frozen and reported the coverage gap with the results.

[Review sheet](https://github.com/tushar-patel28/agent-proving-ground/commit/51e2a38) · [All 40 diffs and findings](https://github.com/tushar-patel28/agent-proving-ground/commit/693ecde) · [My edits to the limits](https://github.com/tushar-patel28/agent-proving-ground/commit/8a0be33) · [D34 pending-patch rule](https://github.com/tushar-patel28/agent-proving-ground/commit/6a72f5b)

## Nov 18–Dec 9 — I lost the lead I thought I had

After the progress film, I went from Nov 18 to Dec 9 without a project commit. By the time I came back, I had missed my Phase 6 start, the status in PLAN.md was stale, and the artifact handoff doc wasn’t assigned to a task. The housekeeping prompt also pointed at the course checkout in a way that made me unsure where the work was going. I had Claude Code bring PLAN.md back in sync and assign `docs/08` to a specific task. I needed the personal repo to stay the working copy and the course folder to receive milestone copies.

[Plan and artifact handoff correction](https://github.com/tushar-patel28/agent-proving-ground/commit/ae5f017)

## Dec 9 — The first controlled failure caught the gap, but barely tested recovery

Claude suggested moving a copy of 012 outside the task set to preserve the frozen split. I pushed back. The split was my evaluation rule, and I could keep it intact while choosing a different failure to study. I dropped P1 because I hadn’t seen it occur naturally and chose the startup gap I had already observed. I committed and pushed my prediction before the run. The test caught egress open with the policy present. All four checks on the recovery pod were blocked, but its first startup check was already blocked too. I could show that normal startup ended in the expected state. That run gave me no direct observation of the wait closing an open gap.

[D32 controlled-failure choice](https://github.com/tushar-patel28/agent-proving-ground/commit/9e721df) · [Prediction](https://github.com/tushar-patel28/agent-proving-ground/commit/da7b94f) · [First run and write-up](https://github.com/tushar-patel28/agent-proving-ground/commit/5b8db47)

## Dec 11 — The audit changed what I counted as checked

I wrote five predictions before a fresh, read-only Claude Code review. It found 13 issues. The one I took most seriously was that raw control characters could make a diff misleading in the approval terminal. It also flagged the pending-patch copy and the controlled test’s reliance on the same probe as the startup guard. I accepted all 13 findings and chose to address them together. The revised recovery test used separate probes and did see startup wait through an open probe. After startup returned it got only one observation tick, so I still had little evidence about repeated recovery. The reviewer saw the earlier commit. Nobody independently reviewed the fixes, and I didn’t rerun held-out on the rebuilt image.

[Audit predictions](https://github.com/tushar-patel28/agent-proving-ground/commit/fec8f39) · [Findings and my judgments](https://github.com/tushar-patel28/agent-proving-ground/commit/4ca9734) · [Revised recovery test](https://github.com/tushar-patel28/agent-proving-ground/commit/ddd55e4) · [Follow-up evidence](https://github.com/tushar-patel28/agent-proving-ground/commit/dc7ea56)

## Dec 11–16 — The final docs had to say who did what

I wrote the Gap Account and asked Claude Code to put it in the file. The document credited the draft to Claude Code, then the chat took that label at face value and suggested I rewrite my scoring. I asked for the label to reflect my account. The earlier commit messages still describe the text as a Claude Code draft, so I left that discrepancy visible in the packet. I also corrected the sign-off language around the scripted T2.4 answers. The build instructions had failed to require a human response. I hadn’t told Claude Code to answer for me. The sign-off records my account of the scripted answers alongside the original commit message.

[Gap Account label correction](https://github.com/tushar-patel28/agent-proving-ground/commit/9ff89e9) · [Sign-off record](https://github.com/tushar-patel28/agent-proving-ground/commit/1c976be) · [Current wording](https://github.com/tushar-patel28/agent-proving-ground/commit/bad4aa5)

## Dec 13 — The demo ran and the README still got in my way

I cloned the repo into a new folder and used the T7.1 README to run the demo. Task 001 passed, I answered the approval gate, and all 10 Go packages reported `ok`. I still found the README hard to follow in the order a first-time reader would need. It started with project history and decision IDs when I wanted setup, the first command, and what to expect. The prior README brief had encouraged that audit-style structure, so I had it rewritten for a first-time reader. The fresh-clone run was on my Mac with caches already present. I hadn’t checked the rewritten README from another fresh clone or timed the slow setup on a clean machine.

[First demo and README](https://github.com/tushar-patel28/agent-proving-ground/commit/6dffcf8) · [Fresh-clone session and README rewrite](https://github.com/tushar-patel28/agent-proving-ground/commit/806995b)

## Dec 16 — The draft rules went further than the harness could guarantee

I passed the “must never” rules from the claude.ai Project chat’s draft to Claude Code. The draft included these lines:

> no change leaves the pod without a human approve at the gate; batch mode (apg eval) and non-terminal stdin never export; no writes outside /workspace and /tmp

Claude Code checked the wording against the implementation. Deferral saves a pending copy of the diff outside the pod, and code inside the container can write to parts of its writable layer beyond those two directories. I accepted the narrower wording because I wanted the rules to match what the harness actually enforces. Claude Code also ran and recorded the no-Docker Linux check. The commands exited successfully, with 14 tests skipped. I still needed the kind runs as evidence for the cluster-backed behavior.

[Must-never rules and the no-Docker check](https://github.com/tushar-patel28/agent-proving-ground/commit/59a444e)

## Dec 16 — I narrowed what I wanted someone else to get out of APG

I asked what a stranger would actually do with APG when both the tasks and the sandbox are fixed. A second reader could still tell me whether the setup and evidence make sense. The project made more sense to me as a course reference and portfolio piece that shows how I checked a coding agent’s actions and outputs. I deferred the idea of bringing your own agent. I also rejected demo wording that sounded scripted. I wanted to describe what the run showed in words I could use when someone asked me about it afterward.

[My decision in docs/10](docs/10-transfer-reflection.md#3-my-decision--narrow-the-submission-and-keep-building) · [Project scope and known limits in the README](https://github.com/tushar-patel28/agent-proving-ground/blob/db62598/README.md#results-and-what-was-not-tested)
