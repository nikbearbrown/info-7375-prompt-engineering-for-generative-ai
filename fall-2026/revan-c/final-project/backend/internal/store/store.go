// Package store has the read-only SQL queries of the API.
// All queries are parameterized. Only live data is returned (data_origin = 'live').
package store

import (
	"context"
	"time"

	"github.com/jackc/pgx/v5"
	"github.com/jackc/pgx/v5/pgxpool"
)

// Store reads from PostgreSQL.
type Store struct {
	pool *pgxpool.Pool
}

// New returns a Store that uses pool.
func New(pool *pgxpool.Pool) *Store { return &Store{pool: pool} }

type Provider struct {
	Slug        string `json:"slug"`
	DisplayName string `json:"display_name"`
	SourceType  string `json:"source_type"`
	Enabled     bool   `json:"enabled"`
}

type Corridor struct {
	Code                string `json:"code"`
	SourceCountry       string `json:"source_country"`
	DestinationCountry  string `json:"destination_country"`
	SourceCurrency      string `json:"source_currency"`
	DestinationCurrency string `json:"destination_currency"`
}

// JobStatus is the newest live run of one job and its last successful run.
type JobStatus struct {
	JobKey         string
	LastRunID      string
	LastRunStatus  string
	LastStartedAt  time.Time
	LastFinishedAt *time.Time
	LastSuccessAt  *time.Time // finished_at of the newest run with status 'success'
	// LastDataAt is finished_at of the newest run that stored data: status 'success' or 'partial'.
	// A partial run stored the data of every source that worked.
	LastDataAt *time.Time
	// IssuesRunID is the newest finished run (not 'running') when it is 'partial' or 'failed';
	// its errors become the job's issues. nil when that run is 'success': its errors are
	// expected rejections (amount limits, disabled methods), not sources that did not report.
	IssuesRunID *string
}

// JobIssue is one error of a job's newest finished run: a source that did not report all its data.
type JobIssue struct {
	RunID    string
	Provider string // providers.display_name, else the slug, else ""
	Message  string // ingestion_errors.safe_message: no secrets, no raw payloads
}

func (s *Store) ListProviders(ctx context.Context) ([]Provider, error) {
	rows, err := s.pool.Query(ctx,
		`SELECT slug, display_name, source_type, enabled FROM providers ORDER BY slug`)
	if err != nil {
		return nil, err
	}
	return pgx.CollectRows(rows, func(r pgx.CollectableRow) (Provider, error) {
		var p Provider
		err := r.Scan(&p.Slug, &p.DisplayName, &p.SourceType, &p.Enabled)
		return p, err
	})
}

func (s *Store) ListCorridors(ctx context.Context) ([]Corridor, error) {
	rows, err := s.pool.Query(ctx,
		`SELECT code, source_country, destination_country, source_currency, destination_currency
		   FROM corridors ORDER BY code`)
	if err != nil {
		return nil, err
	}
	return pgx.CollectRows(rows, func(r pgx.CollectableRow) (Corridor, error) {
		var c Corridor
		err := r.Scan(&c.Code, &c.SourceCountry, &c.DestinationCountry, &c.SourceCurrency, &c.DestinationCurrency)
		return c, err
	})
}

// DataStatus returns one row per job that has at least one live run.
func (s *Store) DataStatus(ctx context.Context) ([]JobStatus, error) {
	rows, err := s.pool.Query(ctx, `
		SELECT j.job_key, last.id::text, last.status, last.started_at, last.finished_at,
		       (SELECT max(ok.finished_at) FROM ingestion_runs ok
		         WHERE ok.job_key = j.job_key AND ok.data_origin = 'live' AND ok.status = 'success'),
		       (SELECT max(d.finished_at) FROM ingestion_runs d
		         WHERE d.job_key = j.job_key AND d.data_origin = 'live' AND d.status IN ('success','partial')),
		       (SELECT CASE WHEN f.status = 'success' THEN NULL ELSE f.id::text END FROM ingestion_runs f
		         WHERE f.job_key = j.job_key AND f.data_origin = 'live' AND f.status <> 'running'
		         ORDER BY f.started_at DESC LIMIT 1)
		  FROM (SELECT DISTINCT job_key FROM ingestion_runs WHERE data_origin = 'live') j
		 CROSS JOIN LATERAL (
		       SELECT id, status, started_at, finished_at FROM ingestion_runs r
		        WHERE r.job_key = j.job_key AND r.data_origin = 'live'
		        ORDER BY r.started_at DESC LIMIT 1) last
		 ORDER BY j.job_key`)
	if err != nil {
		return nil, err
	}
	return pgx.CollectRows(rows, func(r pgx.CollectableRow) (JobStatus, error) {
		var j JobStatus
		err := r.Scan(&j.JobKey, &j.LastRunID, &j.LastRunStatus, &j.LastStartedAt, &j.LastFinishedAt, &j.LastSuccessAt,
			&j.LastDataAt, &j.IssuesRunID)
		return j, err
	})
}

// RunIssues returns the errors of the given runs, at most 200, oldest first in each run.
// Needs SELECT on ingestion_errors and providers.
func (s *Store) RunIssues(ctx context.Context, runIDs []string) ([]JobIssue, error) {
	if len(runIDs) == 0 {
		return nil, nil
	}
	rows, err := s.pool.Query(ctx, `
		SELECT e.run_id::text, COALESCE(p.display_name, e.provider_slug, ''), e.safe_message
		  FROM ingestion_errors e LEFT JOIN providers p ON p.slug = e.provider_slug
		 WHERE e.run_id = ANY($1::uuid[])
		 ORDER BY e.run_id, e.id
		 LIMIT 200`, runIDs)
	if err != nil {
		return nil, err
	}
	return pgx.CollectRows(rows, func(r pgx.CollectableRow) (JobIssue, error) {
		var i JobIssue
		err := r.Scan(&i.RunID, &i.Provider, &i.Message)
		return i, err
	})
}

// ConfigurePool sets safe session settings on every connection:
// read-only transactions (the database refuses writes) and a 5 s statement timeout.
func ConfigurePool(cfg *pgxpool.Config) {
	cfg.MaxConns = 5
	if cfg.ConnConfig.RuntimeParams == nil {
		cfg.ConnConfig.RuntimeParams = map[string]string{}
	}
	cfg.ConnConfig.RuntimeParams["default_transaction_read_only"] = "on"
	cfg.ConnConfig.RuntimeParams["statement_timeout"] = "5000"
	cfg.ConnConfig.RuntimeParams["application_name"] = "reminx-api"
}
