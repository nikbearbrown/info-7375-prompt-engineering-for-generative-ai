package httpapi

import (
	"encoding/json"
	"fmt"
	"io"
	"net/http"
	"net/http/httptest"
	"strings"
	"sync"
	"testing"
	"time"
)

const testAgentToken = "0123456789abcdef0123456789abcdef-test"

// fakeAgent is an agent service that records requests and answers with the handler.
type fakeAgent struct {
	mu   sync.Mutex
	reqs []recordedReq
	srv  *httptest.Server
}

type recordedReq struct {
	path, token, requestID, contentType string
	body                                []byte
}

func newFakeAgent(t *testing.T, handle func(w http.ResponseWriter, r *http.Request)) *fakeAgent {
	t.Helper()
	f := &fakeAgent{}
	f.srv = httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		b, _ := io.ReadAll(r.Body)
		f.mu.Lock()
		f.reqs = append(f.reqs, recordedReq{r.URL.Path, r.Header.Get("X-Agent-Token"), r.Header.Get("X-Request-Id"),
			r.Header.Get("Content-Type"), b})
		f.mu.Unlock()
		handle(w, r)
	}))
	t.Cleanup(f.srv.Close)
	return f
}

func (f *fakeAgent) count() int {
	f.mu.Lock()
	defer f.mu.Unlock()
	return len(f.reqs)
}

// sseAgent sends the events with a pause between them (flushing each one).
func sseAgent(events []string, pause time.Duration) func(http.ResponseWriter, *http.Request) {
	return func(w http.ResponseWriter, r *http.Request) {
		w.Header().Set("Content-Type", "text/event-stream; charset=utf-8")
		w.WriteHeader(200)
		for _, e := range events {
			_, _ = io.WriteString(w, e)
			w.(http.Flusher).Flush()
			time.Sleep(pause)
		}
	}
}

func chatAPI(agentURL string, perMinute int, rl RateLimit) http.Handler {
	return New(Deps{DB: fakeDB{}, Store: fakeReader{}, Log: quietLog(), RateLimit: rl,
		Agent: Agent{URL: agentURL, Token: testAgentToken, PerMinute: perMinute}})
}

func postChat(t *testing.T, h http.Handler, body string, hdr map[string]string) *httptest.ResponseRecorder {
	t.Helper()
	headers := map[string]string{"X-Chat-Approval": ticket(t, h, body)}
	for k, v := range hdr {
		headers[k] = v
	}
	return rawChat(t, h, body, headers)
}

func rawChat(t *testing.T, h http.Handler, body string, hdr map[string]string) *httptest.ResponseRecorder {
	t.Helper()
	req := httptest.NewRequest("POST", "/v1/agent/chat", strings.NewReader(body))
	req.Header.Set("Content-Type", "application/json")
	for k, v := range hdr {
		req.Header.Set(k, v)
	}
	rec := httptest.NewRecorder()
	h.ServeHTTP(rec, req)
	return rec
}

const oneQuestion = `{"messages":[{"role":"user","content":"Cheapest way to send $100 to Mexico?"}]}`

func TestAgentChatOff(t *testing.T) {
	h := New(Deps{DB: fakeDB{}, Store: fakeReader{}, Log: quietLog()})
	rec := rawChat(t, h, oneQuestion, nil)
	if rec.Code != 503 || decodeError(t, rec).Code != "agent_unavailable" {
		t.Fatalf("%d %s", rec.Code, rec.Body.String())
	}
}

