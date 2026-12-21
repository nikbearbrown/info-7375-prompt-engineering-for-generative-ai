package store

import (
	"context"
	"time"

	"github.com/jackc/pgx/v5"
	"github.com/revan1010/reminx/backend/internal/engine"
)

// RouteObservations loads the whole window in a fixed number of queries.
// Inputs are ordered oldest first, with the highest ID last for ties.
func (s *Store) RouteObservations(ctx context.Context, corridor string, from, to time.Time) (*engine.RouteObservations, error) {
	d, err := s.routeSettings(ctx, corridor)
	if err != nil {
		return nil, err
	}
	h := &engine.RouteObservations{Settings: engine.RouteInput{
		Currency: d.DestinationCurrency, Onramp: d.Onramp, Send: d.Send, Offramp: d.Offramp, Chains: d.Chains,
	}}
	h.Bids, err = collect(ctx, s, `
 SELECT b.id,p.slug,b.asset,b.quote_currency,b.best_bid::text,b.bid_depth_base::text,b.observed_at
 FROM exchange_bids b JOIN providers p ON p.id=b.provider_id
 WHERE b.price_type='best_bid' AND b.data_origin='live' AND b.observed_at >= $1 AND b.observed_at < $2
 AND ((b.asset IN ('USDC','USDT') AND b.quote_currency=$3) OR (b.asset='ETH' AND b.quote_currency='BRL'))
 ORDER BY b.observed_at,b.id`, scanBid, from, to, d.DestinationCurrency)
	if err != nil {
		return nil, err
	}
	h.Gas, err = collect(ctx, s, `
 SELECT id,chain,native_symbol,fee_native::text,observed_at
 FROM network_fee_observations
 WHERE transfer_kind='token_transfer' AND data_origin='live' AND observed_at >= $1 AND observed_at < $2
 ORDER BY observed_at,id`, scanGas, from, to)
	if err != nil {
		return nil, err
	}
	h.Rates, err = collect(ctx, s, `
 SELECT x.id,p.slug,x.base_currency,x.quote_currency,x.rate::text,x.observed_at,x.is_fallback
 FROM fx_reference_rates x JOIN providers p ON p.id=x.provider_id
 WHERE x.data_origin='live' AND x.base_currency='USD' AND x.quote_currency IN ($3,'BRL')
 AND x.observed_at >= $1 AND x.observed_at < $2 ORDER BY x.observed_at,x.id`,
		func(row pgx.CollectableRow) (engine.Reference, error) {
			var r engine.Reference
			err := row.Scan(&r.ID, &r.Source, &r.Base, &r.Quote, &r.Rate, &r.ObservedAt, &r.IsFallback)
			return r, err
		}, from, to, d.DestinationCurrency)
	if err != nil {
		return nil, err
	}
	return h, nil
}
