package httpapi

import (
	"context"
	"errors"
	"net/http"
	"time"

	"github.com/jackc/pgx/v5/pgconn"

	"github.com/revan1010/reminx/backend/internal/engine"
	"github.com/revan1010/reminx/backend/internal/store"
)

const (
	// queryTimeout is the longest time one request may use the database.
	queryTimeout = 5 * time.Second
	// staleAfter: data older than this is marked stale. Jobs run every hour.
	staleAfter = 2 * time.Hour
)

// Reader is the read-only data the handlers use. *store.Store satisfies it.
type Reader interface {
	ListProviders(ctx context.Context) ([]store.Provider, error)
	ListCorridors(ctx context.Context) ([]store.Corridor, error)
	DataStatus(ctx context.Context) ([]store.JobStatus, error)
	RunIssues(ctx context.Context, runIDs []string) ([]store.JobIssue, error)
	LatestQuotes(ctx context.Context, f store.LatestFilter) ([]store.Quote, error)
	QuoteHistory(ctx context.Context, f store.HistoryFilter) ([]store.Quote, error)
	CompareQuotes(ctx context.Context, f store.CompareFilter) ([]store.Quote, error)
	LatestReference(ctx context.Context, base, quote string, window time.Duration) (*store.FXRate, error)
	RouteObservations(ctx context.Context, corridor string, from, to time.Time) (*engine.RouteObservations, error)
	RouteData(ctx context.Context, corridor string, since time.Time) (*store.RouteData, error)
	BankData(ctx context.Context, corridor string) (*store.BankData, error)
}

// listBody is the response format for lists: {"data": [...]}.
type listBody[T any] struct {
	Data []T `json:"data"`
}

// dbError sends a safe error for a failed query and logs the detail.
func (a *api) dbError(w http.ResponseWriter, r *http.Request, err error) {
	var pgErr *pgconn.PgError
	// 57014 = query_canceled (statement_timeout).
	if errors.Is(err, context.DeadlineExceeded) || (errors.As(err, &pgErr) && pgErr.Code == "57014") {
		a.log.Warn("query timeout", "request_id", requestIDFrom(r.Context()), "path", r.URL.Path)
		writeError(w, r, http.StatusGatewayTimeout, "timeout", "the database did not answer in time")
		return
	}
	a.log.Error("query failed", "request_id", requestIDFrom(r.Context()), "path", r.URL.Path, "error", err.Error())
	writeError(w, r, http.StatusInternalServerError, "internal_error", "internal error")
}

func (a *api) providers(w http.ResponseWriter, r *http.Request) {
	ctx, cancel := context.WithTimeout(r.Context(), queryTimeout)
	defer cancel()
	list, err := a.db.ListProviders(ctx)
	if err != nil {
		a.dbError(w, r, err)
		return
	}
	writeJSON(w, http.StatusOK, listBody[store.Provider]{Data: nonNil(list)})
}

func (a *api) corridors(w http.ResponseWriter, r *http.Request) {
	ctx, cancel := context.WithTimeout(r.Context(), queryTimeout)
	defer cancel()
	list, err := a.db.ListCorridors(ctx)
	if err != nil {
		a.dbError(w, r, err)
		return
	}
	writeJSON(w, http.StatusOK, listBody[store.Corridor]{Data: nonNil(list)})
}

type lastRun struct {
	ID         string     `json:"id"`
	Status     string     `json:"status"`
	StartedAt  time.Time  `json:"started_at"`
	FinishedAt *time.Time `json:"finished_at"`
}

// maxIssuesPerJob caps the issues shown for one job (after duplicates are removed).
const maxIssuesPerJob = 10

type jobIssue struct {
	Provider string `json:"provider"`
	Message  string `json:"message"`
}

type jobStatus struct {
	Job           string     `json:"job"`
	LastRun       lastRun    `json:"last_run"`
	LastSuccessAt *time.Time `json:"last_success_at"`
	// LastDataAt: the newest run that stored data ('success' or 'partial').
	LastDataAt *time.Time `json:"last_data_at"`
	// Stale: no data stored in the stale window. A partial run counts: one failed
	// source does not make the data of the other sources old.
	Stale bool `json:"stale"`
	// Issues of the newest finished run: sources that did not report all their data.
	// null when the issues could not be read.
	Issues []jobIssue `json:"issues"`
}

type dataStatusBody struct {
	CheckedAt       time.Time   `json:"checked_at"`
	StaleAfterHours float64     `json:"stale_after_hours"`
	Data            []jobStatus `json:"data"`
}

func (a *api) dataStatus(w http.ResponseWriter, r *http.Request) {
	ctx, cancel := context.WithTimeout(r.Context(), queryTimeout)
	defer cancel()
	rows, err := a.db.DataStatus(ctx)
	if err != nil {
		a.dbError(w, r, err)
		return
	}
	issues := a.runIssues(ctx, r, rows)
	now := a.now().UTC()
	out := dataStatusBody{CheckedAt: now, StaleAfterHours: staleAfter.Hours(), Data: []jobStatus{}}
	for _, j := range rows {
		js := jobStatus{
			Job: j.JobKey,
			LastRun: lastRun{
				ID:         j.LastRunID,
				Status:     j.LastRunStatus,
				StartedAt:  j.LastStartedAt.UTC(),
				FinishedAt: utcPtr(j.LastFinishedAt),
			},
			LastSuccessAt: utcPtr(j.LastSuccessAt),
			LastDataAt:    utcPtr(j.LastDataAt),
			// No data yet, or the newest data is too old: stale.
			Stale: j.LastDataAt == nil || now.Sub(*j.LastDataAt) > staleAfter,
		}
		if issues != nil {
			js.Issues = []jobIssue{}
			if j.IssuesRunID != nil {
				js.Issues = nonNil(issues[*j.IssuesRunID])
			}
		}
		out.Data = append(out.Data, js)
	}
	writeJSON(w, http.StatusOK, out)
}

// runIssues reads the errors of each job's newest finished run, by run id, without duplicates.
// It returns nil when the read fails (for example no SELECT on ingestion_errors), so the
// status page still works; the failure is logged.
func (a *api) runIssues(ctx context.Context, r *http.Request, rows []store.JobStatus) map[string][]jobIssue {
	ids := []string{}
	for _, j := range rows {
		if j.IssuesRunID != nil {
			ids = append(ids, *j.IssuesRunID)
		}
	}
	list, err := a.db.RunIssues(ctx, ids)
	if err != nil {
		a.log.Warn("run issues not read", "request_id", requestIDFrom(r.Context()), "error", err.Error())
		return nil
	}
	out := map[string][]jobIssue{}
	seen := map[[3]string]bool{}
	for _, i := range list {
		k := [3]string{i.RunID, i.Provider, i.Message}
		if seen[k] || len(out[i.RunID]) >= maxIssuesPerJob {
			continue
		}
		seen[k] = true
		out[i.RunID] = append(out[i.RunID], jobIssue{Provider: i.Provider, Message: i.Message})
	}
	return out
}

func utcPtr(t *time.Time) *time.Time {
	if t == nil {
		return nil
	}
	u := t.UTC()
	return &u
}

// nonNil makes an empty list encode as [] and not null.
func nonNil[T any](s []T) []T {
	if s == nil {
		return []T{}
	}
	return s
}