func TestAgentChatBadRequests(t *testing.T) {
	agent := newFakeAgent(t, sseAgent(nil, 0))
	h := chatAPI(agent.srv.URL, 0, RateLimit{})
	long := strings.Repeat("é", 2001) // 2001 characters, 4002 bytes
	many := `{"messages":[` + strings.Repeat(`{"role":"user","content":"q"},{"role":"assistant","content":"a"},`, 20) +
		`{"role":"user","content":"q"}]}`
	for _, tc := range []struct {
		name, body, ctype string
		status            int
		code              string
	}{
		{"not json", "nope", "application/json", 400, "invalid_body"},
		{"two objects", oneQuestion + oneQuestion, "application/json", 400, "invalid_body"},
		{"unknown field", `{"messages":[{"role":"user","content":"a"}],"model":"x"}`, "application/json", 400, "invalid_body"},
		{"unknown message field", `{"messages":[{"role":"user","content":"a","name":"x"}]}`, "application/json", 400, "invalid_body"},
		{"empty list", `{"messages":[]}`, "application/json", 400, "invalid_body"},
		{"no messages", `{}`, "application/json", 400, "invalid_body"},
		{"starts with assistant", `{"messages":[{"role":"assistant","content":"a"}]}`, "application/json", 400, "invalid_body"},
		{"system role", `{"messages":[{"role":"system","content":"a"}]}`, "application/json", 400, "invalid_body"},
		{"two users", `{"messages":[{"role":"user","content":"a"},{"role":"user","content":"b"}]}`, "application/json", 400, "invalid_body"},
		{"ends with assistant", `{"messages":[{"role":"user","content":"a"},{"role":"assistant","content":"b"}]}`, "application/json", 400, "invalid_body"},
		{"blank content", `{"messages":[{"role":"user","content":"   "}]}`, "application/json", 400, "invalid_body"},
		{"number content", `{"messages":[{"role":"user","content":5}]}`, "application/json", 400, "invalid_body"},
		{"long user message", `{"messages":[{"role":"user","content":"` + long + `"}]}`, "application/json", 400, "invalid_body"},
		{"21 user messages", many, "application/json", 400, "invalid_body"},
		{"too large", `{"messages":[{"role":"user","content":"` + strings.Repeat("a", maxChatBody) + `"}]}`, "application/json", 413, "body_too_large"},
		{"wrong type", oneQuestion, "text/plain", 415, "unsupported_media_type"},
	} {
		t.Run(tc.name, func(t *testing.T) {
			rec := rawChat(t, h, tc.body, map[string]string{"Content-Type": tc.ctype})
			if rec.Code != tc.status || decodeError(t, rec).Code != tc.code {
				t.Fatalf("%d %s", rec.Code, rec.Body.String())
			}
		})
	}
	rec := httptest.NewRecorder()
	req := httptest.NewRequest("POST", "/v1/agent/chat?x=1", strings.NewReader(oneQuestion))
	req.Header.Set("Content-Type", "application/json")
	h.ServeHTTP(rec, req)
	if rec.Code != 400 || decodeError(t, rec).Code != "invalid_parameter" {
		t.Fatalf("query: %d", rec.Code)
	}
	if rec := do(t, h, "GET", "/v1/agent/chat", nil); rec.Code != 405 || rec.Header().Get("Allow") != "POST" {
		t.Fatalf("GET: %d %q", rec.Code, rec.Header().Get("Allow"))
	}
	if n := agent.count(); n != 0 {
		t.Fatalf("the agent got %d requests for bad input", n)
	}
	// 2000 characters of 2 bytes each is allowed (characters, not bytes, are counted).
	ok := `{"messages":[{"role":"user","content":"` + strings.Repeat("é", 2000) + `"}]}`
	if rec := postChat(t, h, ok, nil); rec.Code != 200 {
		t.Fatalf("2000 characters: %d %s", rec.Code, rec.Body.String())
	}
}

