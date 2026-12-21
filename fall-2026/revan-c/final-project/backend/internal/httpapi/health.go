package httpapi

import (
	"context"
	"log/slog"
	"net/http"
	"time"
)

// readyTimeout is the longest time /readyz waits for the database.
const readyTimeout = 2 * time.Second

func healthz(w http.ResponseWriter, r *http.Request) {
	writeJSON(w, http.StatusOK, map[string]string{"status": "ok"})
}

func readyz(db Pinger, log *slog.Logger) http.HandlerFunc {
	return func(w http.ResponseWriter, r *http.Request) {
		ctx, cancel := context.WithTimeout(r.Context(), readyTimeout)
		defer cancel()
		if err := db.Ping(ctx); err != nil {
			log.Warn("readiness check failed", "request_id", requestIDFrom(r.Context()), "error", err.Error())
			writeError(w, r, http.StatusServiceUnavailable, "database_unavailable", "database is not reachable")
			return
		}
		writeJSON(w, http.StatusOK, map[string]string{"status": "ready"})
	}
}
