package httpapi

import (
	"math"
	"net"
	"net/http"
	"strconv"
	"strings"
	"sync"
	"time"
)

// RateLimit settings. Zero PerMinute turns the limit off.
type RateLimit struct {
	PerMinute int
	// ClientIPHeader is the header that the proxy in front of the API sets to the
	// client IP (for example X-Forwarded-For on Railway). Empty: use the TCP peer
	// address. For X-Forwarded-For the last entry is used, because the proxy adds it;
	// entries before it come from the client and can be false.
	ClientIPHeader string
}

type bucket struct {
	tokens float64
	last   time.Time
}

// limiter is a token bucket per client IP, in memory. Each client can make
// PerMinute requests at once, and gets PerMinute new requests per minute.
type limiter struct {
	cfg       RateLimit
	now       func() time.Time
	mu        sync.Mutex
	buckets   map[string]*bucket
	lastSweep time.Time
}

func newLimiter(cfg RateLimit, now func() time.Time) *limiter {
	return &limiter{cfg: cfg, now: now, buckets: map[string]*bucket{}}
}

// allow takes one token for ip. If there is none, it returns false and the wait time.
func (l *limiter) allow(ip string) (bool, time.Duration) {
	l.mu.Lock()
	defer l.mu.Unlock()
	now := l.now()
	capacity := float64(l.cfg.PerMinute)
	perSecond := capacity / 60

	// Remove full, idle buckets once a minute, so the map does not grow without limit.
	if now.Sub(l.lastSweep) > time.Minute {
		for k, b := range l.buckets {
			if now.Sub(b.last) > time.Minute {
				delete(l.buckets, k)
			}
		}
		l.lastSweep = now
	}

	b, ok := l.buckets[ip]
	if !ok {
		b = &bucket{tokens: capacity, last: now}
		l.buckets[ip] = b
	}
	b.tokens = math.Min(capacity, b.tokens+now.Sub(b.last).Seconds()*perSecond)
	b.last = now
	if b.tokens >= 1 {
		b.tokens--
		return true, 0
	}
	return false, time.Duration((1 - b.tokens) / perSecond * float64(time.Second))
}

func (l *limiter) clientIP(r *http.Request) string {
	if h := l.cfg.ClientIPHeader; h != "" {
		if v := r.Header.Get(h); v != "" {
			if strings.EqualFold(h, "X-Forwarded-For") {
				parts := strings.Split(v, ",")
				v = parts[len(parts)-1]
			}
			return strings.TrimSpace(v)
		}
	}
	host, _, err := net.SplitHostPort(r.RemoteAddr)
	if err != nil {
		return r.RemoteAddr
	}
	return host
}

// allowRequest takes a token for the client of r. If there is none, it sends 429 and returns false.
// A zero PerMinute allows every request.
func (l *limiter) allowRequest(w http.ResponseWriter, r *http.Request) bool {
	if l.cfg.PerMinute <= 0 {
		return true
	}
	ok, wait := l.allow(l.clientIP(r))
	if !ok {
		w.Header().Set("Retry-After", strconv.Itoa(int(math.Ceil(wait.Seconds()))))
		writeError(w, r, http.StatusTooManyRequests, "rate_limited", "too many requests; try again later")
	}
	return ok
}

// withRateLimit sends 429 when a client makes too many requests.
// Health checks are not limited (the platform calls them). Requests with the
// agent token (X-Agent-Token) are not limited: on the private network all agent
// tool calls come from one address, and the agent has its own limits.
func withRateLimit(l *limiter, agentToken string, next http.Handler) http.Handler {
	if l.cfg.PerMinute <= 0 {
		return next
	}
	return http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		if r.URL.Path == "/healthz" || r.URL.Path == "/readyz" || tokenOK(agentToken, r.Header.Get("X-Agent-Token")) {
			next.ServeHTTP(w, r)
			return
		}
		if l.allowRequest(w, r) {
			next.ServeHTTP(w, r)
		}
	})
}
