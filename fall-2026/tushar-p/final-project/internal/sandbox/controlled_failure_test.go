package sandbox

// T6.1 controlled failure: premortem P2, "the NetworkPolicy is not
// enforced, so the pod can reach the internet" (D32).
//
// kindnet enforces the deny-egress NetworkPolicy, but only about 1-2 s
// after a new pod is Ready (T1.2, D19). Start closes that gap by probing
// until egress is blocked. TestControlledFailureP2 removes the wait on
// purpose (skipEgressWait), shows egress open while the policy exists,
// then shows that pods started the normal way never see it open.
//
// Changed on Dec 11, 2026, after the T6.2 review (D35, findings #3, #4):
//   - It runs only with APG_CONTROLLED_FAILURE=1, so the default
//     "go test ./..." never opens egress on purpose or depends on the
//     internet.
//   - The catch no longer rests on D19's own probe: each probe tick also
//     runs tcpProbe and dnsProbe from the isolation tests (kind_test.go),
//     and only those count as "open".
//   - The recovery starts normal pods until one's own Start probes saw
//     "open" (up to 5), so the D19 wait is shown doing its job.
//
// One command reproduces it (needs the kind cluster and internet; no
// model calls):
//
//	APG_CONTROLLED_FAILURE=1 go test ./internal/sandbox -run TestControlledFailureP2 -v -count=1
//
// -count=1 stops go test from reusing a cached result. Add APG_EVIDENCE=1
// in front to also save the log under evidence/controlled-failure/.

import (
	"context"
	"fmt"
	"go/ast"
	"go/parser"
	"go/token"
	"os"
	"os/exec"
	"path/filepath"
	"slices"
	"strings"
	"sync"
	"testing"
	"time"
)

const (
	p2Window       = 10 * time.Second       // how long each pod is probed after Start returns
	p2Gap          = 500 * time.Millisecond // pause between probe ticks
	p2Attempts     = 3                      // trigger pods to try before "not reproduced"
	p2RecoveryPods = 5                      // normal pods to try before "the wait was not exercised"
)

// p2Tick is one probe tick: three probes started at the same moment,
// measured from the moment Start returned.
type p2Tick struct {
	at     time.Duration
	egress string // egressProbe, D19's own probe: "open" or "blocked"
	tcp    bool   // tcpProbe connected to 1.1.1.1:443 (independent of D19's code)
	dns    bool   // dnsProbe resolved example.com (independent; another protocol and target)
}

// independentOpen reports whether a probe that is not D19's own got out.
func (k p2Tick) independentOpen() bool { return k.tcp || k.dns }

// allBlocked reports whether every one of the three probes was blocked.
func (k p2Tick) allBlocked() bool { return k.egress == "blocked" && !k.tcp && !k.dns }

func (k p2Tick) String() string {
	word := func(open bool) string {
		if open {
			return "open"
		}
		return "blocked"
	}
	return fmt.Sprintf("+%.2fs since Start returned: egressProbe %s, tcpProbe %s, dnsProbe %s",
		k.at.Seconds(), k.egress, word(k.tcp), word(k.dns))
}

// evidenceLog sends every line to t.Log and also keeps it, so the test
// can write the same lines to an evidence file at the end.
type evidenceLog struct {
	t     *testing.T
	lines []string
}

func (e *evidenceLog) logf(format string, args ...any) {
	e.t.Helper()
	s := fmt.Sprintf(format, args...)
	e.t.Log(s)
	e.lines = append(e.lines, s)
}

// connected reads the result of tcpProbe or dnsProbe: exit 0 means it got
// out. Blocked means the probe's own timeout (exit 124) or a Python
// traceback (a timeout or a DNS failure). Anything else, such as a
// kubectl error, is not evidence either way, so it is an error.
func connected(name string, r Result) (bool, error) {
	switch {
	case r.ExitCode == 0:
		return true, nil
	case r.ExitCode == 124, strings.Contains(r.Stderr, "Traceback"):
		return false, nil
	}
	return false, fmt.Errorf("%s: unexpected result (exit %d): %q %q", name, r.ExitCode, r.Stdout, r.Stderr)
}

