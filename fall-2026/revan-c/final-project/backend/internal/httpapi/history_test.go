package httpapi

import (
	"fmt"
	"net/http"
	"net/url"
	"testing"
	"time"
)

func getHistory(t *testing.T, h http.Handler, params url.Values) (int, historyPage, []byte) {
	t.Helper()
	rec := do(t, h, "GET", "/v1/quotes/history?"+params.Encode(), nil)
	var page historyPage
	if rec.Code == 200 {
		page = decode[historyPage](t, rec.Body.Bytes())
	}
	return rec.Code, page, rec.Body.Bytes()
}

func TestQuoteHistory(t *testing.T) {
	pool, h := realAPI(t)
	s := &seeder{t: t, pool: pool}
	ago := func(hours int) time.Time { return fixedNow.Add(-time.Duration(hours) * time.Hour) }

	// Wise US-IN 100 variant A, every hour for 30 hours. Recipient = hours ago.
	for i := 0; i < 30; i++ {
		s.quote(seedQuote{provider: "wise", corridor: "US-IN", amount: "100", variant: "A", recipient: fmt.Sprint(i + 1), observed: ago(i)})
	}
	s.quote(seedQuote{provider: "wise", corridor: "US-IN", amount: "100", variant: "B", observed: ago(1)})
	s.quote(seedQuote{provider: "western_union", corridor: "US-IN", amount: "100", variant: "W", observed: ago(1)})
	s.quote(seedQuote{provider: "wise", corridor: "US-IN", amount: "1000", variant: "A", observed: ago(1)})
	s.quote(seedQuote{provider: "wise", corridor: "US-IN", amount: "100", variant: "A", observed: ago(2), origin: "fixture"})

	// Default range: [now-24h, now).
	code, page, body := getHistory(t, h, url.Values{"corridor": {"US-IN"}, "amount": {"100"}, "variant": {"A"}})
	if code != 200 {
		t.Fatalf("%d %s", code, body)
	}
	if !page.To.Equal(fixedNow) || !page.From.Equal(ago(24)) {
		t.Fatalf("range %s .. %s", page.From, page.To)
	}
	// Rows at ago(1) .. ago(24) are in [now-24h, now); ago(0) == now is excluded (to is exclusive).
	if len(page.Data) != 24 {
		t.Fatalf("want 24 rows, got %d", len(page.Data))
	}
	for i := 1; i < len(page.Data); i++ {
		if !page.Data[i-1].ObservedAt.After(page.Data[i].ObservedAt) {
			t.Fatal("rows are not newest first")
		}
	}
	if page.Data[0].ID == 0 || page.Data[0].Source.RunID == "" {
		t.Error("each quote needs an id and a run id")
	}

	// All variants and providers for amount 100 in the last 3 hours: A at 1h, 2h, 3h + B + W = 5.
	code, page, _ = getHistory(t, h, url.Values{"corridor": {"US-IN"}, "amount": {"100"},
		"from": {ago(3).Format(time.RFC3339)}, "to": {fixedNow.Format(time.RFC3339)}})
	if code != 200 || len(page.Data) != 5 {
		t.Fatalf("3 hours: status %d, %d rows", code, len(page.Data))
	}
	code, page, _ = getHistory(t, h, url.Values{"corridor": {"US-IN"}, "amount": {"100"}, "provider": {"western_union"}})
	if code != 200 || len(page.Data) != 1 || page.Data[0].Provider != "western_union" {
		t.Fatalf("provider filter: %d %+v", code, page.Data)
	}

	// Pagination over 30 hours of variant A: 4 pages of 8, no gaps, no duplicates.
	params := url.Values{"corridor": {"US-IN"}, "amount": {"100"}, "variant": {"A"}, "limit": {"8"},
		"from": {ago(48).Format(time.RFC3339)}, "to": {fixedNow.Add(time.Minute).Format(time.RFC3339)}}
	seen := map[int64]bool{}
	pages := 0
	for {
		pages++
		code, page, body := getHistory(t, h, params)
		if code != 200 || pages > 10 {
			t.Fatalf("page %d: %d %s", pages, code, body)
		}
		for _, q := range page.Data {
			if seen[q.ID] {
				t.Fatalf("duplicate id %d", q.ID)
			}
			seen[q.ID] = true
		}
		if page.NextCursor == nil {
			break
		}
		params.Set("cursor", *page.NextCursor)
	}
	if len(seen) != 30 || pages != 4 {
		t.Fatalf("got %d rows in %d pages, want 30 in 4", len(seen), pages)
	}
}

func TestQuoteHistoryValidation(t *testing.T) {
	_, h := realAPI(t)
	ts := func(d time.Duration) string { return fixedNow.Add(d).Format(time.RFC3339) }
	day := 24 * time.Hour
	cases := []struct {
		params url.Values
		code   int
		err    string
	}{
		{url.Values{"corridor": {"US-IN"}}, 400, "invalid_parameter"}, // amount required
		{url.Values{"amount": {"100"}}, 400, "invalid_parameter"},     // corridor required
		{url.Values{"corridor": {"US-IN"}, "amount": {"100"}, "from": {"yesterday"}}, 400, "invalid_parameter"},
		{url.Values{"corridor": {"US-IN"}, "amount": {"100"}, "from": {ts(0)}, "to": {ts(-day)}}, 400, "invalid_parameter"},
		{url.Values{"corridor": {"US-IN"}, "amount": {"100"}, "from": {ts(-32 * day)}, "to": {ts(0)}}, 400, "invalid_parameter"},
		{url.Values{"corridor": {"US-IN"}, "amount": {"100"}, "cursor": {"e30"}}, 400, "invalid_parameter"}, // {} = empty cursor
		{url.Values{"corridor": {"US-IN"}, "amount": {"100"}, "variant": {"bad\nvariant"}}, 400, "invalid_parameter"},
		{url.Values{"corridor": {"US-ZZ"}, "amount": {"100"}}, 404, "unknown_corridor"},
	}
	for _, c := range cases {
		rec := do(t, h, "GET", "/v1/quotes/history?"+c.params.Encode(), nil)
		if rec.Code != c.code || decodeError(t, rec).Code != c.err {
			t.Errorf("%v: got %d %s, want %d %s", c.params, rec.Code, rec.Body.String(), c.code, c.err)
		}
	}
	// Exactly 31 days is allowed.
	ok := url.Values{"corridor": {"US-IN"}, "amount": {"100"}, "from": {ts(-31 * day)}, "to": {ts(0)}}
	if rec := do(t, h, "GET", "/v1/quotes/history?"+ok.Encode(), nil); rec.Code != 200 {
		t.Errorf("31 days: %d %s", rec.Code, rec.Body.String())
	}
}
