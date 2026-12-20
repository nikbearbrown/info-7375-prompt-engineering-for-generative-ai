package httpapi

import (
	"bytes"
	"context"
	"crypto/sha256"
	"crypto/subtle"
	"encoding/hex"
	"encoding/json"
	"errors"
	"io"
	"mime"
	"net/http"
	"strings"
	"time"
	"unicode/utf8"
)

// Agent chat (M5 phase 2, docs/m5-plan.md section 12). Go owns public access:
// it checks the body and the chat rate limit, then streams the answer of the
// private agent service back unchanged. The Anthropic key is only in the agent.
const (
	maxChatBody         = 64 << 10
	maxChatUserMessages = 20
	maxChatUserChars    = 2000
	maxChatAssistChars  = 8000
	// The agent stops each stream after 85 s. Go gives it 90 s, and the client write deadline is 95 s.
	agentStreamTimeout = 90 * time.Second
	agentWriteDeadline = 95 * time.Second
	agentHeaderTimeout = 15 * time.Second
)

// Agent settings. URL empty: the chat endpoint answers 503.
type Agent struct {
	URL       string // base URL, without /chat
	Token     string // shared secret; never log it
	PerMinute int    // chat questions per minute per client IP; 0 = no extra limit
	Client    *http.Client
}

type chatMessage struct {
	Role    string `json:"role"`
	Content string `json:"content"`
}

type chatRequest struct {
	Messages []chatMessage `json:"messages"`
}

// tokenOK compares in constant time. An empty configured token never matches.
func tokenOK(configured, got string) bool {
	return configured != "" && subtle.ConstantTimeCompare([]byte(configured), []byte(got)) == 1
}

// readChatRequest reads and checks the body with the same rules as the agent service.
// On a client error it returns the HTTP status, error code and a safe message (status 0 = ok).
func readChatRequest(w http.ResponseWriter, r *http.Request) (chatRequest, int, string, string) {
	var req chatRequest
	if r.URL.RawQuery != "" {
		return req, http.StatusBadRequest, "invalid_parameter", "this endpoint takes no query parameters; send a JSON body"
	}
	mt, _, err := mime.ParseMediaType(r.Header.Get("Content-Type"))
	if err != nil || mt != "application/json" {
		return req, http.StatusUnsupportedMediaType, "unsupported_media_type", "send the body as application/json"
	}
	dec := json.NewDecoder(http.MaxBytesReader(w, r.Body, maxChatBody))
	dec.DisallowUnknownFields()
	if err := dec.Decode(&req); err != nil {
		var tooBig *http.MaxBytesError
		if errors.As(err, &tooBig) {
			return req, http.StatusRequestEntityTooLarge, "body_too_large", "the request body is too large"
		}
		return req, http.StatusBadRequest, "invalid_body", `the body must be {"messages": [{"role": "user", "content": "..."}]}`
	}
	if _, err := dec.Token(); !errors.Is(err, io.EOF) {
		return req, http.StatusBadRequest, "invalid_body", "the body must hold exactly one JSON object"
	}
	bad := func(msg string) (chatRequest, int, string, string) {
		return req, http.StatusBadRequest, "invalid_body", msg
	}
	if len(req.Messages) == 0 {
		return bad(`field "messages" must be a non-empty list`)
	}
	users := 0
	for i, m := range req.Messages {
		want := "user"
		if i%2 == 1 {
			want = "assistant"
		}
		if m.Role != want {
			return bad("messages must alternate user and assistant, starting with user")
		}
		if strings.TrimSpace(m.Content) == "" {
			return bad("every message needs a non-empty content string")
		}
		n := utf8.RuneCountInString(m.Content)
		if want == "user" {
			users++
			if n > maxChatUserChars {
				return bad("a user message has more than 2000 characters")
			}
		} else if n > maxChatAssistChars {
			return bad("an assistant message has more than 8000 characters")
		}
	}
	if req.Messages[len(req.Messages)-1].Role != "user" {
		return bad("the last message must be from the user")
	}
	if users > maxChatUserMessages {
		return bad("at most 20 user messages; start a new conversation")
	}
	return req, 0, "", ""
}