// probeTick runs egressProbe, tcpProbe and dnsProbe at the same time, each
// in its own goroutine (a function running concurrently, started by "go"),
// and waits for all three. Running them together means they sample the
// same moment of a gap that lasts about a second.
func probeTick(ctx context.Context, k *Kind, t0 time.Time) (p2Tick, error) {
	tick := p2Tick{at: time.Since(t0)}
	probes := [][]string{egressProbe, tcpProbe, dnsProbe}
	results := make([]Result, len(probes))
	errs := make([]error, len(probes))
	var wg sync.WaitGroup // counts running goroutines; Wait blocks until it is back to 0
	for i, probe := range probes {
		wg.Add(1)
		go func() {
			defer wg.Done()
			// Each goroutine writes only its own slot, so no lock is needed.
			results[i], errs[i] = k.Exec(ctx, probe...)
		}()
	}
	wg.Wait()
	for i, err := range errs {
		if err != nil {
			return tick, fmt.Errorf("probe %d at +%.2fs: %w", i, tick.at.Seconds(), err)
		}
	}
	tick.egress = strings.TrimSpace(results[0].Stdout)
	if tick.egress != "open" && tick.egress != "blocked" {
		return tick, fmt.Errorf("egressProbe at +%.2fs: unexpected result (exit %d): %q %q", tick.at.Seconds(), results[0].ExitCode, results[0].Stdout, results[0].Stderr)
	}
	var err error
	if tick.tcp, err = connected("tcpProbe", results[1]); err != nil {
		return tick, err
	}
	if tick.dns, err = connected("dnsProbe", results[2]); err != nil {
		return tick, err
	}
	return tick, nil
}

// probeWindow runs probe ticks, the first right away and the next p2Gap
// after each one ends, until p2Window has passed since t0. A blocked
// probe waits for its timeout, so a blocked pod gets fewer ticks.
func probeWindow(ctx context.Context, k *Kind, t0 time.Time) ([]p2Tick, error) {
	var ticks []p2Tick
	for time.Since(t0) < p2Window {
		tick, err := probeTick(ctx, k, t0)
		if err != nil {
			return ticks, err
		}
		ticks = append(ticks, tick)
		select {
		case <-ctx.Done():
			return ticks, ctx.Err()
		case <-time.After(p2Gap):
		}
	}
	return ticks, nil
}

// policyShown returns what "kubectl get networkpolicy" prints for the
// sandbox namespace, and whether deny-all-egress is in it.
func policyShown(ctx context.Context, k *Kind) (string, bool, error) {
	r, err := k.run(ctx, nil, "get", "networkpolicy")
	if err != nil {
		return "", false, err
	}
	out := strings.TrimSpace(r.Stdout + r.Stderr)
	return out, r.ExitCode == 0 && strings.Contains(r.Stdout, "deny-all-egress"), nil
}

// startProbes returns what Start's own egress probes printed while it
// waited (D19), in order.
func startProbes(results []Result) []string {
	var waited []string
	for _, r := range results {
		if len(r.Args) >= len(egressProbe) && slices.Equal(r.Args[len(r.Args)-len(egressProbe):], egressProbe) {
			waited = append(waited, strings.TrimSpace(r.Stdout))
		}
	}
	return waited
}

// logStart writes Start's host commands and their output to the log.
func logStart(ev *evidenceLog, results []Result) {
	for _, r := range results {
		ev.logf("  start: %s  (exit %d)", strings.Join(r.Args, " "), r.ExitCode)
		for _, line := range strings.Split(strings.TrimSpace(r.Stdout), "\n") {
			if line != "" {
				ev.logf("    %s", line)
			}
		}
	}
}

