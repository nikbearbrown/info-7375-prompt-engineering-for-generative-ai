package httpapi

import (
	"context"
	"encoding/json"
	"reflect"
	"regexp"
	"strings"
	"testing"
	"time"
)

func (d *cmpDB) bid(provider, asset, ccy, best string, depth *string, at time.Time) int64 {
	d.t.Helper()
	var id int64
	err := d.pool.QueryRow(context.Background(), `
		INSERT INTO exchange_bids (run_id, provider_id, data_origin, asset, quote_currency, market_symbol, price_type,
		  best_bid, bid_depth_base, bid_levels, provider_timestamp, observed_at, source_ref, parser_version)
		SELECT $1, p.id, 'live', $2, $3, 'test', 'best_bid', $4::numeric, $5::numeric, 1, $6, $6, 'test-ref', 'test-1'
		  FROM providers p WHERE p.slug = $7
		RETURNING id`, d.run(at), asset, ccy, best, depth, at, provider).Scan(&id)
	if err != nil {
		d.t.Fatal(err)
	}
	return id
}

func (d *cmpDB) gas(chain, feeNative string, at time.Time) int64 {
	d.t.Helper()
	var id int64
	err := d.pool.QueryRow(context.Background(), `
		INSERT INTO network_fee_observations (run_id, provider_id, data_origin, chain, transfer_kind, native_symbol,
		  fee_base_units, fee_native, is_complete, method, observed_at, source_ref, parser_version)
		SELECT $1, p.id, 'live', $2, 'token_transfer', 'ETH', 1, $3::numeric, true, 'test', $4, 'test-ref', 'test-1'
		  FROM providers p WHERE p.slug = 'publicnode'
		RETURNING id`, d.run(at), chain, feeNative, at).Scan(&id)
	if err != nil {
		d.t.Fatal(err)
	}
	return id
}

func (d *cmpDB) brlRate(rate string, at time.Time) int64 {
	d.t.Helper()
	var id int64
	err := d.pool.QueryRow(context.Background(), `
		INSERT INTO fx_reference_rates (run_id, provider_id, data_origin, base_currency, quote_currency, rate, is_fallback,
		  provider_timestamp, observed_at, source_ref, parser_version)
		SELECT $1, p.id, 'live', 'USD', 'BRL', $2::numeric, false, $3, $3, 'test-ref', 'test-1'
		  FROM providers p WHERE p.slug = 'exchangerate_fun'
		RETURNING id`, d.run(at), rate, at).Scan(&id)
	if err != nil {
		d.t.Fatal(err)
	}
	return id
}

