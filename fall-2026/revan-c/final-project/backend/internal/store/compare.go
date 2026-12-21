package store

import (
	"context"
	"errors"
	"time"

	"github.com/jackc/pgx/v5"
)

// CompareFilter selects the candidate quotes for one comparison (M4).
// Empty slices and strings mean "no filter".
type CompareFilter struct {
	Corridor         string // required
	Amount           string // required, decimal text
	Provider         string
	PayInCategories  []string
	PayOutCategories []string
	Since            time.Time // only quotes observed at or after Since
	Limit            int       // the caller asks for one more than its maximum
}

// CompareQuotes returns the newest live quote per (provider, variant) for one
// corridor and one amount, sorted by provider slug and variant. Stale and
// low-quality quotes are returned too: the engine decides and explains.
func (s *Store) CompareQuotes(ctx context.Context, f CompareFilter) ([]Quote, error) {
	cid, err := s.corridorID(ctx, f.Corridor)
	if err != nil {
		return nil, err
	}
	// The inner query uses quote_observations_latest_idx
	// (provider_id, corridor_id, requested_amount, variant_key, observed_at DESC).
	rows, err := s.pool.Query(ctx, `
		WITH latest AS (
			SELECT DISTINCT ON (q.provider_id, q.variant_key) q.*
			  FROM quote_observations q
			 WHERE q.provider_id IN (SELECT id FROM providers WHERE $4::text IS NULL OR slug = $4)
			   AND q.corridor_id = $1
			   AND q.requested_amount = $2::numeric
			   AND q.observed_at >= $3
			   AND q.data_origin = 'live'
			   AND (cardinality($5::text[]) = 0 OR q.pay_in_category = ANY ($5::text[]))
			   AND (cardinality($6::text[]) = 0 OR q.pay_out_category = ANY ($6::text[]))
			 ORDER BY q.provider_id, q.variant_key, q.observed_at DESC, q.id DESC
		)
		SELECT `+quoteColumns+`
		  FROM latest q
		  JOIN providers p ON p.id = q.provider_id
		  JOIN corridors c ON c.id = q.corridor_id
		 ORDER BY p.slug, q.variant_key
		 LIMIT $7`,
		cid, f.Amount, f.Since, nilIfEmpty(f.Provider), emptyIfNil(f.PayInCategories), emptyIfNil(f.PayOutCategories), f.Limit)
	if err != nil {
		return nil, err
	}
	return pgx.CollectRows(rows, scanQuote)
}

// FXRate is one stored reference FX rate: Quote units per 1 Base unit.
type FXRate struct {
	ID                int64
	Source            string // provider slug
	Base              string
	Quote             string
	Rate              string
	IsFallback        bool
	ProviderTimestamp *time.Time
	ObservedAt        time.Time
	RunID             string
}

// LatestReference returns the reference rate for base → quote that the
// comparison uses: among the live rows observed within window of the newest
// row, a primary rate is preferred over a fallback rate, then the newest.
// It returns nil (and no error) when no live rate exists.
func (s *Store) LatestReference(ctx context.Context, base, quote string, window time.Duration) (*FXRate, error) {
	var r FXRate
	err := s.pool.QueryRow(ctx, `
		WITH pair AS (
			SELECT x.* FROM fx_reference_rates x
			 WHERE x.data_origin = 'live' AND x.base_currency = $1 AND x.quote_currency = $2
		)
		SELECT x.id, p.slug, x.base_currency, x.quote_currency, x.rate::text, x.is_fallback,
		       x.provider_timestamp, x.observed_at, x.run_id::text
		  FROM pair x
		  JOIN providers p ON p.id = x.provider_id
		 WHERE x.observed_at >= (SELECT max(observed_at) FROM pair) - $3::bigint * interval '1 second'
		 ORDER BY x.is_fallback, x.observed_at DESC, x.id DESC
		 LIMIT 1`,
		base, quote, int64(window/time.Second)).Scan(
		&r.ID, &r.Source, &r.Base, &r.Quote, &r.Rate, &r.IsFallback,
		&r.ProviderTimestamp, &r.ObservedAt, &r.RunID)
	if errors.Is(err, pgx.ErrNoRows) {
		return nil, nil
	}
	if err != nil {
		return nil, err
	}
	return &r, nil
}

func emptyIfNil(s []string) []string {
	if s == nil {
		return []string{}
	}
	return s
}
