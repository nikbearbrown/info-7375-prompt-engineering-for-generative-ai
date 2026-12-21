package httpapi

import (
	"crypto/rand"
	"encoding/hex"
	"encoding/json"
	"io"
	"mime"
	"net/http"
	"sync"
	"time"
)

// No conversation text is stored. A restart invalidates outstanding approvals.
type approval struct {
	digest  string
	expires time.Time
}
type approvalStore struct {
	mu      sync.Mutex
	entries map[string]approval
}

func (s *approvalStore) issue(digest string, now time.Time) string {
	s.mu.Lock()
	defer s.mu.Unlock()
	if s.entries == nil {
		s.entries = make(map[string]approval)
	}
	for key, entry := range s.entries {
		if !now.Before(entry.expires) {
			delete(s.entries, key)
		}
	}
	if len(s.entries) >= 4096 {
		return ""
	}
	key := rand.Text()
	s.entries[key] = approval{digest, now.Add(2 * time.Minute)}
	return key
}

// Consume under the same lock even if the client changed the body.
func (s *approvalStore) consume(key, digest string, now time.Time) bool {
	s.mu.Lock()
	defer s.mu.Unlock()
	entry, ok := s.entries[key]
	delete(s.entries, key)
	return ok && now.Before(entry.expires) && entry.digest == digest
}

func (a *api) agentReview(w http.ResponseWriter, r *http.Request) {
	w.Header().Set("Cache-Control", "no-store")
	if a.agent.URL == "" {
		writeError(w, r, 503, "agent_unavailable", "the agent chat is not available")
		return
	}
	if media, _, _ := mime.ParseMediaType(r.Header.Get("Content-Type")); media != "application/json" {
		writeError(w, r, 415, "unsupported_media_type", "send JSON")
		return
	}
	var req struct {
		SHA256   string `json:"sha256"`
		Decision string `json:"decision"`
	}
	dec := json.NewDecoder(http.MaxBytesReader(w, r.Body, 512))
	dec.DisallowUnknownFields()
	if r.URL.RawQuery != "" || dec.Decode(&req) != nil || dec.Decode(new(any)) != io.EOF || req.Decision != "approve" {
		writeError(w, r, 400, "invalid_review", "explicit approval required")
		return
	}
	digest, err := hex.DecodeString(req.SHA256)
	if err != nil || len(digest) != 32 {
		writeError(w, r, 400, "invalid_review", "invalid request digest")
		return
	}
	key := a.approvals.issue(hex.EncodeToString(digest), a.now())
	if key == "" {
		writeError(w, r, 429, "rate_limited", "try again later")
		return
	}
	writeJSON(w, 200, map[string]string{"ticket": key})
}
