package httpapi

import (
	"context"
	"encoding/json"
	"fmt"
	"net/http"
	"net/url"
	"testing"
	"time"

	"github.com/jackc/pgx/v5/pgxpool"
)

// seedQuote is one row for quote_observations. Zero values get defaults.
type seedQuote struct {
	provider, corridor, amount, variant string
	payIn, payOut, basis, origin        string
	recipient                           string
	observed                            time.Time
}

// seeder inserts runs and quotes into a test database.
type seeder struct {
	t    *testing.T
	pool *pgxpool.Pool
	n    int
}

func (s *seeder) quote(q seedQuote) {
	s.t.Helper()
	ctx := context.Background()
	s.n++
	if q.payIn == "" {
		q.payIn = "BANK_TRANSFER"
	}
	if q.payOut == "" {
		q.payOut = "BANK_TRANSFER"
	}
	if q.basis == "" {
		q.basis = "sender_total"
	}
	if q.origin == "" {
		q.origin = "live"
	}
	if q.recipient == "" {
		q.recipient = "1"
	}
	runID := fmt.Sprintf("00000000-0000-0000-0000-%012d", s.n)
	if _, err := s.pool.Exec(ctx, `INSERT INTO ingestion_runs (id, job_key, data_origin, status, started_at, finished_at, code_version)
		VALUES ($1, 'test', $2, 'success', $3, $3, 'test')`, runID, q.origin, q.observed); err != nil {
		s.t.Fatal(err)
	}
	if _, err := s.pool.Exec(ctx, `
		INSERT INTO quote_observations (run_id, provider_id, corridor_id, data_origin, source_endpoint, request_key, variant_key,
		  requested_amount, amount_basis, send_currency, receive_currency, sender_total, recipient_amount, rate,
		  fee_inclusion, pay_in_code, pay_in_category, pay_out_code, pay_out_category,
		  quote_type, observed_at, source_ref, parser_version, quality_status)
		SELECT $1, p.id, c.id, $2, 'test_endpoint', $3, $4,
		  $5::numeric, $6, c.source_currency, c.destination_currency, $5::numeric, $7::numeric, NULL,
		  'unknown', $8, 'bank', $9, 'bank',
		  'indicative', $10, 'test-ref', 'test-1', 'ok'
		  FROM providers p, corridors c WHERE p.slug = $11 AND c.code = $12`,
		runID, q.origin, q.provider+":"+q.amount, q.variant, q.amount, q.basis, q.recipient,
		q.payIn, q.payOut, q.observed, q.provider, q.corridor); err != nil {
		s.t.Fatal(err)
	}
}

func getQuotes(t *testing.T, h http.Handler, params url.Values) (int, quotePage, []byte) {
	t.Helper()
	rec := do(t, h, "GET", "/v1/quotes?"+params.Encode(), nil)
	var page quotePage
	if rec.Code == 200 {
		page = decode[quotePage](t, rec.Body.Bytes())
	}
	return rec.Code, page, rec.Body.Bytes()
}

