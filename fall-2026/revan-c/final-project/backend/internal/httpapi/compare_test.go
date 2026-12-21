package httpapi

import (
	"context"
	"errors"
	"fmt"
	"net/http"
	"net/http/httptest"
	"strings"
	"testing"
	"time"

	"github.com/jackc/pgx/v5/pgxpool"
)

// cmpRow is one quote for the compare tests. Zero values get defaults.
type cmpRow struct {
	provider, variant, payIn, payOut, quality string
	senderTotal                               *string
	recipient                                 string
	observed                                  time.Time
}

type cmpDB struct {
	t    *testing.T
	pool *pgxpool.Pool
	n    int
}

func (d *cmpDB) run(at time.Time) string {
	d.t.Helper()
	d.n++
	id := fmt.Sprintf("00000000-0000-0000-0000-%012d", 500+d.n)
	if _, err := d.pool.Exec(context.Background(), `INSERT INTO ingestion_runs (id, job_key, data_origin, status, started_at, finished_at, code_version)
		VALUES ($1, 'test', 'live', 'success', $2, $2, 'test')`, id, at); err != nil {
		d.t.Fatal(err)
	}
	return id
}

func (d *cmpDB) quote(q cmpRow) int64 {
	d.t.Helper()
	if q.payIn == "" {
		q.payIn = "bank_account"
	}
	if q.payOut == "" {
		q.payOut = "bank_deposit"
	}
	if q.quality == "" {
		q.quality = "ok"
	}
	if q.observed.IsZero() {
		q.observed = fixedNow.Add(-10 * time.Minute)
	}
	var id int64
	err := d.pool.QueryRow(context.Background(), `
		INSERT INTO quote_observations (run_id, provider_id, corridor_id, data_origin, source_endpoint, request_key, variant_key,
		  requested_amount, amount_basis, send_currency, receive_currency, sender_total, recipient_amount,
		  fee_inclusion, pay_in_code, pay_in_category, pay_out_code, pay_out_category,
		  quote_type, observed_at, source_ref, parser_version, quality_status)
		SELECT $1, p.id, c.id, 'live', 'test_endpoint', 'k', $2,
		  100, 'sender_total', c.source_currency, c.destination_currency, $3::numeric, $4::numeric,
		  'unknown', 'X', $5, 'Y', $6,
		  'indicative', $7, 'test-ref', 'test-1', $8
		  FROM providers p, corridors c WHERE p.slug = $9 AND c.code = 'US-IN'
		RETURNING id`,
		d.run(q.observed), q.variant, q.senderTotal, q.recipient, q.payIn, q.payOut, q.observed, q.quality, q.provider).Scan(&id)
	if err != nil {
		d.t.Fatal(err)
	}
	return id
}

func (d *cmpDB) rate(rate string, at time.Time) int64 {
	d.t.Helper()
	var id int64
	err := d.pool.QueryRow(context.Background(), `
		INSERT INTO fx_reference_rates (run_id, provider_id, data_origin, base_currency, quote_currency, rate, is_fallback,
		  provider_timestamp, observed_at, source_ref, parser_version)
		SELECT $1, p.id, 'live', 'USD', 'INR', $2::numeric, false, $3, $3, 'test-ref', 'test-1'
		  FROM providers p WHERE p.slug = 'exchangerate_fun'
		RETURNING id`, d.run(at), rate, at).Scan(&id)
	if err != nil {
		d.t.Fatal(err)
	}
	return id
}

func postCompare(t *testing.T, h http.Handler, body string) *httptest.ResponseRecorder {
	t.Helper()
	req := httptest.NewRequest("POST", "/v1/compare", strings.NewReader(body))
	req.Header.Set("Content-Type", "application/json")
	rec := httptest.NewRecorder()
	h.ServeHTTP(rec, req)
	return rec
}

func sp(s string) *string { return &s }

func reasons(r compareResponse) map[int64]string {
	m := map[int64]string{}
	for _, e := range r.Excluded {
		m[e.QuoteID] = e.Reason
	}
	return m
}