// TestAgentChatStreams runs a real HTTP server with a short WriteTimeout: the
// stream must still arrive whole, event by event, with the right headers to the agent.
func TestAgentChatStreams(t *testing.T) {
	events := []string{
		"event: tool\ndata: {\"name\":\"compare_routes\",\"status\":\"start\"}\n\n",
		"event: text\ndata: {\"text\":\"Wise \"}\n\n",
		"event: text\ndata: {\"text\":\"is best.\"}\n\n",
		"event: done\ndata: {\"text\":\"Wise is best.\"}\n\n",
	}
	agent := newFakeAgent(t, sseAgent(events, 150*time.Millisecond))
	api := httptest.NewUnstartedServer(chatAPI(agent.srv.URL, 0, RateLimit{}))
	api.Config.WriteTimeout = 300 * time.Millisecond // the stream takes about 600 ms
	api.Start()
	t.Cleanup(api.Close)

	body := `{"messages":[{"role":"user","content":"Q1"},{"role":"assistant","content":"A1"},{"role":"user","content":"Q2"}]}`
	req, _ := http.NewRequest("POST", api.URL+"/v1/agent/chat", strings.NewReader(body))
	req.Header.Set("Content-Type", "application/json")
	req.Header.Set("X-Chat-Approval", ticket(t, api.Config.Handler, body))
	req.Header.Set("X-Request-Id", "req.chat-1")
	req.Header.Set("X-Agent-Token", "client-must-not-pass-this")
	start := time.Now()
	resp, err := http.DefaultClient.Do(req)
	if err != nil {
		t.Fatal(err)
	}
	defer resp.Body.Close()
	if resp.StatusCode != 200 || !strings.HasPrefix(resp.Header.Get("Content-Type"), "text/event-stream") {
		t.Fatalf("%d %q", resp.StatusCode, resp.Header.Get("Content-Type"))
	}
	// The first event arrives before the agent is done (streamed, not buffered).
	first := make([]byte, len(events[0]))
	if _, err := io.ReadFull(resp.Body, first); err != nil || string(first) != events[0] {
		t.Fatalf("first event: %q %v", first, err)
	}
	if d := time.Since(start); d > 400*time.Millisecond {
		t.Fatalf("first event came after %v: not streamed", d)
	}
	rest, err := io.ReadAll(resp.Body)
	if err != nil {
		t.Fatalf("stream cut: %v", err)
	}
	if got := string(first) + string(rest); got != strings.Join(events, "") {
		t.Fatalf("stream changed:\n%s", got)
	}

	if agent.count() != 1 {
		t.Fatalf("agent requests: %d", agent.count())
	}
	got := agent.reqs[0]
	if got.path != "/chat" || got.token != testAgentToken || got.requestID != "req.chat-1" || got.contentType != "application/json" {
		t.Fatalf("agent request: %+v", got)
	}
	var sent chatRequest
	if err := json.Unmarshal(got.body, &sent); err != nil || len(sent.Messages) != 3 || sent.Messages[2].Content != "Q2" {
		t.Fatalf("agent body: %s", got.body)
	}
}

func TestAgentChatAgentErrors(t *testing.T) {
	for _, status := range []int{400, 401, 500} {
		agent := newFakeAgent(t, func(w http.ResponseWriter, r *http.Request) {
			http.Error(w, `{"error":{"code":"x","message":"secret detail","request_id":"r"}}`, status)
		})
		rec := postChat(t, chatAPI(agent.srv.URL, 0, RateLimit{}), oneQuestion, nil)
		if rec.Code != 502 || decodeError(t, rec).Code != "agent_error" || strings.Contains(rec.Body.String(), "secret") {
			t.Fatalf("agent %d: %d %s", status, rec.Code, rec.Body.String())
		}
	}
	// A 200 that is not a stream is an error too.
	agent := newFakeAgent(t, func(w http.ResponseWriter, r *http.Request) { writeJSON(w, 200, map[string]string{}) })
	if rec := postChat(t, chatAPI(agent.srv.URL, 0, RateLimit{}), oneQuestion, nil); rec.Code != 502 {
		t.Fatalf("JSON 200: %d", rec.Code)
	}
	// Agent down.
	down := httptest.NewServer(http.NotFoundHandler())
	url := down.URL
	down.Close()
	rec := postChat(t, chatAPI(url, 0, RateLimit{}), oneQuestion, nil)
	if rec.Code != 503 || decodeError(t, rec).Code != "agent_unavailable" {
		t.Fatalf("agent down: %d %s", rec.Code, rec.Body.String())
	}
}