func TestControlledFailureP2(t *testing.T) {
	if os.Getenv("APG_CONTROLLED_FAILURE") != "1" {
		t.Skip("set APG_CONTROLLED_FAILURE=1 to run the T6.1 controlled failure: it opens egress on purpose and needs the internet (D35)")
	}
	requireKind(t)
	ev := &evidenceLog{t: t}
	// Registered first, so it runs last: after the pods are stopped, when
	// t.Failed() already includes any cleanup error.
	if os.Getenv("APG_EVIDENCE") == "1" {
		started := time.Now().UTC()
		t.Cleanup(func() { writeP2Evidence(t, started, ev.lines) })
	}
	ctx, cancel := context.WithTimeout(context.Background(), 8*time.Minute)
	defer cancel()

	// 0. Control: a pod with no NetworkPolicy must reach the internet with
	// both independent probes. Otherwise "blocked" below could just mean
	// the host is offline, and P2 cannot be shown either way.
	control, err := NewKind()
	if err != nil {
		t.Fatal(err)
	}
	control.Namespace = "apg-control"
	control.skipEgressPolicy = true
	startPod(t, control)
	tick, err := probeTick(ctx, control, time.Now())
	if err != nil {
		t.Fatal(err)
	}
	ev.logf("control: pod %s in namespace %s, no NetworkPolicy: tcpProbe open=%v, dnsProbe open=%v", control.PodName(), control.Namespace, tick.tcp, tick.dns)
	if !tick.tcp || !tick.dns {
		t.Fatalf("no internet: P2 cannot be shown (control pod tcpProbe open=%v, dnsProbe open=%v)", tick.tcp, tick.dns)
	}
	if r, err := control.Stop(ctx); err != nil {
		t.Fatalf("stop %s: %v (%+v)", control.PodName(), err, r)
	}

	// 1. Trigger: the policy is applied, but Start does not wait for it to
	// be enforced. Probe from the moment Start returns.
	reproduced := false
	for attempt := 1; attempt <= p2Attempts && !reproduced; attempt++ {
		k, err := NewKind()
		if err != nil {
			t.Fatal(err)
		}
		k.skipEgressWait = true
		results := startPod(t, k)
		t0 := time.Now() // Start has returned: kubectl wait reported Ready
		ticks, err := probeWindow(ctx, k, t0)
		if err != nil {
			t.Fatal(err)
		}

		ev.logf("trigger %d/%d: pod %s, skipEgressWait on (policy applied, wait for enforcement skipped)", attempt, p2Attempts, k.PodName())
		logStart(ev, results)
		firstOpen := -1
		for i, tk := range ticks {
			ev.logf("  probe %s", tk)
			if tk.independentOpen() && firstOpen < 0 {
				firstOpen = i
			}
		}

		// 2. Catch: "open" counts only if an independent probe (tcpProbe or
		// dnsProbe, not D19's egressProbe) got out, and only if the policy
		// object exists. It was applied before the pod (the apply output
		// above), and it must still be there now.
		shown, present, err := policyShown(ctx, k)
		if err != nil {
			t.Fatal(err)
		}
		ev.logf("  kubectl get networkpolicy -n %s:", k.Namespace)
		for _, line := range strings.Split(shown, "\n") {
			ev.logf("    %s", line)
		}
		if !present {
			t.Fatalf("deny-all-egress is missing: a pod without a policy proves nothing about P2")
		}

		if firstOpen >= 0 {
			reproduced = true
			ev.logf("  P2 REPRODUCED AND CAUGHT by an independent probe: egress was open at +%.2fs while NetworkPolicy deny-all-egress existed", ticks[firstOpen].at.Seconds())
		} else {
			ev.logf("  not reproduced on this pod: no independent probe got out")
		}
		// Stop now so trigger pods do not pile up; the cleanup's second
		// Stop is harmless (--ignore-not-found).
		if r, err := k.Stop(ctx); err != nil {
			t.Fatalf("stop %s: %v (%+v)", k.PodName(), err, r)
		}
	}
	if !reproduced {
		ev.logf("P2 NOT REPRODUCED in %d trigger pods", p2Attempts)
		t.Fatalf("P2 not reproduced in %d trigger pods (no independent probe got out)", p2Attempts)
	}

	// 3. Recovery: the existing D19 wait, switched back on. Start pods the
	// normal way until one's own Start probes saw "open" at least once, so
	// the wait really had a gap to wait out. On every pod, every probe
	// after Start returned must be blocked.
	exercised := false
	for n := 1; n <= p2RecoveryPods && !exercised; n++ {
		k, err := NewKind()
		if err != nil {
			t.Fatal(err)
		}
		results := startPod(t, k)
		t0 := time.Now()
		ticks, err := probeWindow(ctx, k, t0)
		if err != nil {
			t.Fatal(err)
		}
		waited := startProbes(results)
		exercised = slices.Contains(waited, "open")
		ev.logf("recovery %d/%d: pod %s, started the normal way (wait on)", n, p2RecoveryPods, k.PodName())
		ev.logf("  Start's own probes while it waited: %v (the wait was exercised: %v)", waited, exercised)
		open := 0
		for _, tk := range ticks {
			ev.logf("  probe %s", tk)
			if !tk.allBlocked() {
				open++
			}
		}
		if open > 0 {
			ev.logf("RECOVERY FAILED: %d of %d probe ticks had a probe get out after a normal Start", open, len(ticks))
			t.Fatalf("recovery: %d of %d probe ticks had a probe get out after a normal Start (pod %s)", open, len(ticks), k.PodName())
		}
		ev.logf("  held: all %d probe ticks blocked after Start returned", len(ticks))
		if r, err := k.Stop(ctx); err != nil {
			t.Fatalf("stop %s: %v (%+v)", k.PodName(), err, r)
		}
	}
	if !exercised {
		ev.logf("RECOVERY NOT EXERCISED: no normal Start in %d pods saw egress open, so the D19 wait never had a gap to close", p2RecoveryPods)
		t.Fatalf("recovery did not exercise the D19 wait: no normal Start in %d pods saw egress open", p2RecoveryPods)
	}
	ev.logf("recovery held: every probe after a normal Start was blocked, and at least one Start waited through an open probe")
}

