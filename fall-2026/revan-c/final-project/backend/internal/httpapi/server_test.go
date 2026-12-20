package httpapi

import (
	"context"
	"encoding/json"
	"errors"
	"io"
	"log/slog"
	"net/http"
	"net/http/httptest"
	"strings"
	"testing"

	"github.com/revan1010/reminx/backend/internal/testdb"
)

type fakeDB struct{ err error }

func (f fakeDB) Ping(context.Context) error { return f.err }

func quietLog() *slog.Logger { return slog.New(slog.NewTextHandler(io.Discard, nil)) }

func do(t *testing.T, h http.Handler, method, path string, hdr map[string]string) *httptest.ResponseRecorder {
	t.Helper()
	req := httptest.NewRequest(method, path, nil)
	for k, v := range hdr {
		req.Header.Set(k, v)
	}
	rec := httptest.NewRecorder()
	h.ServeHTTP(rec, req)
	return rec
}

func decodeError(t *testing.T, rec *httptest.ResponseRecorder) errorDetail {
	t.Helper()
	var body errorBody
	if err := json.Unmarshal(rec.Body.Bytes(), &body); err != nil {
		t.Fatalf("body is not the error format: %v: %s", err, rec.Body.String())
	}
	if body.Error.RequestID == "" || body.Error.RequestID != rec.Header().Get("X-Request-Id") {
		t.Fatalf("request_id %q does not match header %q", body.Error.RequestID, rec.Header().Get("X-Request-Id"))
	}
	return body.Error
}

func TestHealthz(t *testing.T) {
	h := New(Deps{DB: fakeDB{}, Log: quietLog()})
	rec := do(t, h, "GET", "/healthz", nil)
	if rec.Code != 200 || !strings.Contains(rec.Body.String(), `"ok"`) {
		t.Fatalf("got %d %s", rec.Code, rec.Body.String())
	}
	if ct := rec.Header().Get("Content-Type"); !strings.HasPrefix(ct, "application/json") {
		t.Fatalf("content type %q", ct)
	}
	if rec.Header().Get("X-Content-Type-Options") != "nosniff" {
		t.Fatal("missing nosniff header")
	}
}

func TestReadyz(t *testing.T) {
	ok := New(Deps{DB: fakeDB{}, Log: quietLog()})
	if rec := do(t, ok, "GET", "/readyz", nil); rec.Code != 200 {
		t.Fatalf("got %d", rec.Code)
	}

	down := New(Deps{DB: fakeDB{err: errors.New("dial tcp 10.0.0.1:5432: secret detail")}, Log: quietLog()})
	rec := do(t, down, "GET", "/readyz", nil)
	if rec.Code != 503 {
		t.Fatalf("got %d", rec.Code)
	}
	if e := decodeError(t, rec); e.Code != "database_unavailable" {
		t.Fatalf("code %q", e.Code)
	}
	if strings.Contains(rec.Body.String(), "secret detail") {
		t.Fatal("database error detail leaked to the client")
	}
}

func TestNotFoundAndMethodNotAllowed(t *testing.T) {
	h := New(Deps{DB: fakeDB{}, Log: quietLog()})

	rec := do(t, h, "GET", "/nope", nil)
	if rec.Code != 404 || decodeError(t, rec).Code != "not_found" {
		t.Fatalf("got %d %s", rec.Code, rec.Body.String())
	}

	rec = do(t, h, "POST", "/healthz", nil)
	if rec.Code != 405 || decodeError(t, rec).Code != "method_not_allowed" {
		t.Fatalf("got %d %s", rec.Code, rec.Body.String())
	}
	if rec.Header().Get("Allow") != "GET, HEAD" {
		t.Fatalf("Allow = %q", rec.Header().Get("Allow"))
	}

	if rec := do(t, h, "HEAD", "/healthz", nil); rec.Code != 200 {
		t.Fatalf("HEAD got %d", rec.Code)
	}
}

func TestRequestID(t *testing.T) {
	h := New(Deps{DB: fakeDB{}, Log: quietLog()})

	rec := do(t, h, "GET", "/healthz", map[string]string{"X-Request-Id": "abc-123"})
	if got := rec.Header().Get("X-Request-Id"); got != "abc-123" {
		t.Fatalf("valid id not kept: %q", got)
	}

	rec = do(t, h, "GET", "/healthz", map[string]string{"X-Request-Id": "bad id <script>"})
	if got := rec.Header().Get("X-Request-Id"); got == "bad id <script>" || len(got) != 32 {
		t.Fatalf("unsafe id not replaced: %q", got)
	}

	rec = do(t, h, "GET", "/healthz", nil)
	if len(rec.Header().Get("X-Request-Id")) != 32 {
		t.Fatal("no generated request id")
	}
}

func TestPanicIsInternalError(t *testing.T) {
	panicky := http.HandlerFunc(func(http.ResponseWriter, *http.Request) { panic("boom") })
	h := withRequestID(withRecover(quietLog(), panicky))
	rec := do(t, h, "GET", "/x", nil)
	if rec.Code != 500 {
		t.Fatalf("got %d", rec.Code)
	}
	e := decodeError(t, rec)
	if e.Code != "internal_error" || strings.Contains(rec.Body.String(), "boom") {
		t.Fatalf("bad body %s", rec.Body.String())
	}
}

// TestReadyzRealDatabase uses a temporary local PostgreSQL database.
func TestReadyzRealDatabase(t *testing.T) {
	pool := testdb.New(t)
	h := New(Deps{DB: pool, Log: quietLog()})
	if rec := do(t, h, "GET", "/readyz", nil); rec.Code != 200 {
		t.Fatalf("got %d %s", rec.Code, rec.Body.String())
	}
}
