package store

import (
	"context"
	"errors"
	"fmt"
	"testing"
	"time"

	"github.com/jackc/pgx/v5/pgxpool"

	"github.com/revan1010/reminx/backend/internal/testdb"
)

var t0 = time.Date(2026, 12, 16, 20, 0, 0, 0, time.UTC)

type cmpSeeder struct {
	t    *testing.T
	pool *pgxpool.Pool
	n    int
}

func (s *cmpSeeder) run(origin string, at time.Time) string {
	s.t.Helper()
	s.n++
	id := fmt.Sprintf("00000000-0000-0000-0000-%012d", s.n)
	if _, err := s.pool.Exec(context.Background(), `INSERT INTO ingestion_runs (id, job_key, data_origin, status, started_at, finished_at, code_version)
		VALUES ($1, 'test', $2, 'success', $3, $3, 'test')`, id, origin, at); err != nil {
		s.t.Fatal(err)
	}
	return id
}

type cq struct {
	provider, corridor, amount, variant string
	payInCat, payOutCat, origin         string
	senderTotal                         *string
	recipient                           string
	observed                            time.Time
}

func (s *cmpSeeder) quote(q cq) int64 {
	s.t.Helper()
	if q.payInCat == "" {
		q.payInCat = "bank_account"
	}
	if q.payOutCat == "" {
		q.payOutCat = "bank_deposit"
	}
	if q.origin == "" {
		q.origin = "live"
	}
	runID := s.run(q.origin, q.observed)
	var id int64
	err := s.pool.QueryRow(context.Background(), `
		INSERT INTO quote_observations (run_id, provider_id, corridor_id, data_origin, source_endpoint, request_key, variant_key,
		  requested_amount, amount_basis, send_currency, receive_currency, sender_total, recipient_amount,
		  fee_inclusion, pay_in_code, pay_in_category, pay_out_code, pay_out_category,
		  quote_type, observed_at, source_ref, parser_version, quality_status)
		SELECT $1, p.id, c.id, $2, 'test_endpoint', $3, $4,
		  $5::numeric, 'sender_total', c.source_currency, c.destination_currency, $6::numeric, $7::numeric,
		  'unknown', 'X', $8, 'Y', $9,
		  'indicative', $10, 'test-ref', 'test-1', 'ok'
		  FROM providers p, corridors c WHERE p.slug = $11 AND c.code = $12
		RETURNING id`,
		runID, q.origin, q.provider+":"+q.amount, q.variant, q.amount, q.senderTotal, q.recipient,
		q.payInCat, q.payOutCat, q.observed, q.provider, q.corridor).Scan(&id)
	if err != nil {
		s.t.Fatal(err)
	}
	return id
}

func (s *cmpSeeder) rate(source, quote, rate, origin string, fallback bool, at time.Time) int64 {
	s.t.Helper()
	runID := s.run(origin, at)
	var id int64
	err := s.pool.QueryRow(context.Background(), `
		INSERT INTO fx_reference_rates (run_id, provider_id, data_origin, base_currency, quote_currency, rate, is_fallback,
		  provider_timestamp, observed_at, source_ref, parser_version)
		SELECT $1, p.id, $2, 'USD', $3, $4::numeric, $5, $6, $6, 'test-ref', 'test-1'
		  FROM providers p WHERE p.slug = $7
		RETURNING id`, runID, origin, quote, rate, fallback, at, source).Scan(&id)
	if err != nil {
		s.t.Fatal(err)
	}
	return id
}

func s(v string) *string { return &v }

func ids(qs []Quote) []int64 {
	out := []int64{}
	for _, q := range qs {
		out = append(out, q.ID)
	}
	return out
}

