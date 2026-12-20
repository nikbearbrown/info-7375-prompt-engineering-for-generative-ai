package store

import (
	"context"
	"time"

	"github.com/jackc/pgx/v5"
)

// HistoryCursor is the sort key of the last quote on a history page.
type HistoryCursor struct {
	ObservedAt time.Time `json:"t"`
	ID         int64     `json:"i"`
}

// HistoryFilter selects stored quotes in a time range. Empty strings mean "no filter".
type HistoryFilter struct {
	Corridor string // required
	Amount   string // required, decimal text
	Basis    string
	Provider string
	Variant  string
	PayIn    string
	PayOut   string
	From     time.Time // inclusive
	To       time.Time // exclusive
	After    *HistoryCursor
	Limit    int
}

// QuoteHistory returns live quotes in [From, To), newest first.
func (s *Store) QuoteHistory(ctx context.Context, f HistoryFilter) ([]Quote, error) {
	cid, err := s.corridorID(ctx, f.Corridor)
	if err != nil {
		return nil, err
	}
	var at *time.Time
	var id *int64
	if f.After != nil {
		at, id = &f.After.ObservedAt, &f.After.ID
	}
	rows, err := s.pool.Query(ctx, `
		SELECT `+quoteColumns+`
		  FROM quote_observations q
		  JOIN providers p ON p.id = q.provider_id
		  JOIN corridors c ON c.id = q.corridor_id
		 WHERE q.provider_id IN (SELECT id FROM providers WHERE $1::text IS NULL OR slug = $1)
		   AND q.corridor_id = $2
		   AND q.requested_amount = $3::numeric
		   AND q.observed_at >= $4 AND q.observed_at < $5
		   AND q.data_origin = 'live'
		   AND ($6::text IS NULL OR q.amount_basis = $6)
		   AND ($7::text IS NULL OR q.variant_key = $7)
		   AND ($8::text IS NULL OR q.pay_in_code = $8)
		   AND ($9::text IS NULL OR q.pay_out_code = $9)
		   AND ($10::timestamptz IS NULL OR (q.observed_at, q.id) < ($10, $11::bigint))
		 ORDER BY q.observed_at DESC, q.id DESC
		 LIMIT $12`,
		nilIfEmpty(f.Provider), cid, f.Amount, f.From, f.To,
		nilIfEmpty(f.Basis), nilIfEmpty(f.Variant), nilIfEmpty(f.PayIn), nilIfEmpty(f.PayOut),
		at, id, f.Limit)
	if err != nil {
		return nil, err
	}
	return pgx.CollectRows(rows, scanQuote)
}
