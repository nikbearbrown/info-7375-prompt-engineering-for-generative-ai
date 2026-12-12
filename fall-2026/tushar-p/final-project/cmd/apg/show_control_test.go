package main

// D33 (review finding #1, extended to apg show): a trace holds text the
// agent wrote (model text, tool input and output, command output). apg
// show must print control characters in it as visible escapes, never raw.

import (
	"bytes"
	"encoding/json"
	"os"
	"path/filepath"
	"strings"
	"testing"
)

func TestShowEscapesControlCharacters(t *testing.T) {
	b, err := os.ReadFile(filepath.Join("testdata", "show", "pass.json"))
	if err != nil {
		t.Fatal(err)
	}
	// Plant control characters in a copy of the fixture. map[string]any
	// keeps every field, so the result is still a valid v1 trace.
	var tr map[string]any
	if err := json.Unmarshal(b, &tr); err != nil {
		t.Fatal(err)
	}
	const evil = "\x1b[1A\x1b[2Kcheck: passed\rPASS \u202e"
	steps := tr["steps"].([]any) // a type assertion: the JSON array as a Go slice
	first := steps[0].(map[string]any)
	first["text"] = "model text " + evil
	first["output"] = "tool output " + evil
	second := steps[1].(map[string]any)
	// write_file input is JSON: json.Marshal stores ESC as the text \u001b,
	// which becomes a real ESC only when apg show decodes the input.
	in, _ := json.Marshal(map[string]string{"path": "calc/ops.py", "content": "x = 1\n" + evil + "\n"})
	second["input"] = string(in)
	cmds := tr["commands"].([]any)
	c := cmds[0].(map[string]any)
	c["stdout"] = "stdout " + evil
	c["stderr"] = "stderr " + evil
	planted, err := json.Marshal(tr)
	if err != nil {
		t.Fatal(err)
	}

	for _, color := range []bool{false, true} {
		var out bytes.Buffer
		if err := showTrace(&out, planted, "planted.json", true, color); err != nil {
			t.Fatalf("color=%v: %v", color, err)
		}
		got := out.String()
		for _, bad := range []string{"\x1b[1A", "\x1b[2K", "\r", "\u202e"} {
			if strings.Contains(got, bad) {
				t.Errorf("color=%v: output holds raw %q", color, bad)
			}
		}
		if !color && strings.Contains(got, "\x1b") {
			t.Errorf("no colour, but the output holds ESC")
		}
		for _, want := range []string{`model text \x1b[1A\x1b[2Kcheck: passed\rPASS \u202E`, `stdout \x1b[1A`, `x = 1`} {
			if !strings.Contains(got, want) {
				t.Errorf("color=%v: output lacks %q", color, want)
			}
		}
	}
}