func TestCompareRoutes(t *testing.T) {
	pool, h := realAPI(t)
	d := &cmpDB{t: t, pool: pool}
	at := fixedNow.Add(-15 * time.Minute)

	d.quote(cmpRow{provider: "wise", variant: "w:dd", senderTotal: sp("100"), recipient: "9079.95"}) // 90.7995
	d.rate("90", fixedNow.Add(-5*time.Minute))
	brl := d.brlRate("5.40", fixedNow.Add(-5*time.Minute))
	bid := d.bid("coindcx", "USDT", "INR", "95.5", sp("100000"), at)
	eth := d.bid("mercado_bitcoin", "ETH", "BRL", "7793", sp("65"), at)
	gas := d.gas("ethereum", "0.00025", at)

	t.Run("default has no routes", func(t *testing.T) {
		rec := postCompare(t, h, `{"corridor":"US-IN","amount":"100"}`)
		if rec.Code != 200 || strings.Contains(rec.Body.String(), `"routes"`) {
			t.Fatalf("%d %s", rec.Code, rec.Body.String())
		}
	})

	t.Run("routes with legs and direct rank", func(t *testing.T) {
		rec := postCompare(t, h, `{"corridor":"US-IN","amount":"100","include_routes":true}`)
		if rec.Code != 200 {
			t.Fatalf("%d %s", rec.Code, rec.Body.String())
		}
		resp := decode[compareResponse](t, rec.Body.Bytes())
		if len(resp.Results) != 1 || resp.Routes == nil {
			t.Fatalf("got %s", rec.Body.String())
		}
		rs := resp.Routes
		if rs.NoRouteReason != nil || len(rs.Excluded) != 0 || len(rs.Notes) == 0 || len(rs.Results) != 2 {
			t.Fatalf("routes %+v", rs)
		}
		ach, card := rs.Results[0], rs.Results[1]
		if ach.RouteID != "ach:usdt:ethereum:coindcx" || ach.Rank != 1 || card.RouteID != "card:usdt:ethereum:coindcx" || card.Rank != 2 {
			t.Errorf("order %s %s", ach.RouteID, card.RouteID)
		}
		// Golden values: Python decimal (see internal/engine/routes_test.go, case C and the card case).
		if ach.RecipientAmount != "9089.29664771" || ach.EffectiveRate != "90.89296648" || ach.ImpliedCostPct != "-0.9922" {
			t.Errorf("ach %+v", ach)
		}
		if card.RecipientAmount != "8870.61459457" || card.ImpliedCostPct != "1.4376" || card.ImpliedCost != "1.43761562" {
			t.Errorf("card %+v", card)
		}
		// Wise is 90.7995: the ACH route is above it, the card route below.
		if ach.DirectRank != 1 || card.DirectRank != 2 {
			t.Errorf("direct ranks %d %d", ach.DirectRank, card.DirectRank)
		}
		if ach.FeesCheckedOn == nil || *ach.FeesCheckedOn != "2026-03-03" {
			t.Errorf("fees checked on %v", ach.FeesCheckedOn)
		}
		wantFlags := []string{"estimated", "top_of_book", "negative_cost", "parallel_market"}
		if !reflect.DeepEqual(ach.Flags, wantFlags) {
			t.Errorf("flags %v", ach.Flags)
		}
		if len(ach.Legs) != 3 || ach.Legs[1].Chain == nil || *ach.Legs[1].Chain != "ethereum" || ach.Legs[0].Chain != nil ||
			ach.Legs[2].Rate == nil || *ach.Legs[2].Rate != "95.50000000" || ach.Legs[1].Fee != "0.47984676" {
			t.Errorf("legs %+v", ach.Legs)
		}
		ev := ach.Legs[1].Evidence
		if len(ev) != 4 || ev[1] != "network_fee_observations:"+itoa(gas) || ev[2] != "exchange_bids:"+itoa(eth) || ev[3] != "fx_reference_rates:"+itoa(brl) {
			t.Errorf("transfer evidence %v", ev)
		}
		if ach.Legs[2].Evidence[0] != "exchange_bids:"+itoa(bid) {
			t.Errorf("offramp evidence %v", ach.Legs[2].Evidence)
		}
	})

	t.Run("no off-ramp and no quotes", func(t *testing.T) {
		rec := postCompare(t, h, `{"corridor":"US-GT","amount":"100","include_routes":true}`)
		if rec.Code != 200 {
			t.Fatalf("%d %s", rec.Code, rec.Body.String())
		}
		resp := decode[compareResponse](t, rec.Body.Bytes())
		if resp.Routes == nil || resp.Routes.NoRouteReason == nil || *resp.Routes.NoRouteReason != "no_offramp" || len(resp.Routes.Results) != 0 {
			t.Errorf("got %s", rec.Body.String())
		}
	})

	t.Run("bad include_routes type", func(t *testing.T) {
		rec := postCompare(t, h, `{"corridor":"US-IN","amount":"100","include_routes":"yes"}`)
		if rec.Code != 400 || decodeError(t, rec).Code != "invalid_body" {
			t.Errorf("%d %s", rec.Code, rec.Body.String())
		}
	})

	t.Run("unknown corridor", func(t *testing.T) {
		rec := postCompare(t, h, `{"corridor":"US-XX","amount":"100","include_routes":true}`)
		if rec.Code != 404 {
			t.Errorf("%d %s", rec.Code, rec.Body.String())
		}
	})
}

// TestOpenAPIRouteFields checks that the Route and RouteLeg schemas list every JSON field the API sends.
func TestOpenAPIRouteFields(t *testing.T) {
	spec := readSpec(t)
	for name, v := range map[string]any{"Route": routeJSON{}, "RouteLeg": routeLegJSON{}, "Routes": routesJSON{}} {
		m := regexp.MustCompile(`(?s)\n    ` + name + `:\n      type: object\n.*?      required: \[(.*?)\]`).FindStringSubmatch(spec)
		if m == nil {
			t.Fatalf("%s schema not found", name)
		}
		required := map[string]bool{}
		for _, f := range strings.Split(m[1], ",") {
			required[strings.TrimSpace(f)] = true
		}
		b, _ := json.Marshal(v)
		var fields map[string]any
		_ = json.Unmarshal(b, &fields)
		for f := range fields {
			if !required[f] {
				t.Errorf("%s field %q is not in openapi.yaml", name, f)
			}
			delete(required, f)
		}
		for f := range required {
			t.Errorf("openapi.yaml lists %s.%q, but the API does not send it", name, f)
		}
	}
}

func itoa(n int64) string {
	b, _ := json.Marshal(n)
	return string(b)
}
