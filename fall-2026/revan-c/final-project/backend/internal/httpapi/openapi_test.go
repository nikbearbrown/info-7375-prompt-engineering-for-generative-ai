package httpapi

import (
	"encoding/json"
	"os"
	"regexp"
	"strings"
	"testing"
	"time"

	"github.com/revan1010/reminx/backend/internal/store"
)

func readSpec(t *testing.T) string {
	t.Helper()
	b, err := os.ReadFile("../../openapi.yaml")
	if err != nil {
		t.Fatal(err)
	}
	return string(b)
}

// TestOpenAPIHasEveryRoute keeps openapi.yaml in step with the routes.
func TestOpenAPIHasEveryRoute(t *testing.T) {
	spec := readSpec(t)
	a := &api{}
	for _, rt := range a.routes(Deps{}) {
		method, path, _ := strings.Cut(rt.pattern, " ")
		block := regexp.MustCompile(`(?m)^  ` + regexp.QuoteMeta(path) + `:\n    ` + strings.ToLower(method) + `:`)
		if !block.MatchString(spec) {
			t.Errorf("openapi.yaml does not describe %s", rt.pattern)
		}
	}
}

// TestOpenAPIQuoteFields checks that the Quote schema lists every JSON field the API sends.
func TestOpenAPIQuoteFields(t *testing.T) {
	spec := readSpec(t)
	m := regexp.MustCompile(`(?s)    Quote:\n      type: object\n      required: \[(.*?)\]`).FindStringSubmatch(spec)
	if m == nil {
		t.Fatal("Quote schema not found")
	}
	required := map[string]bool{}
	for _, f := range strings.Split(m[1], ",") {
		required[strings.TrimSpace(f)] = true
	}
	b, _ := json.Marshal(toQuoteJSON(store.Quote{}, time.Now()))
	var fields map[string]any
	_ = json.Unmarshal(b, &fields)
	for f := range fields {
		if !required[f] {
			t.Errorf("Quote field %q is not in openapi.yaml", f)
		}
		delete(required, f)
	}
	for f := range required {
		t.Errorf("openapi.yaml lists %q, but the API does not send it", f)
	}
}
