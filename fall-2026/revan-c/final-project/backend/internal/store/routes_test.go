package store

import (
	"context"
	"errors"
	"testing"
	"time"

	"github.com/revan1010/reminx/backend/internal/testdb"
)

func (s *cmpSeeder) bid(provider, asset, ccy, best string, depth *string, origin string, at time.Time) int64 {
	s.t.Helper()
	runID := s.run(origin, at)
	var id int64
	err := s.pool.QueryRow(context.Background(), `
		INSERT INTO exchange_bids (run_id, provider_id, data_origin, asset, quote_currency, market_symbol, price_type,
		  best_bid, bid_depth_base, bid_levels, provider_timestamp, observed_at, source_ref, parser_version)
		SELECT $1, p.id, $2, $3, $4, 'test', 'best_bid', $5::numeric, $6::numeric, 1, $7, $7, 'test-ref', 'test-1'
		  FROM providers p WHERE p.slug = $8
		RETURNING id`, runID, origin, asset, ccy, best, depth, at, provider).Scan(&id)
	if err != nil {
		s.t.Fatal(err)
	}
	return id
}

func (s *cmpSeeder) gas(chain, kind, symbol, feeNative string, at time.Time) int64 {
	s.t.Helper()
	runID := s.run("live", at)
	var id int64
	err := s.pool.QueryRow(context.Background(), `
		INSERT INTO network_fee_observations (run_id, provider_id, data_origin, chain, transfer_kind, native_symbol,
		  fee_base_units, fee_native, is_complete, method, observed_at, source_ref, parser_version)
		SELECT $1, p.id, 'live', $2, $3, $4, 1, $5::numeric, true, 'test', $6, 'test-ref', 'test-1'
		  FROM providers p WHERE p.slug = 'publicnode'
		RETURNING id`, runID, chain, kind, symbol, feeNative, at).Scan(&id)
	if err != nil {
		s.t.Fatal(err)
	}
	return id
}