func (a *api) agentChat(w http.ResponseWriter, r *http.Request) {
	if a.agent.URL == "" {
		writeError(w, r, http.StatusServiceUnavailable, "agent_unavailable", "the agent chat is not available")
		return
	}
	digest := sha256.New()
	r.Body = struct {
		io.Reader
		io.Closer
	}{io.TeeReader(r.Body, digest), r.Body}
	req, status, code, msg := readChatRequest(w, r)
	approved := a.approvals.consume(r.Header.Get("X-Chat-Approval"), hex.EncodeToString(digest.Sum(nil)), a.now())
	if status != 0 {
		writeError(w, r, status, code, msg)
		return
	}
	if !approved {
		writeError(w, r, 403, "approval_required", "review and approve this request again")
		return
	}
	if !a.chatLimiter.allowRequest(w, r) {
		return
	}
	body, _ := json.Marshal(req) // re-encoded: only the checked fields go to the agent

	ctx, cancel := context.WithTimeout(r.Context(), agentStreamTimeout)
	defer cancel()
	up, err := http.NewRequestWithContext(ctx, http.MethodPost, a.agent.URL+"/chat", bytes.NewReader(body))
	if err != nil {
		writeError(w, r, http.StatusInternalServerError, "internal_error", "internal error")
		return
	}
	up.Header.Set("Content-Type", "application/json")
	up.Header.Set("X-Agent-Token", a.agent.Token)
	up.Header.Set("X-Request-Id", requestIDFrom(r.Context()))
	resp, err := a.agent.Client.Do(up)
	if err != nil {
		a.log.Warn("agent request failed", "request_id", requestIDFrom(r.Context()), "error_type", errType(err))
		writeError(w, r, http.StatusServiceUnavailable, "agent_unavailable", "the agent chat is not available")
		return
	}
	defer resp.Body.Close()

	mt, _, _ := mime.ParseMediaType(resp.Header.Get("Content-Type"))
	if resp.StatusCode != http.StatusOK || mt != "text/event-stream" {
		// The agent checks the body with the same rules, so any error here is ours.
		a.log.Error("agent answered with an error", "request_id", requestIDFrom(r.Context()), "status", resp.StatusCode)
		writeError(w, r, http.StatusBadGateway, "agent_error", "the agent chat had an error")
		return
	}

	rc := http.NewResponseController(w)
	_ = rc.SetWriteDeadline(time.Now().Add(agentWriteDeadline)) // longer than the server WriteTimeout (30 s)
	w.Header().Set("Content-Type", "text/event-stream; charset=utf-8")
	w.Header().Set("X-Accel-Buffering", "no")
	w.WriteHeader(http.StatusOK)
	_ = rc.Flush()

	buf := make([]byte, 4096)
	for {
		n, err := resp.Body.Read(buf)
		if n > 0 {
			if _, werr := w.Write(buf[:n]); werr != nil {
				return // the client left; the context cancels the agent request
			}
			_ = rc.Flush()
		}
		if errors.Is(err, io.EOF) {
			return
		}
		if err != nil {
			a.log.Warn("agent stream broke", "request_id", requestIDFrom(r.Context()), "error_type", errType(err))
			_, _ = io.WriteString(w, "event: error\ndata: {\"code\":\"agent_stream_error\",\"message\":\"The answer stopped. "+
				"Please try again.\",\"request_id\":\""+requestIDFrom(r.Context())+"\"}\n\n")
			_ = rc.Flush()
			return
		}
	}
}

// errType names an error without its text (the text can hold URLs).
func errType(err error) string {
	switch {
	case errors.Is(err, context.DeadlineExceeded):
		return "timeout"
	case errors.Is(err, context.Canceled):
		return "canceled"
	default:
		return "network"
	}
}

// newAgentClient is the HTTP client for the private agent service. No total timeout:
// the stream can run long; the request context ends it.
func newAgentClient() *http.Client {
	t := http.DefaultTransport.(*http.Transport).Clone()
	t.ResponseHeaderTimeout = agentHeaderTimeout
	return &http.Client{Transport: t, CheckRedirect: func(*http.Request, []*http.Request) error {
		return http.ErrUseLastResponse
	}}
}