func TestAgentChatStreamBreaks(t *testing.T) {
	agent := newFakeAgent(t, func(w http.ResponseWriter, r *http.Request) {
		conn, buf, err := w.(http.Hijacker).Hijack()
		if err != nil {
			return
		}
		defer conn.Close()
		// A chunked response that stops in the middle.
		fmt.Fprint(buf, "HTTP/1.1 200 OK\r\nContent-Type: text/event-stream\r\nTransfer-Encoding: chunked\r\n\r\n")
		fmt.Fprintf(buf, "%x\r\n%s\r\n", 20, "event: text\ndata: {}")
		_ = buf.Flush()
	})
	rec := postChat(t, chatAPI(agent.srv.URL, 0, RateLimit{}), oneQuestion, nil)
	if rec.Code != 200 || !strings.Contains(rec.Body.String(), "agent_stream_error") {
		t.Fatalf("%d %s", rec.Code, rec.Body.String())
	}
}

func TestAgentChatRateLimit(t *testing.T) {
	agent := newFakeAgent(t, sseAgent([]string{"event: done\ndata: {}\n\n"}, 0))
	h := chatAPI(agent.srv.URL, 2, RateLimit{ClientIPHeader: "X-Real-IP"})
	ip := func(v string) map[string]string { return map[string]string{"X-Real-IP": v} }
	for i := 0; i < 2; i++ {
		if rec := postChat(t, h, oneQuestion, ip("1.1.1.1")); rec.Code != 200 {
			t.Fatalf("question %d: %d", i+1, rec.Code)
		}
	}
	rec := postChat(t, h, oneQuestion, ip("1.1.1.1"))
	if rec.Code != 429 || decodeError(t, rec).Code != "rate_limited" || rec.Header().Get("Retry-After") == "" {
		t.Fatalf("3rd question: %d", rec.Code)
	}
	if rec := postChat(t, h, oneQuestion, ip("2.2.2.2")); rec.Code != 200 {
		t.Fatalf("other client: %d", rec.Code)
	}
	// Bad bodies do not use up the chat limit.
	for i := 0; i < 5; i++ {
		rawChat(t, h, "{}", ip("3.3.3.3"))
	}
	if rec := postChat(t, h, oneQuestion, ip("3.3.3.3")); rec.Code != 200 {
		t.Fatalf("after bad bodies: %d", rec.Code)
	}
	// The agent token does not skip the chat limit.
	tok := map[string]string{"X-Real-IP": "1.1.1.1", "X-Agent-Token": testAgentToken}
	if rec := postChat(t, h, oneQuestion, tok); rec.Code != 429 {
		t.Fatalf("token skipped the chat limit: %d", rec.Code)
	}
}

func TestAgentTokenSkipsIPLimit(t *testing.T) {
	h := New(Deps{DB: fakeDB{}, Store: fakeReader{}, Log: quietLog(), Now: func() time.Time { return fixedNow },
		RateLimit: RateLimit{PerMinute: 1}, Agent: Agent{Token: testAgentToken}})
	for i := 0; i < 5; i++ {
		if rec := do(t, h, "GET", "/v1/providers", map[string]string{"X-Agent-Token": testAgentToken}); rec.Code != 200 {
			t.Fatalf("with token, request %d: %d", i+1, rec.Code)
		}
	}
	if rec := do(t, h, "GET", "/v1/providers", map[string]string{"X-Agent-Token": "wrong"}); rec.Code != 200 {
		t.Fatalf("first request without the right token: %d", rec.Code)
	}
	if rec := do(t, h, "GET", "/v1/providers", map[string]string{"X-Agent-Token": "wrong"}); rec.Code != 429 {
		t.Fatalf("wrong token skipped the limit: %d", rec.Code)
	}
	// No token configured: an empty header never matches.
	h = New(Deps{DB: fakeDB{}, Store: fakeReader{}, Log: quietLog(), Now: func() time.Time { return fixedNow },
		RateLimit: RateLimit{PerMinute: 1}})
	do(t, h, "GET", "/v1/providers", nil)
	if rec := do(t, h, "GET", "/v1/providers", map[string]string{"X-Agent-Token": ""}); rec.Code != 429 {
		t.Fatalf("empty token skipped the limit: %d", rec.Code)
	}
}
