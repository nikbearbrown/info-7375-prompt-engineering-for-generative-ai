package httpapi

import (
	"crypto/sha256"
	"encoding/json"
	"fmt"
	"net/http"
	"net/http/httptest"
	"strings"
	"testing"
	"time"
)

func reviewRequest(body, decision string) *http.Request {
	r := httptest.NewRequest("POST", "/v1/agent/review", strings.NewReader(fmt.Sprintf(`{"decision":%q,"sha256":"%x"}`, decision, sha256.Sum256([]byte(body)))))
	r.Header.Set("Content-Type", "application/json")
	return r
}
func ticket(t *testing.T, h http.Handler, body string) string {
	t.Helper()
	w := httptest.NewRecorder()
	h.ServeHTTP(w, reviewRequest(body, "approve"))
	var result struct{ Ticket string }
	if json.Unmarshal(w.Body.Bytes(), &result) != nil || result.Ticket == "" {
		t.Fatalf("approval failed: %d %s", w.Code, w.Body.String())
	}
	return result.Ticket
}
func TestReviewGate(t *testing.T) {
	f := newFakeAgent(t, sseAgent(nil, 0))
	now := time.Now()
	h := New(Deps{DB: fakeDB{}, Store: fakeReader{}, Log: quietLog(), Now: func() time.Time { return now }, Agent: Agent{URL: f.srv.URL, Token: testAgentToken}})
	submit := func(body, key string, want int) {
		r := httptest.NewRequest("POST", "/v1/agent/chat", strings.NewReader(body))
		r.Header.Set("Content-Type", "application/json")
		r.Header.Set("X-Chat-Approval", key)
		w := httptest.NewRecorder()
		h.ServeHTTP(w, r)
		if w.Code != want {
			t.Fatalf("got %d want %d: %s", w.Code, want, w.Body.String())
		}
	}
	for _, decision := range []string{"refuse", "defer", ""} {
		w := httptest.NewRecorder()
		h.ServeHTTP(w, reviewRequest(oneQuestion, decision))
		if w.Code != 400 {
			t.Errorf("accepted %q", decision)
		}
	}
	submit(oneQuestion, "", 403)
	for _, change := range []string{"$900 to Mexico", "$100 to India", "$100 to Mexico by cash pickup"} {
		key := ticket(t, h, oneQuestion)
		submit(strings.Replace(oneQuestion, "$100 to Mexico", change, 1), key, 403)
		submit(oneQuestion, key, 403)
	}
	key := ticket(t, h, oneQuestion)
	now = now.Add(2 * time.Minute)
	submit(oneQuestion, key, 403)
	if f.count() != 0 {
		t.Fatal("unapproved request reached agent")
	}
	key = ticket(t, h, oneQuestion)
	submit(oneQuestion, key, 200)
	submit(oneQuestion, key, 403)
	if f.count() != 1 {
		t.Fatal("expected a single execution")
	}
}
