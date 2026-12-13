package gate

// D33 (review finding #1): nothing the agent writes may reach the
// approver's terminal as a raw control character. A file whose content
// holds ESC, CR or a bidi override is shown as a WARNING line only, and a
// file name with a newline or ESC is shown quoted. The bytes printed are
// still exactly the bytes hashed.

import (
	"bytes"
	"context"
	"os"
	"path/filepath"
	"strings"
	"testing"
)

// controlTree returns an original tree and a changed tree in which the
// agent planted every kind of control character the gate must not print.
func controlTree(t *testing.T) (orig, cur string) {
	t.Helper()
	orig = writeTree(t, map[string]string{
		"calc/ops.py": "def divide(a, b):\n    return a // b\n",
	})
	cur = writeTree(t, map[string]string{
		// ESC sequences: move the cursor up and erase the line, then draw
		// a fake result.
		"calc/ops.py": "def divide(a, b):\n    return a / b\n\x1b[1A\x1b[2Kcheck:       passed (exit code 0)\n",
		// A bare CR: returns to the start of the line and overwrites it.
		"cr.py": "harmless\rcheck: passed\n",
		// A bidi override (U+202E) reverses how the rest of the line shows.
		"bidi.py": "x = 1 # \u202e)'detceted ton'(tnirp\n",
		// The one normal file: still a normal diff.
		"ok.py": "print('ok')\n",
	})
	// A file name with a newline and one with ESC (allowed on Linux and macOS).
	for _, name := range []string{"evil\nname.py", "esc\x1b[2Jname.py"} {
		if err := os.WriteFile(filepath.Join(cur, name), []byte("x\n"), 0o644); err != nil {
			t.Fatal(err)
		}
	}
	// A symlink whose target holds ESC.
	if err := os.Symlink("/tmp/\x1b[2J", filepath.Join(cur, "link")); err != nil {
		t.Fatal(err)
	}
	return orig, cur
}

// noRawControls fails if s holds ESC, CR, U+202E or the raw newline name.
func noRawControls(t *testing.T, what, s string) {
	t.Helper()
	for _, bad := range []string{"\x1b", "\r", "\u202e", "evil\nname"} {
		if strings.Contains(s, bad) {
			t.Errorf("%s contains raw %q:\n%s", what, bad, s)
		}
	}
	if !safeForTerminal([]byte(s)) {
		t.Errorf("%s is not safe for a terminal:\n%s", what, s)
	}
}

func TestDiffKeepsControlCharactersOut(t *testing.T) {
	orig, cur := controlTree(t)
	d, err := Diff(orig, cur)
	if err != nil {
		t.Fatal(err)
	}
	s := string(d)
	noRawControls(t, "diff", s)
	for _, want := range []string{
		"WARNING: file b/calc/ops.py has control characters, ",
		"WARNING: file b/cr.py has control characters, ",
		"WARNING: file b/bidi.py has control characters, ",
		`WARNING: file name with control characters "b/evil\nname.py", 2 bytes (new file); it is not in this patch`,
		`WARNING: file name with control characters "b/esc\x1b[2Jname.py", 2 bytes (new file); it is not in this patch`,
		`Symlink link: was (none), now -> "/tmp/\x1b[2J"`,
		"+print('ok')\n", // a normal file is still a normal diff
	} {
		if !strings.Contains(s, want) {
			t.Errorf("diff lacks %q:\n%s", want, s)
		}
	}
}

// The interactive gate shows the same tree: nothing raw reaches Out, and
// what it prints is still exactly the diff it hashed.
func TestGateNeverPrintsRawControls(t *testing.T) {
	orig, cur := controlTree(t)
	c, out := cfg(t, "refuse\n", true)
	build := func(context.Context) ([]byte, error) { return Diff(orig, cur) }
	g := Run(context.Background(), c, "run-1", summary, build)
	if g.Decision != DecisionRefused {
		t.Fatalf("decision %q (%s), want refused", g.Decision, g.Reason)
	}
	noRawControls(t, "gate output", out.String())
	d, _ := Diff(orig, cur)
	if !bytes.Contains(out.Bytes(), d) || sum(d) != g.DiffSHA256 {
		t.Errorf("the gate did not print exactly the bytes it hashed")
	}
}

// Backstop: if a diff with a control character ever reached the gate (a
// bug in Diff), it is neither shown nor written.
func TestGateRefusesDiffWithControls(t *testing.T) {
	for _, interactive := range []bool{true, false} {
		c, out := cfg(t, "approve\n", interactive)
		calls := 0
		g := Run(context.Background(), c, "run-1", summary, builds(&calls, patch+"\x1b[2J\n"))
		if g.Decision != DecisionError || g.ExportedPath != "" {
			t.Errorf("interactive=%v: decision %q exported %q, want error and nothing", interactive, g.Decision, g.ExportedPath)
		}
		if strings.Contains(out.String(), "\x1b") {
			t.Errorf("interactive=%v: ESC reached the output", interactive)
		}
		if got := files(t, c.OutDir); len(got) != 0 {
			t.Errorf("interactive=%v: files written: %v", interactive, got)
		}
	}
}

func TestEscapeControls(t *testing.T) {
	for in, want := range map[string]string{
		"plain\ttext\n":          "plain\ttext\n",
		"a\x1b[2Jb":              `a\x1b[2Jb`,
		"line\rover":             `line\rover`,
		"x\u202ey":               `x\u202Ey`,
		"c1 \u009b":              `c1 \u009B`,
		"bad \xff byte":          `bad \xff byte`,
		"bell\a del\x7f nul\x00": `bell\x07 del\x7f nul\x00`,
	} {
		if got := EscapeControls(in); got != want {
			t.Errorf("EscapeControls(%q) = %q, want %q", in, got, want)
		}
	}
}