func TestRouteData(t *testing.T) {
	pool := testdb.New(t)
	st := New(pool)
	sd := &cmpSeeder{t: t, pool: pool}
	ctx := context.Background()
	since := t0.Add(-7 * 24 * time.Hour)

	sd.bid("bitso", "USDC", "MXN", "18.40", s("1000"), "live", t0.Add(-2*time.Hour))
	newUSDC := sd.bid("bitso", "USDC", "MXN", "18.50", s("50000.5"), "live", t0.Add(-1*time.Hour))
	sd.bid("bitso", "USDC", "MXN", "99", s("1"), "fixture", t0) // fixture: ignored
	usdt := sd.bid("bitso", "USDT", "MXN", "18.45", nil, "live", t0.Add(-1*time.Hour))
	sd.bid("bitso", "USDC", "MXN", "17", s("1"), "live", since.Add(-time.Hour)) // before since: ignored (older anyway)
	sd.bid("mercado_bitcoin", "USDC", "BRL", "5.70", s("1000"), "live", t0)     // other currency
	sd.bid("mercado_bitcoin", "ETH", "BRL", "7700", s("10"), "live", t0.Add(-2*time.Hour))
	eth := sd.bid("mercado_bitcoin", "ETH", "BRL", "7793", s("65.03501997"), "live", t0.Add(-1*time.Hour))
	sd.gas("ethereum", "token_transfer", "ETH", "0.0003", t0.Add(-2*time.Hour))
	ethGas := sd.gas("ethereum", "token_transfer", "ETH", "0.00025", t0.Add(-1*time.Hour))
	sd.gas("ethereum", "native_transfer", "ETH", "0.0001", t0) // native transfer: ignored
	baseGas := sd.gas("base", "token_transfer", "ETH", "0.000001", t0.Add(-1*time.Hour))

	d, err := st.RouteData(ctx, "US-MX", since)
	if err != nil {
		t.Fatal(err)
	}
	if d.SourceCurrency != "USD" || d.DestinationCurrency != "MXN" {
		t.Errorf("currencies %s %s", d.SourceCurrency, d.DestinationCurrency)
	}
	if len(d.Onramp) != 4 || len(d.Send) != 8 || len(d.Chains) != 34 || len(d.Offramp) != 1 {
		t.Fatalf("static rows: onramp %d send %d chains %d offramp %d", len(d.Onramp), len(d.Send), len(d.Chains), len(d.Offramp))
	}
	if o := d.Onramp[0]; o.Asset != "USDC" || o.FundingMethod != "ach" || o.CheckedOn == nil || *o.CheckedOn != "2026-06" {
		t.Errorf("onramp[0] %+v", o)
	}
	if o := d.Offramp[0]; o.Provider != "bitso" || o.Asset != nil || o.CheckedOn != nil || o.TradeCount != 1 {
		t.Errorf("offramp %+v", o)
	}
	var tronRule, gasRule string
	for _, f := range d.Send {
		if f.Asset == "USDT" && f.Chain == "tron" {
			tronRule = f.Rule
		}
		if f.Asset == "USDT" && f.Chain == "ethereum" && f.GasMarkup != nil {
			gasRule = *f.GasMarkup
		}
	}
	if tronRule != "not_supported" || gasRule != "1.3300" {
		t.Errorf("send rules: tron %q markup %q", tronRule, gasRule)
	}

	if len(d.Bids) != 2 || d.Bids[0].ID != newUSDC || d.Bids[1].ID != usdt {
		t.Fatalf("bids %+v", d.Bids)
	}
	if b := d.Bids[0]; b.Provider != "bitso" || b.Asset != "USDC" || b.Currency != "MXN" || b.Depth == nil || *b.Depth != "50000.50000000" {
		t.Errorf("bid %+v", b)
	}
	if d.Bids[1].Depth != nil {
		t.Errorf("USDT depth should be unknown")
	}
	if len(d.Gas) != 2 || d.Gas[0].Chain != "base" || d.Gas[0].ID != baseGas || d.Gas[1].ID != ethGas || d.Gas[1].NativeSymbol != "ETH" {
		t.Errorf("gas %+v", d.Gas)
	}
	if d.EthBRL == nil || d.EthBRL.ID != eth || d.EthBRL.Asset != "ETH" {
		t.Errorf("eth %+v", d.EthBRL)
	}

	// Archived Quidax cross rates must never be ranked, even within the freshness window.
	legacy := sd.bid("quidax", "USDC", "NGN", "1500", nil, "live", t0)
	if _, err := pool.Exec(ctx, `UPDATE exchange_bids SET price_type='derived_bid' WHERE id=$1`, legacy); err != nil {
		t.Fatal(err)
	}
	direct := sd.bid("quidax", "USDT", "NGN", "1499", s("1000"), "live", t0)
	luno := sd.bid("luno", "USDC", "NGN", "1400", s("200"), "live", t0.Add(-time.Minute))
	history, err := st.RouteObservations(ctx, "US-NG", since, t0.Add(time.Minute))
	if err != nil {
		t.Fatal(err)
	}
	for _, b := range history.Bids {
		if b.ID == legacy {
			t.Fatal("derived Quidax bid in route history")
		}
	}
	ng, err := st.RouteData(ctx, "US-NG", since)
	if err != nil {
		t.Fatal(err)
	}
	if len(ng.Bids) != 2 || ng.Bids[0].ID != luno || ng.Bids[1].ID != direct {
		t.Errorf("NG bids %+v", ng.Bids)
	}
	if len(ng.Offramp) != 3 || ng.Offramp[0].Provider != "luno" || ng.Offramp[1].Provider != "quidax" {
		t.Errorf("NG offramp %+v", ng.Offramp)
	}

	// Nothing live in the window: empty lists, no ETH price.
	late, err := st.RouteData(ctx, "US-MX", t0.Add(time.Hour))
	if err != nil {
		t.Fatal(err)
	}
	if len(late.Bids) != 0 || len(late.Gas) != 0 || late.EthBRL != nil {
		t.Errorf("late %+v", late)
	}

	if _, err := st.RouteData(ctx, "US-XX", since); !errors.Is(err, ErrUnknownCorridor) {
		t.Errorf("unknown corridor: %v", err)
	}
}
