package httpapi

import (
	"net/http"
	"net/http/httptest"
	"testing"
	"time"

	"github.com/jackc/pgx/v5/pgconn"
)

func TestRateLimit(t *testing.T) {
	now := fixedNow
	clock := func() time.Time { return now }
	h := New(Deps{DB: fakeDB{}, Store: fakeReader{}, Log: quietLog(), Now: clock,
		RateLimit: RateLimit{PerMinute: 3, ClientIPHeader: "X-Forwarded-For"}})

	call := func(xff string) *httptest.ResponseRecorder {
		return do(t, h, "GET", "/v1/providers", map[string]string{"X-Forwarded-For": xff})
	}
	for i := 0; i < 3; i++ {
		if rec := call("1.1.1.1"); rec.Code != 200 {
			t.Fatalf("request %d: %d", i+1, rec.Code)
		}
	}
	rec := call("1.1.1.1")
	if rec.Code != 429 || decodeError(t, rec).Code != "rate_limited" || rec.Header().Get("Retry-After") != "20" {
		t.Fatalf("4th request: %d Retry-After=%q %s", rec.Code, rec.Header().Get("Retry-After"), rec.Body.String())
	}
	// The client cannot escape the limit with a false first entry: the proxy adds the last one.
	if rec := call("9.9.9.9, 1.1.1.1"); rec.Code != 429 {
		t.Fatalf("false X-Forwarded-For entry escaped the limit: %d", rec.Code)
	}
	// Another client has its own bucket.
	if rec := call("2.2.2.2"); rec.Code != 200 {
		t.Fatalf("other client: %d", rec.Code)
	}
	// Health checks are not limited.
	for i := 0; i < 5; i++ {
		if rec := do(t, h, "GET", "/healthz", map[string]string{"X-Forwarded-For": "1.1.1.1"}); rec.Code != 200 {
			t.Fatalf("healthz limited: %d", rec.Code)
		}
	}
	// After 20 s one new request is allowed (3 per minute).
	now = now.Add(20 * time.Second)
	if rec := call("1.1.1.1"); rec.Code != 200 {
		t.Fatalf("after 20 s: %d", rec.Code)
	}
	if rec := call("1.1.1.1"); rec.Code != 429 {
		t.Fatalf("second request after 20 s: %d", rec.Code)
	}
}

func TestRateLimitOff(t *testing.T) {
	h := New(Deps{DB: fakeDB{}, Store: fakeReader{}, Log: quietLog()})
	for i := 0; i < 100; i++ {
		if rec := do(t, h, "GET", "/v1/providers", nil); rec.Code != 200 {
			t.Fatalf("request %d: %d", i+1, rec.Code)
		}
	}
}

func TestCORS(t *testing.T) {
	h := New(Deps{DB: fakeDB{}, Store: fakeReader{}, Log: quietLog(), CORSOrigins: []string{"https://app.example.com"}})

	rec := do(t, h, "GET", "/v1/providers", map[string]string{"Origin": "https://app.example.com"})
	if rec.Header().Get("Access-Control-Allow-Origin") != "https://app.example.com" {
		t.Fatalf("allowed origin: headers %v", rec.Header())
	}
	rec = do(t, h, "GET", "/v1/providers", map[string]string{"Origin": "https://evil.example"})
	if rec.Header().Get("Access-Control-Allow-Origin") != "" {
		t.Fatal("other origin must get no CORS header")
	}
	req := httptest.NewRequest("OPTIONS", "/v1/quotes", nil)
	req.Header.Set("Origin", "https://app.example.com")
	req.Header.Set("Access-Control-Request-Method", "GET")
	pre := httptest.NewRecorder()
	h.ServeHTTP(pre, req)
	if pre.Code != http.StatusNoContent || pre.Header().Get("Access-Control-Allow-Methods") != "GET, HEAD, POST" {
		t.Fatalf("preflight: %d %v", pre.Code, pre.Header())
	}

	none := New(Deps{DB: fakeDB{}, Store: fakeReader{}, Log: quietLog()})
	rec = do(t, none, "GET", "/v1/providers", map[string]string{"Origin": "https://app.example.com"})
	if rec.Header().Get("Access-Control-Allow-Origin") != "" {
		t.Fatal("no origins configured: no CORS header")
	}
}

func TestStatementTimeoutIs504(t *testing.T) {
	h := New(Deps{DB: fakeDB{}, Store: fakeReader{err: &pgconn.PgError{Code: "57014", Message: "canceling statement due to statement timeout"}}, Log: quietLog()})
	rec := do(t, h, "GET", "/v1/providers", nil)
	if rec.Code != 504 || decodeError(t, rec).Code != "timeout" {
		t.Fatalf("%d %s", rec.Code, rec.Body.String())
	}
}
