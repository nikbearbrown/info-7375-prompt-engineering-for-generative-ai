package httpapi

import (
	"testing"
	"time"
)

func TestRouteHistory(t *testing.T) {
	pool, h := realAPI(t)
	d := &cmpDB{t: t, pool: pool}
	// Three hourly bids. The first lacks gas, the middle hour has a correction.
	for i := 3; i >= 1; i-- {
		at := fixedNow.Add(-time.Duration(i)*time.Hour + 5*time.Minute)
		d.rate("90", at)
		d.brlRate("5.4", at)
		d.bid("mercado_bitcoin", "ETH", "BRL", "7793", sp("65"), at)
		d.bid("coindcx", "USDT", "INR", "95.5", sp("100000"), at)
		if i == 2 {
			d.gas("ethereum", "0.00025", at)
			d.bid("coindcx", "USDT", "INR", "96", sp("100000"), at.Add(time.Minute))
		}
		if i == 1 {
			d.gas("ethereum", "0.0005", at)
		}
	}
	const path = "/v1/routes/history?corridor=US-IN&amount=100"
	rec := do(t, h, "GET", path, nil)
	if rec.Code != 200 {
		t.Fatal(rec.Body.String())
	}
	res := decode[routeHistoryResponse](t, rec.Body.Bytes())
	if res.Currency != "INR" || len(res.Data) != 4 {
		t.Fatalf("history: %+v", res)
	}
	compare := postCompare(t, h, `{"corridor":"US-IN","amount":"100","include_routes":true}`)
	current := decode[compareResponse](t, compare.Body.Bytes())
	for _, rt := range current.Routes.Results {
		var points []routePoint
		for _, p := range res.Data {
			if p.RouteID == rt.RouteID {
				points = append(points, p)
			}
		}
		if len(points) != 2 || points[0].RecipientAmount == points[1].RecipientAmount || points[1].RecipientAmount != rt.RecipientAmount || points[1].SenderTotal != rt.SenderTotal {
			t.Fatalf("replay mismatch %+v vs %+v", points, rt)
		}
		if !points[0].AsOf.Equal(fixedNow.Add(-time.Hour - time.Microsecond)) {
			t.Fatal(points)
		}
	}
	// A fresh gas input without a new stablecoin bid cannot produce a payout.
	rec = do(t, h, "GET", path+"&from=2026-12-16T11:30:00Z", nil)
	if got := decode[routeHistoryResponse](t, rec.Body.Bytes()); len(got.Data) != 0 {
		t.Fatal(got)
	}
}

func TestRouteHistoryValidation(t *testing.T) {
	_, h := realAPI(t)
	for _, q := range []string{"amount=0", "amount=100&from=2026-12-01T00:00:00Z", "amount=1&amount=2", "amount=100&to=bad", "amount=100&extra=1"} {
		if rec := do(t, h, "GET", "/v1/routes/history?corridor=US-IN&"+q, nil); rec.Code != 400 {
			t.Errorf("%s: %d", q, rec.Code)
		}
	}
	if rec := do(t, h, "GET", "/v1/routes/history?corridor=US-ZZ&amount=100", nil); rec.Code != 404 {
		t.Error(rec.Code)
	}
}
