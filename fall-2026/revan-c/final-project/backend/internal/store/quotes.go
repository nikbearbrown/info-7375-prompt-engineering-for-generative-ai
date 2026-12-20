package store

import (
	"context"
	"errors"
	"time"

	"github.com/jackc/pgx/v5"
)

// ErrUnknownCorridor means the corridor code is not in the corridors table.
var ErrUnknownCorridor = errors.New("unknown corridor")

// Quote is one stored remittance quote. Money and rates are decimal strings,
// exactly as PostgreSQL stores them. nil means unknown.
type Quote struct {
	ID                 int64
	ProviderSlug       string
	ProviderName       string
	CorridorCode       string
	VariantKey         string
	RequestedAmount    string
	AmountBasis        string
	SendCurrency       string
	ReceiveCurrency    string
	SenderTotal        *string
	Principal          *string
	RecipientAmount    string
	Rate               *string
	FeeAmount          *string
	FeeCurrency        *string
	FeeProvider        *string
	FeePayIn           *string
	FeeDiscount        *string
	FeeInclusion       string
	PayInCode          string
	PayInCategory      string
	PayOutCode         string
	PayOutCategory     string
	PayoutService      *string
	DeliveryMinMinutes *int32
	DeliveryMaxMinutes *int32
	SpeedLabel         *string
	QuoteType          string
	ObservedAt         time.Time
	ProviderCreatedAt  *time.Time
	ExpiresAt          *time.Time
	SourceEndpoint     string
	SourceRef          string
	ParserVersion      string
	QualityStatus      string
	RunID              string
}

// QuoteCursor is the sort key of the last quote on a page.
type QuoteCursor struct {
	Provider string `json:"p"`
	Amount   string `json:"a"`
	Variant  string `json:"v"`
}

// LatestFilter selects the latest quotes. Empty strings mean "no filter".
type LatestFilter struct {
	Corridor string // required
	Amount   string // decimal text
	Basis    string
	Provider string
	PayIn    string
	PayOut   string
	Since    time.Time // only quotes observed at or after Since
	After    *QuoteCursor
	Limit    int
}

// quoteColumns is shared by the latest and history queries. Alias q = quote_observations.
const quoteColumns = `
	p.slug, p.display_name, c.code, q.variant_key,
	q.requested_amount::text, q.amount_basis, q.send_currency, q.receive_currency,
	q.sender_total::text, q.principal::text, q.recipient_amount::text, q.rate::text,
	q.fee_amount::text, q.fee_currency, q.fee_provider::text, q.fee_pay_in::text, q.fee_discount::text, q.fee_inclusion,
	q.pay_in_code, q.pay_in_category, q.pay_out_code, q.pay_out_category, q.payout_service,
	q.delivery_min_minutes, q.delivery_max_minutes, q.speed_label,
	q.quote_type, q.observed_at, q.provider_created_at, q.expires_at,
	q.source_endpoint, q.source_ref, q.parser_version, q.quality_status, q.run_id::text, q.id`

func scanQuote(r pgx.CollectableRow) (Quote, error) {
	var q Quote
	err := r.Scan(
		&q.ProviderSlug, &q.ProviderName, &q.CorridorCode, &q.VariantKey,
		&q.RequestedAmount, &q.AmountBasis, &q.SendCurrency, &q.ReceiveCurrency,
		&q.SenderTotal, &q.Principal, &q.RecipientAmount, &q.Rate,
		&q.FeeAmount, &q.FeeCurrency, &q.FeeProvider, &q.FeePayIn, &q.FeeDiscount, &q.FeeInclusion,
		&q.PayInCode, &q.PayInCategory, &q.PayOutCode, &q.PayOutCategory, &q.PayoutService,
		&q.DeliveryMinMinutes, &q.DeliveryMaxMinutes, &q.SpeedLabel,
		&q.QuoteType, &q.ObservedAt, &q.ProviderCreatedAt, &q.ExpiresAt,
		&q.SourceEndpoint, &q.SourceRef, &q.ParserVersion, &q.QualityStatus, &q.RunID, &q.ID,
	)
	return q, err
}

// corridorID returns the id of a corridor code, or ErrUnknownCorridor.
func (s *Store) corridorID(ctx context.Context, code string) (int64, error) {
	var id int64
	err := s.pool.QueryRow(ctx, `SELECT id FROM corridors WHERE code = $1`, code).Scan(&id)
	if errors.Is(err, pgx.ErrNoRows) {
		return 0, ErrUnknownCorridor
	}
	return id, err
}

// LatestQuotes returns the newest live quote per (provider, amount, variant)
// in one corridor, sorted by provider slug, amount, variant. It returns at
// most f.Limit rows; the caller asks for one more to know if there is a next page.
func (s *Store) LatestQuotes(ctx context.Context, f LatestFilter) ([]Quote, error) {
	cid, err := s.corridorID(ctx, f.Corridor)
	if err != nil {
		return nil, err
	}
	var ap, aa, av *string
	if f.After != nil {
		ap, aa, av = &f.After.Provider, &f.After.Amount, &f.After.Variant
	}
	// The inner query uses quote_observations_latest_idx
	// (provider_id, corridor_id, requested_amount, variant_key, observed_at DESC).
	rows, err := s.pool.Query(ctx, `
		WITH latest AS (
			SELECT DISTINCT ON (q.provider_id, q.requested_amount, q.variant_key) q.*
			  FROM quote_observations q
			 WHERE q.provider_id IN (SELECT id FROM providers WHERE $7::text IS NULL OR slug = $7)
			   AND q.corridor_id = $1
			   AND q.observed_at >= $2
			   AND q.data_origin = 'live'
			   AND ($3::numeric IS NULL OR q.requested_amount = $3::numeric)
			   AND ($4::text IS NULL OR q.amount_basis = $4)
			   AND ($5::text IS NULL OR q.pay_in_code = $5)
			   AND ($6::text IS NULL OR q.pay_out_code = $6)
			 ORDER BY q.provider_id, q.requested_amount, q.variant_key, q.observed_at DESC, q.id DESC
		)
		SELECT `+quoteColumns+`
		  FROM latest q
		  JOIN providers p ON p.id = q.provider_id
		  JOIN corridors c ON c.id = q.corridor_id
		 WHERE ($8::text IS NULL OR (p.slug, q.requested_amount, q.variant_key) > ($8, $9::numeric, $10))
		 ORDER BY p.slug, q.requested_amount, q.variant_key
		 LIMIT $11`,
		cid, f.Since, nilIfEmpty(f.Amount), nilIfEmpty(f.Basis), nilIfEmpty(f.PayIn), nilIfEmpty(f.PayOut),
		nilIfEmpty(f.Provider), ap, aa, av, f.Limit)
	if err != nil {
		return nil, err
	}
	return pgx.CollectRows(rows, scanQuote)
}

func nilIfEmpty(s string) *string {
	if s == "" {
		return nil
	}
	return &s
}