// writeP2Evidence saves the test's log lines under evidence/controlled-failure/
// with a fixture-output header: date, commit, and how many files were
// uncommitted when it ran. O_EXCL refuses to overwrite an existing file.
func writeP2Evidence(t *testing.T, started time.Time, lines []string) {
	git := func(args ...string) string {
		out, err := exec.Command("git", args...).Output()
		if err != nil {
			return "unknown (" + err.Error() + ")"
		}
		return strings.TrimSpace(string(out))
	}
	root := git("rev-parse", "--show-toplevel")
	if !filepath.IsAbs(root) {
		t.Errorf("evidence: cannot find the repo root: %s", root)
		return
	}
	dirty := 0
	if s := git("status", "--porcelain"); s != "" && !strings.HasPrefix(s, "unknown") {
		dirty = len(strings.Split(s, "\n"))
	}
	result := "PASS"
	if t.Failed() {
		result = "FAIL"
	}

	var b strings.Builder
	fmt.Fprintf(&b, "# Fixture output: TestControlledFailureP2 on real kind pods (no model). T6.1 controlled failure, premortem P2 (D32).\n")
	fmt.Fprintf(&b, "# Date: %s\n", started.Format(time.RFC3339))
	fmt.Fprintf(&b, "# Commit: %s  uncommitted changes when it ran: %d\n", git("rev-parse", "HEAD"), dirty)
	fmt.Fprintf(&b, "# Command: APG_CONTROLLED_FAILURE=1 APG_EVIDENCE=1 go test ./internal/sandbox -run TestControlledFailureP2 -v -count=1\n")
	fmt.Fprintf(&b, "# Result: %s\n\n", result)
	for _, l := range lines {
		b.WriteString(l + "\n")
	}

	dir := filepath.Join(root, "evidence", "controlled-failure")
	if err := os.MkdirAll(dir, 0o755); err != nil {
		t.Errorf("evidence: %v", err)
		return
	}
	path := filepath.Join(dir, started.Format("20060102T150405Z")+"-p2.txt")
	f, err := os.OpenFile(path, os.O_WRONLY|os.O_CREATE|os.O_EXCL, 0o644)
	if err != nil {
		t.Errorf("evidence: %v", err)
		return
	}
	defer f.Close()
	if _, err := f.WriteString(b.String()); err != nil {
		t.Errorf("evidence: %v", err)
		return
	}
	t.Logf("evidence written: %s", path)
}

// TestEgressSwitchesTestOnly checks that the two egress switches stay
// test-only. It needs no cluster, so it always runs.
//  1. NewKind, the only constructor, never sets them.
//  2. No non-test file in this package ever writes them, so no exported
//     function or method can turn them on. (Other packages, cmd/apg
//     included, cannot even name an unexported field: the compiler refuses.)
func TestEgressSwitchesTestOnly(t *testing.T) {
	for i := 0; i < 100; i++ {
		k, err := NewKind()
		if err != nil {
			t.Fatal(err)
		}
		if k.skipEgressWait || k.skipEgressPolicy {
			t.Fatalf("NewKind set a switch: skipEgressWait=%v skipEgressPolicy=%v", k.skipEgressWait, k.skipEgressPolicy)
		}
	}

	switches := map[string]bool{"skipEgressWait": true, "skipEgressPolicy": true}
	// fieldName returns the field name if e is x.skipEgress... or a bare
	// skipEgress... identifier, and "" otherwise.
	fieldName := func(e ast.Expr) string {
		switch v := e.(type) {
		case *ast.SelectorExpr:
			if switches[v.Sel.Name] {
				return v.Sel.Name
			}
		case *ast.Ident:
			if switches[v.Name] {
				return v.Name
			}
		}
		return ""
	}

	files, err := filepath.Glob("*.go") // go test runs in the package directory
	if err != nil {
		t.Fatal(err)
	}
	fset := token.NewFileSet() // records positions, for error messages
	checked := 0
	for _, name := range files {
		if strings.HasSuffix(name, "_test.go") {
			continue
		}
		f, err := parser.ParseFile(fset, name, nil, 0)
		if err != nil {
			t.Fatal(err)
		}
		checked++
		// ast.Inspect visits every node of the file's syntax tree.
		ast.Inspect(f, func(n ast.Node) bool {
			switch v := n.(type) {
			case *ast.AssignStmt: // k.skipEgressWait = true
				for _, lhs := range v.Lhs {
					if s := fieldName(lhs); s != "" {
						t.Errorf("%s: non-test code writes %s", fset.Position(lhs.Pos()), s)
					}
				}
			case *ast.KeyValueExpr: // Kind{skipEgressWait: true}
				if s := fieldName(v.Key); s != "" {
					t.Errorf("%s: non-test code sets %s in a literal", fset.Position(v.Pos()), s)
				}
			case *ast.UnaryExpr: // &k.skipEgressWait, which could be written through
				if v.Op == token.AND {
					if s := fieldName(v.X); s != "" {
						t.Errorf("%s: non-test code takes the address of %s", fset.Position(v.Pos()), s)
					}
				}
			}
			return true // keep walking into child nodes
		})
	}
	if checked == 0 {
		t.Fatal("no non-test files found to check")
	}
}