func TestCompareQuotes(t *testing.T) {
	ctx := context.Background()
	pool := testdb.New(t)
	st := New(pool)
	sd := &cmpSeeder{t: t, pool: pool}

	_ = sd.quote(cq{provider: "wise", corridor: "US-IN", amount: "100", variant: "w:bank", senderTotal: s("100"), recipient: "9000", observed: t0.Add(-2 * time.Hour)}) // older, replaced
	wiseBank := sd.quote(cq{provider: "wise", corridor: "US-IN", amount: "100", variant: "w:bank", senderTotal: s("100"), recipient: "9010", observed: t0})
	wiseCard := sd.quote(cq{provider: "wise", corridor: "US-IN", amount: "100", variant: "w:card", payInCat: "debit_card", senderTotal: s("100"), recipient: "8980", observed: t0})
	wuCash := sd.quote(cq{provider: "western_union", corridor: "US-IN", amount: "100", variant: "wu:cash", payOutCat: "cash_pickup", senderTotal: nil, recipient: "9080", observed: t0})
	_ = sd.quote(cq{provider: "wise", corridor: "US-IN", amount: "500", variant: "w:bank", senderTotal: s("500"), recipient: "45000", observed: t0})                        // other amount
	_ = sd.quote(cq{provider: "wise", corridor: "US-MX", amount: "100", variant: "w:bank", senderTotal: s("100"), recipient: "1700", observed: t0})                         // other corridor
	_ = sd.quote(cq{provider: "wise", corridor: "US-IN", amount: "100", variant: "w:fx", origin: "fixture", senderTotal: s("100"), recipient: "1", observed: t0})           // fixture
	_ = sd.quote(cq{provider: "wise", corridor: "US-IN", amount: "100", variant: "w:old", senderTotal: s("100"), recipient: "8000", observed: t0.Add(-8 * 24 * time.Hour)}) // before Since

	base := CompareFilter{Corridor: "US-IN", Amount: "100.00", Since: t0.Add(-7 * 24 * time.Hour), Limit: 100}

	t.Run("latest per provider and variant", func(t *testing.T) {
		got, err := st.CompareQuotes(ctx, base)
		if err != nil {
			t.Fatal(err)
		}
		// Sorted by provider slug ("western_union" < "wise"), then variant.
		want := []int64{wuCash, wiseBank, wiseCard}
		if fmt.Sprint(ids(got)) != fmt.Sprint(want) {
			t.Fatalf("ids %v, want %v", ids(got), want)
		}
		if got[0].SenderTotal != nil {
			t.Errorf("unknown sender total must stay nil, got %v", *got[0].SenderTotal)
		}
		if got[1].RecipientAmount != "9010.00000000" || got[1].SenderTotal == nil || *got[1].SenderTotal != "100.00000000" {
			t.Errorf("wise bank: %+v", got[1])
		}
	})

	t.Run("filters", func(t *testing.T) {
		f := base
		f.Provider = "wise"
		f.PayInCategories = []string{"debit_card"}
		got, err := st.CompareQuotes(ctx, f)
		if err != nil || fmt.Sprint(ids(got)) != fmt.Sprint([]int64{wiseCard}) {
			t.Fatalf("got %v, %v", ids(got), err)
		}
		f = base
		f.PayOutCategories = []string{"cash_pickup", "wallet"}
		got, err = st.CompareQuotes(ctx, f)
		if err != nil || fmt.Sprint(ids(got)) != fmt.Sprint([]int64{wuCash}) {
			t.Fatalf("got %v, %v", ids(got), err)
		}
	})

	t.Run("limit", func(t *testing.T) {
		f := base
		f.Limit = 2
		got, err := st.CompareQuotes(ctx, f)
		if err != nil || len(got) != 2 {
			t.Fatalf("got %d rows, %v", len(got), err)
		}
	})

	t.Run("no match and unknown corridor", func(t *testing.T) {
		f := base
		f.Amount = "42"
		got, err := st.CompareQuotes(ctx, f)
		if err != nil || len(got) != 0 {
			t.Fatalf("got %v, %v", ids(got), err)
		}
		f = base
		f.Corridor = "XX-YY"
		if _, err := st.CompareQuotes(ctx, f); !errors.Is(err, ErrUnknownCorridor) {
			t.Fatalf("want ErrUnknownCorridor, got %v", err)
		}
	})
}

func TestLatestReference(t *testing.T) {
	ctx := context.Background()
	pool := testdb.New(t)
	st := New(pool)
	sd := &cmpSeeder{t: t, pool: pool}
	window := 2 * time.Hour

	t.Run("none", func(t *testing.T) {
		r, err := st.LatestReference(ctx, "USD", "INR", window)
		if err != nil || r != nil {
			t.Fatalf("got %+v, %v", r, err)
		}
	})

	_ = sd.rate("exchangerate_fun", "INR", "91", "live", false, t0.Add(-5*time.Hour)) // old primary
	_ = sd.rate("open_er_api", "INR", "92", "live", true, t0.Add(-5*time.Minute))     // newest, fallback
	_ = sd.rate("exchangerate_fun", "INR", "99", "fixture", false, t0)                // fixture: ignored
	_ = sd.rate("exchangerate_fun", "MXN", "17", "live", false, t0)                   // other pair

	t.Run("only an old primary: newest fallback is used", func(t *testing.T) {
		r, err := st.LatestReference(ctx, "USD", "INR", window)
		if err != nil || r == nil {
			t.Fatalf("got %+v, %v", r, err)
		}
		if r.Source != "open_er_api" || !r.IsFallback || r.Rate != "92.000000000000" || r.Base != "USD" || r.Quote != "INR" {
			t.Errorf("got %+v", r)
		}
	})

	primary := sd.rate("exchangerate_fun", "INR", "92.2665", "live", false, t0.Add(-30*time.Minute))

	t.Run("a primary in the window is preferred to a newer fallback", func(t *testing.T) {
		r, err := st.LatestReference(ctx, "USD", "INR", window)
		if err != nil || r == nil {
			t.Fatalf("got %+v, %v", r, err)
		}
		if r.ID != primary || r.IsFallback || r.Rate != "92.266500000000" || !r.ObservedAt.Equal(t0.Add(-30*time.Minute)) || r.RunID == "" {
			t.Errorf("got %+v", r)
		}
	})
}