func TestCompare(t *testing.T) {
	pool, h := realAPI(t)
	d := &cmpDB{t: t, pool: pool}

	wise := d.quote(cmpRow{provider: "wise", variant: "w:dd", senderTotal: sp("100"), recipient: "9079.95"})
	wu := d.quote(cmpRow{provider: "western_union", variant: "wu:upi", senderTotal: sp("101.99"), recipient: "9163"})
	noTotal := d.quote(cmpRow{provider: "western_union", variant: "wu:cash", payOut: "cash_pickup", senderTotal: nil, recipient: "9080"})
	stale := d.quote(cmpRow{provider: "wise", variant: "w:old", senderTotal: sp("100"), recipient: "9000", observed: fixedNow.Add(-3 * time.Hour)})
	unverified := d.quote(cmpRow{provider: "wise", variant: "w:card", payIn: "debit_card", quality: "unverified_arithmetic", senderTotal: sp("100"), recipient: "8984"})

	t.Run("no reference rate yet", func(t *testing.T) {
		rec := postCompare(t, h, `{"corridor":"US-IN","amount":"100"}`)
		if rec.Code != 200 {
			t.Fatalf("%d %s", rec.Code, rec.Body.String())
		}
		resp := decode[compareResponse](t, rec.Body.Bytes())
		if resp.Reference != nil || len(resp.Results) != 0 {
			t.Fatalf("got %+v", resp)
		}
		if reasons(resp)[wise] != "no_reference_rate" || reasons(resp)[wu] != "no_reference_rate" {
			t.Errorf("excluded %+v", resp.Excluded)
		}
	})

	refID := d.rate("92.2665", fixedNow.Add(-5*time.Minute))

	t.Run("ranked results", func(t *testing.T) {
		rec := postCompare(t, h, `{"corridor":"us-in","amount":"100.00"}`)
		if rec.Code != 200 {
			t.Fatalf("%d %s", rec.Code, rec.Body.String())
		}
		resp := decode[compareResponse](t, rec.Body.Bytes())
		if resp.Corridor != "US-IN" || resp.Amount != "100.00" || resp.StaleAfterHours != 2 || resp.ReferenceWindowHours != 2 || len(resp.Notes) == 0 {
			t.Errorf("header fields %+v", resp)
		}
		if resp.Reference == nil || resp.Reference.ID != refID || resp.Reference.Rate != "92.266500000000" || resp.Reference.Source != "exchangerate_fun" || resp.Reference.IsFallback {
			t.Fatalf("reference %+v", resp.Reference)
		}
		if len(resp.Results) != 2 {
			t.Fatalf("results %+v", resp.Results)
		}
		first, second := resp.Results[0], resp.Results[1]
		if first.Rank != 1 || first.QuoteID != wise || first.Quote.ID != wise || first.Quote.Provider != "wise" || first.EffectiveRate != "90.79950000" {
			t.Errorf("first %+v", first)
		}
		if second.Rank != 2 || second.QuoteID != wu || second.EffectiveRate != "89.84214139" || second.Quote.SenderTotal == nil || *second.Quote.SenderTotal != "101.99000000" {
			t.Errorf("second %+v", second)
		}
		if first.Flags == nil || len(first.Flags) != 0 {
			t.Errorf("flags must be an empty list, got %v", first.Flags)
		}
		want := map[int64]string{noTotal: "sender_total_unknown", stale: "stale", unverified: "quality_not_ok"}
		if fmt.Sprint(reasons(resp)) != fmt.Sprint(want) {
			t.Errorf("excluded %v, want %v", reasons(resp), want)
		}
		if !strings.Contains(rec.Body.String(), `"flags":[]`) || !strings.Contains(rec.Body.String(), `"implied_cost_pct":"`) {
			t.Errorf("JSON shape: %s", rec.Body.String())
		}
	})

	t.Run("filters and include_stale", func(t *testing.T) {
		rec := postCompare(t, h, `{"corridor":"US-IN","amount":"100","provider":"WISE","pay_in":["Bank_Account"],"include_stale":true}`)
		resp := decode[compareResponse](t, rec.Body.Bytes())
		if len(resp.Results) != 1 || resp.Results[0].QuoteID != wise {
			t.Fatalf("results %+v", resp.Results)
		}
		// The stale quote is 3 h old; the reference rate is 5 min old, so they are not time-aligned.
		if fmt.Sprint(reasons(resp)) != fmt.Sprint(map[int64]string{stale: "reference_out_of_window"}) {
			t.Errorf("excluded %v", reasons(resp))
		}
	})

	t.Run("no matching quotes", func(t *testing.T) {
		rec := postCompare(t, h, `{"corridor":"US-IN","amount":"42"}`)
		if rec.Code != 200 || !strings.Contains(rec.Body.String(), `"results":[]`) || !strings.Contains(rec.Body.String(), `"excluded":[]`) || !strings.Contains(rec.Body.String(), `"reference":null`) {
			t.Fatalf("%d %s", rec.Code, rec.Body.String())
		}
	})

	t.Run("unknown corridor", func(t *testing.T) {
		rec := postCompare(t, h, `{"corridor":"XX-YY","amount":"100"}`)
		if rec.Code != 404 || decodeError(t, rec).Code != "unknown_corridor" {
			t.Fatalf("%d %s", rec.Code, rec.Body.String())
		}
	})
}