func TestLatestQuotes(t *testing.T) {
	pool, h := realAPI(t)
	s := &seeder{t: t, pool: pool}
	hour := func(h int) time.Time { return fixedNow.Add(time.Duration(h) * time.Hour) }

	// Wise US-IN 100, variant A: two live rows. The newest live row wins.
	s.quote(seedQuote{provider: "wise", corridor: "US-IN", amount: "100", variant: "A", recipient: "8000.5", observed: hour(-2)})
	s.quote(seedQuote{provider: "wise", corridor: "US-IN", amount: "100", variant: "A", recipient: "8100.25", observed: hour(-1)})
	// A newer fixture row must not count.
	s.quote(seedQuote{provider: "wise", corridor: "US-IN", amount: "100", variant: "A", recipient: "9999", observed: hour(0), origin: "fixture"})
	// Variant B: 3 hours old, so stale.
	s.quote(seedQuote{provider: "wise", corridor: "US-IN", amount: "100", variant: "B", payIn: "CARD", observed: hour(-3)})
	// Older than 7 days: not a latest quote.
	s.quote(seedQuote{provider: "wise", corridor: "US-IN", amount: "100", variant: "OLD", observed: hour(-24 * 8)})
	// Other amount, other provider, other corridor.
	s.quote(seedQuote{provider: "wise", corridor: "US-IN", amount: "1000", variant: "A", observed: hour(-1)})
	s.quote(seedQuote{provider: "western_union", corridor: "US-IN", amount: "100", variant: "W", basis: "send_principal", observed: hour(-1)})
	s.quote(seedQuote{provider: "wise", corridor: "US-MX", amount: "100", variant: "A", observed: hour(-1)})

	code, page, body := getQuotes(t, h, url.Values{"corridor": {"US-IN"}})
	if code != 200 {
		t.Fatalf("%d %s", code, body)
	}
	got := []string{}
	for _, q := range page.Data {
		got = append(got, q.Provider+"/"+q.RequestedAmount+"/"+q.Variant)
	}
	want := []string{
		"western_union/100.00000000/W",
		"wise/100.00000000/A",
		"wise/100.00000000/B",
		"wise/1000.00000000/A",
	}
	if fmt.Sprint(got) != fmt.Sprint(want) {
		t.Fatalf("rows:\n got %v\nwant %v", got, want)
	}
	if page.NextCursor != nil {
		t.Fatal("one page only: next_cursor must be null")
	}

	a := page.Data[1]
	if a.RecipientAmount != "8100.25000000" || a.Stale || a.Corridor != "US-IN" || a.SendCurrency != "USD" || a.ReceiveCurrency != "INR" {
		t.Errorf("variant A: %+v", a)
	}
	if !page.Data[2].Stale {
		t.Error("variant B (3 hours old) must be stale")
	}

	// Money is a JSON string; unknown values are null, not 0.
	var raw struct {
		Data []map[string]json.RawMessage `json:"data"`
	}
	_ = json.Unmarshal(body, &raw)
	if string(raw.Data[1]["recipient_amount"]) != `"8100.25000000"` || string(raw.Data[1]["rate"]) != "null" {
		t.Errorf("decimal format: recipient_amount=%s rate=%s", raw.Data[1]["recipient_amount"], raw.Data[1]["rate"])
	}

	filters := []struct {
		params url.Values
		want   int
	}{
		{url.Values{"corridor": {"us-in"}, "amount": {"1000"}}, 1},
		{url.Values{"corridor": {"US-IN"}, "amount": {"100.00"}}, 3},
		{url.Values{"corridor": {"US-IN"}, "provider": {"western_union"}}, 1},
		{url.Values{"corridor": {"US-IN"}, "basis": {"send_principal"}}, 1},
		{url.Values{"corridor": {"US-IN"}, "pay_in": {"card"}}, 1},
		{url.Values{"corridor": {"US-IN"}, "pay_out": {"CASH"}}, 0},
		{url.Values{"corridor": {"US-BR"}}, 0},
	}
	for _, f := range filters {
		code, page, body := getQuotes(t, h, f.params)
		if code != 200 || len(page.Data) != f.want {
			t.Errorf("%v: got %d rows (status %d) %s, want %d", f.params, len(page.Data), code, body, f.want)
		}
	}
}

func TestLatestQuotesPagination(t *testing.T) {
	pool, h := realAPI(t)
	s := &seeder{t: t, pool: pool}
	for _, v := range []string{"A", "B", "C", "D", "E"} {
		s.quote(seedQuote{provider: "wise", corridor: "US-IN", amount: "100", variant: v, observed: fixedNow.Add(-time.Hour)})
	}

	seen := []string{}
	params := url.Values{"corridor": {"US-IN"}, "limit": {"2"}}
	for pages := 0; ; pages++ {
		if pages > 5 {
			t.Fatal("too many pages")
		}
		code, page, body := getQuotes(t, h, params)
		if code != 200 {
			t.Fatalf("%d %s", code, body)
		}
		for _, q := range page.Data {
			seen = append(seen, q.Variant)
		}
		if page.NextCursor == nil {
			break
		}
		params.Set("cursor", *page.NextCursor)
	}
	if fmt.Sprint(seen) != "[A B C D E]" {
		t.Fatalf("pages gave %v", seen)
	}
}

func TestLatestQuotesValidation(t *testing.T) {
	_, h := realAPI(t)
	cases := []struct {
		query string
		code  int
		err   string
	}{
		{"", 400, "invalid_parameter"},
		{"corridor=USIN", 400, "invalid_parameter"},
		{"corridor=US-IN&corridoor=x", 400, "invalid_parameter"},
		{"corridor=US-IN&corridor=US-MX", 400, "invalid_parameter"},
		{"corridor=US-IN&limit=0", 400, "invalid_parameter"},
		{"corridor=US-IN&limit=201", 400, "invalid_parameter"},
		{"corridor=US-IN&amount=-5", 400, "invalid_parameter"},
		{"corridor=US-IN&amount=0.00", 400, "invalid_parameter"},
		{"corridor=US-IN&basis=gross", 400, "invalid_parameter"},
		{"corridor=US-IN&provider=Wise;DROP", 400, "invalid_parameter"},
		{"corridor=US-IN&cursor=not-a-cursor", 400, "invalid_parameter"},
		{"corridor=US-ZZ", 404, "unknown_corridor"},
	}
	for _, c := range cases {
		rec := do(t, h, "GET", "/v1/quotes?"+c.query, nil)
		if rec.Code != c.code || decodeError(t, rec).Code != c.err {
			t.Errorf("%q: got %d %s, want %d %s", c.query, rec.Code, rec.Body.String(), c.code, c.err)
		}
	}
	if rec := do(t, h, "GET", "/v1/quotes?corridor=US-IN&limit=200", nil); rec.Code != 200 {
		t.Errorf("limit=200 must be allowed: %d", rec.Code)
	}
}
