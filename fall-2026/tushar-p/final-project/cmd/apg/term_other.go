//go:build !darwin && !linux

package main

import "os"

// isTerminal is always false where the harness has no terminal check, so
// the gate always defers there: the diff is copied to out/ for later
// review, not applied (D34).
func isTerminal(*os.File) bool { return false }
