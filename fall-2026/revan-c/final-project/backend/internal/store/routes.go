package store

import (
	"context"
	"errors"
	"time"

	"github.com/jackc/pgx/v5"

	"github.com/revan1010/reminx/backend/internal/engine"
)

// RouteData is the input for stablecoin routes (M4b) in one corridor.
// The rows are engine types: the store only reads, the engine decides.
type RouteData struct {
	SourceCurrency      string
	DestinationCurrency string
	Onramp              []engine.OnrampFee
	Send                []engine.SendFee
	Offramp             []engine.OfframpFee
	Chains              []engine.RampChain
	Bids                []engine.Bid    // newest live stablecoin bid per exchange and asset
	Gas                 []engine.GasFee // newest live token-transfer cost per chain
	EthBRL              *engine.Bid     // newest live ETH-BRL bid; nil when none
}

// onrampVenue is the on-ramp that the send-fee rules belong to.
const onrampVenue = "coinbase"

func (s *Store) routeSettings(ctx context.Context, corridor string) (*RouteData, error) {
	d := &RouteData{}
	err := s.pool.QueryRow(ctx, `SELECT source_currency, destination_currency FROM corridors WHERE code = $1`, corridor).
		Scan(&d.SourceCurrency, &d.DestinationCurrency)
	if errors.Is(err, pgx.ErrNoRows) {
		return nil, ErrUnknownCorridor
	}
	if err != nil {
		return nil, err
	}
	ccy := d.DestinationCurrency

	if d.Onramp, err = collect(ctx, s, `
		SELECT id, venue, asset, funding_method, fee_pct::text, spread_pct::text, unit_price_usd::text, checked_on
		  FROM onramp_fees WHERE venue = $1
		 ORDER BY asset, funding_method, id`,
		func(r pgx.CollectableRow) (engine.OnrampFee, error) {
			var o engine.OnrampFee
			err := r.Scan(&o.ID, &o.Venue, &o.Asset, &o.FundingMethod, &o.FeePct, &o.SpreadPct, &o.UnitPriceUSD, &o.CheckedOn)
			return o, err
		}, onrampVenue); err != nil {
		return nil, err
	}

	if d.Send, err = collect(ctx, s, `
		SELECT id, asset, chain, rule, flat_fee_usd::text, gas_markup::text, checked_on
		  FROM send_fees WHERE venue = $1
		 ORDER BY asset, chain`,
		func(r pgx.CollectableRow) (engine.SendFee, error) {
			var f engine.SendFee
			err := r.Scan(&f.ID, &f.Asset, &f.Chain, &f.Rule, &f.FlatFeeUSD, &f.GasMarkup, &f.CheckedOn)
			return f, err
		}, onrampVenue); err != nil {
		return nil, err
	}

	if d.Offramp, err = collect(ctx, s, `
		SELECT o.id, p.slug, o.asset, o.currency, o.trade_pct::text, o.trade_count, o.extra_pct::text, o.withdrawal_fee::text,
		       o.withdrawal_max_each::text, o.stamp_duty::text, o.stamp_duty_from::text, o.min_withdrawal::text, o.checked_on
		  FROM offramp_fees o JOIN providers p ON p.id = o.provider_id
		 WHERE o.currency = $1
		 ORDER BY p.slug, o.asset NULLS FIRST`,
		func(r pgx.CollectableRow) (engine.OfframpFee, error) {
			var o engine.OfframpFee
			err := r.Scan(&o.ID, &o.Provider, &o.Asset, &o.Currency, &o.TradePct, &o.TradeCount, &o.ExtraPct, &o.WithdrawalFee,
				&o.WithdrawalMaxEach, &o.StampDuty, &o.StampDutyFrom, &o.MinWithdrawal, &o.CheckedOn)
			return o, err
		}, ccy); err != nil {
		return nil, err
	}

	if d.Chains, err = collect(ctx, s, `
		SELECT p.slug, c.asset, c.chain
		  FROM ramp_chains c JOIN providers p ON p.id = c.provider_id
		 ORDER BY p.slug, c.asset, c.chain`,
		func(r pgx.CollectableRow) (engine.RampChain, error) {
			var c engine.RampChain
			err := r.Scan(&c.Provider, &c.Asset, &c.Chain)
			return c, err
		}); err != nil {
		return nil, err
	}

	return d, nil
}

// RouteData reads the static fee tables and the newest live leg prices
// observed at or after since. Old rows are returned too: the engine marks
// them stale.
func (s *Store) RouteData(ctx context.Context, corridor string, since time.Time) (*RouteData, error) {
	d, err := s.routeSettings(ctx, corridor)
	if err != nil {
		return nil, err
	}
	ccy := d.DestinationCurrency
	// Uses exchange_bids_latest_idx (asset, quote_currency, observed_at DESC).
	if d.Bids, err = collect(ctx, s, `
		WITH latest AS (
			SELECT DISTINCT ON (b.provider_id, b.asset) b.*
			  FROM exchange_bids b
			 WHERE b.price_type = 'best_bid' AND b.asset IN ('USDC','USDT') AND b.quote_currency = $1
			   AND b.data_origin = 'live' AND b.observed_at >= $2
			 ORDER BY b.provider_id, b.asset, b.observed_at DESC, b.id DESC
		)
		SELECT b.id, p.slug, b.asset, b.quote_currency, b.best_bid::text, b.bid_depth_base::text, b.observed_at
		  FROM latest b JOIN providers p ON p.id = b.provider_id
		 ORDER BY p.slug, b.asset`,
		scanBid, ccy, since); err != nil {
		return nil, err
	}

	if d.Gas, err = collect(ctx, s, `
		SELECT DISTINCT ON (n.chain) n.id, n.chain, n.native_symbol, n.fee_native::text, n.observed_at
		  FROM network_fee_observations n
		 WHERE n.transfer_kind = 'token_transfer' AND n.data_origin = 'live' AND n.observed_at >= $1
		 ORDER BY n.chain, n.observed_at DESC, n.id DESC`,
		scanGas, since); err != nil {
		return nil, err
	}

	eth, err := collect(ctx, s, `
		SELECT b.id, p.slug, b.asset, b.quote_currency, b.best_bid::text, b.bid_depth_base::text, b.observed_at
		  FROM exchange_bids b JOIN providers p ON p.id = b.provider_id
		 WHERE b.asset = 'ETH' AND b.quote_currency = 'BRL' AND b.data_origin = 'live' AND b.observed_at >= $1
		 ORDER BY b.observed_at DESC, b.id DESC
		 LIMIT 1`,
		scanBid, since)
	if err != nil {
		return nil, err
	}
	if len(eth) == 1 {
		d.EthBRL = &eth[0]
	}
	return d, nil
}

func scanBid(r pgx.CollectableRow) (engine.Bid, error) {
	var b engine.Bid
	err := r.Scan(&b.ID, &b.Provider, &b.Asset, &b.Currency, &b.BestBid, &b.Depth, &b.ObservedAt)
	return b, err
}

func collect[T any](ctx context.Context, s *Store, sql string, scan pgx.RowToFunc[T], args ...any) ([]T, error) {
	rows, err := s.pool.Query(ctx, sql, args...)
	if err != nil {
		return nil, err
	}
	return pgx.CollectRows(rows, scan)
}

func scanGas(r pgx.CollectableRow) (engine.GasFee, error) {
	var g engine.GasFee
	err := r.Scan(&g.ID, &g.Chain, &g.NativeSymbol, &g.FeeNative, &g.ObservedAt)
	return g, err
}