func TestCompareValidation(t *testing.T) {
	h := New(Deps{DB: fakeDB{}, Store: fakeReader{err: errors.New("must not be called")}, Log: quietLog()})

	cases := []struct {
		name, body, contentType, query string
		status                         int
		code                           string
	}{
		{"no content type", `{"corridor":"US-IN","amount":"100"}`, "-", "", 415, "unsupported_media_type"},
		{"text content type", `{"corridor":"US-IN","amount":"100"}`, "text/plain", "", 415, "unsupported_media_type"},
		{"query parameters", `{"corridor":"US-IN","amount":"100"}`, "", "?corridor=US-IN", 400, "invalid_parameter"},
		{"not JSON", `corridor=US-IN`, "", "", 400, "invalid_body"},
		{"empty body", ``, "", "", 400, "invalid_body"},
		{"unknown field", `{"corridor":"US-IN","amount":"100","amout":"5"}`, "", "", 400, "invalid_body"},
		{"two objects", `{"corridor":"US-IN","amount":"100"}{}`, "", "", 400, "invalid_body"},
		{"amount as a number", `{"corridor":"US-IN","amount":100}`, "", "", 400, "invalid_body"},
		{"missing corridor", `{"amount":"100"}`, "", "", 400, "invalid_body"},
		{"bad corridor", `{"corridor":"USIN","amount":"100"}`, "", "", 400, "invalid_body"},
		{"missing amount", `{"corridor":"US-IN"}`, "", "", 400, "invalid_body"},
		{"zero amount", `{"corridor":"US-IN","amount":"0.00"}`, "", "", 400, "invalid_body"},
		{"negative amount", `{"corridor":"US-IN","amount":"-5"}`, "", "", 400, "invalid_body"},
		{"exponent amount", `{"corridor":"US-IN","amount":"1e3"}`, "", "", 400, "invalid_body"},
		{"bad provider", `{"corridor":"US-IN","amount":"100","provider":"wi se"}`, "", "", 400, "invalid_body"},
		{"bad category", `{"corridor":"US-IN","amount":"100","pay_in":["bank-account"]}`, "", "", 400, "invalid_body"},
		{"too many categories", `{"corridor":"US-IN","amount":"100","pay_out":["a","b","c","d","e","f","g","h","i","j","k"]}`, "", "", 400, "invalid_body"},
		{"body too large", `{"corridor":"US-IN","amount":"100","provider":"` + strings.Repeat("a", 5000) + `"}`, "", "", 413, "body_too_large"},
	}
	for _, c := range cases {
		t.Run(c.name, func(t *testing.T) {
			req := httptest.NewRequest("POST", "/v1/compare"+c.query, strings.NewReader(c.body))
			switch c.contentType {
			case "":
				req.Header.Set("Content-Type", "application/json; charset=utf-8")
			case "-":
			default:
				req.Header.Set("Content-Type", c.contentType)
			}
			rec := httptest.NewRecorder()
			h.ServeHTTP(rec, req)
			if rec.Code != c.status || decodeError(t, rec).Code != c.code {
				t.Fatalf("got %d %s", rec.Code, rec.Body.String())
			}
			if strings.Contains(rec.Body.String(), "must not be called") {
				t.Fatal("the store was called for an invalid request")
			}
		})
	}

	t.Run("GET is 405 with Allow: POST", func(t *testing.T) {
		rec := do(t, h, "GET", "/v1/compare", nil)
		if rec.Code != 405 || rec.Header().Get("Allow") != "POST" || decodeError(t, rec).Code != "method_not_allowed" {
			t.Fatalf("%d %q %s", rec.Code, rec.Header().Get("Allow"), rec.Body.String())
		}
	})
}

func TestCompareDatabaseErrors(t *testing.T) {
	for _, c := range []struct {
		err    error
		status int
		code   string
	}{
		{errors.New(`relation "x" does not exist`), 500, "internal_error"},
		{context.DeadlineExceeded, 504, "timeout"},
	} {
		h := New(Deps{DB: fakeDB{}, Store: fakeReader{err: c.err}, Log: quietLog()})
		rec := postCompare(t, h, `{"corridor":"US-IN","amount":"100"}`)
		if rec.Code != c.status || decodeError(t, rec).Code != c.code || strings.Contains(rec.Body.String(), "relation") {
			t.Errorf("%v: %d %s", c.err, rec.Code, rec.Body.String())
		}
	}
}
