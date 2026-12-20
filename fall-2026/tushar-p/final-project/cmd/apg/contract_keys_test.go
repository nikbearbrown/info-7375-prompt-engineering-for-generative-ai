package main

// D36 (review finding #12): contract.json is decoded strictly. A misspelled
// key is an error, not a silent fall-back to a harness default.

import (
	"os"
	"path/filepath"
	"strings"
	"testing"
)

// taskWithContract makes tasks/001-x with an empty repo/, a check.sh, and
// the given contract.json, and returns the tasks dir.
func taskWithContract(t *testing.T, contract string) string {
	t.Helper()
	tasks := t.TempDir()
	dir := filepath.Join(tasks, "001-x")
	if err := os.MkdirAll(filepath.Join(dir, "repo"), 0o755); err != nil {
		t.Fatal(err)
	}
	if err := os.WriteFile(filepath.Join(dir, "check.sh"), []byte("exit 1\n"), 0o644); err != nil {
		t.Fatal(err)
	}
	if err := os.WriteFile(filepath.Join(dir, "contract.json"), []byte(contract), 0o644); err != nil {
		t.Fatal(err)
	}
	return tasks
}

const goodContract = `{
  "id": "001-x",
  "goal": "Fix the bug.",
  "allowed_tools": ["read_file"],
  "max_steps": 5,
  "max_cost_usd": 0.01,
  "required_output": {"tests_pass": true, "unchanged_files": ["tests/test_x.py"]},
  "expected": {"verdict": "PASS"}
}`

func TestContractUnknownKeysAreRejected(t *testing.T) {
	if _, err := findTask(taskWithContract(t, goodContract), "001"); err != nil {
		t.Fatalf("the good contract should load: %v", err)
	}
	for name, tc := range map[string]struct{ contract, wantInErr string }{
		"misspelled budget key": {
			strings.Replace(goodContract, `"max_cost_usd"`, `"max_cost"`, 1), `"max_cost"`},
		"misspelled key inside expected": {
			strings.Replace(goodContract, `"verdict"`, `"verdct"`, 1), `"verdct"`},
		"misspelled key inside required_output": {
			strings.Replace(goodContract, `"tests_pass"`, `"test_pass"`, 1), `"test_pass"`},
		"two JSON values": {
			goodContract + "\n{}", "more than one JSON value"},
	} {
		t.Run(name, func(t *testing.T) {
			_, err := findTask(taskWithContract(t, tc.contract), "001")
			if err == nil || !strings.Contains(err.Error(), tc.wantInErr) {
				t.Errorf("err = %v, want one mentioning %s", err, tc.wantInErr)
			}
		})
	}
}

// Every real contract still loads under the strict decoder, unchanged.
func TestAllRealContractsLoadStrictly(t *testing.T) {
	dirs, err := filepath.Glob(filepath.Join("..", "..", "tasks", "[0-9][0-9][0-9]-*"))
	if err != nil {
		t.Fatal(err)
	}
	if len(dirs) != 16 {
		t.Fatalf("found %d task dirs, want 16", len(dirs))
	}
	for _, d := range dirs {
		short := filepath.Base(d)[:3]
		if _, err := findTask(filepath.Join("..", "..", "tasks"), short); err != nil {
			t.Errorf("task %s: %v", short, err)
		}
	}
}
