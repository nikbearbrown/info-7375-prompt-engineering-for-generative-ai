package engine

import "time"

// RouteObservations combines current fee schedules with ordered price observations.
type RouteObservations struct {
	Settings RouteInput
	Bids     []Bid
	Gas      []GasFee
	Rates    []Reference
}

// HourlyRoutes replays the last observation in each UTC hour, including
// partial hours. Never carry stablecoin bids forward across missing hours.
// The callback receives the exclusive cutoff minus one microsecond (Postgres
// precision), so a chart point never precedes any input used to compute it.
func (h *RouteObservations) HourlyRoutes(amount string, from, to time.Time, staleAfter, refWindow time.Duration, emit func(time.Time, RouteOutput)) {
	in := h.Settings
	in.Amount, in.StaleAfter, in.RefWindow = amount, staleAfter, refWindow
	bids, gas, rates := h.Bids, h.Gas, h.Rates
	fees := map[string]GasFee{}
	type pair struct{ primary, fallback *Reference }
	refs := map[string]pair{}
	reference := func(currency string) *Reference {
		p := refs[currency]
		if p.primary == nil || (p.fallback != nil && p.fallback.ObservedAt.Sub(p.primary.ObservedAt) > refWindow) {
			return p.fallback
		}
		return p.primary
	}
	for start := from; start.Before(to); {
		end := start.Truncate(time.Hour).Add(time.Hour)
		if end.After(to) {
			end = to
		}
		in.Now = end.Add(-time.Microsecond)
		in.Bids = nil
		type market struct{ provider, asset string }
		indexes := map[market]int{}
		for len(bids) > 0 && bids[0].ObservedAt.Before(end) {
			b := &bids[0]
			bids = bids[1:]
			if b.Asset == "ETH" {
				in.EthBRL = b
				continue
			}
			if b.ObservedAt.Before(start) {
				continue
			}
			k := market{b.Provider, b.Asset}
			if i, ok := indexes[k]; ok {
				in.Bids[i] = *b
			} else {
				indexes[k] = len(in.Bids)
				in.Bids = append(in.Bids, *b)
			}
		}
		for len(gas) > 0 && gas[0].ObservedAt.Before(end) {
			fees[gas[0].Chain] = gas[0]
			gas = gas[1:]
		}
		for len(rates) > 0 && rates[0].ObservedAt.Before(end) {
			r := &rates[0]
			rates = rates[1:]
			p := refs[r.Quote]
			if r.IsFallback {
				p.fallback = r
			} else {
				p.primary = r
			}
			refs[r.Quote] = p
		}
		if len(in.Bids) > 0 {
			in.Gas = nil
			for _, g := range fees {
				in.Gas = append(in.Gas, g)
			}
			in.Reference = reference(in.Currency)
			in.BRLRef = reference("BRL")
			emit(in.Now, Routes(in))
		}
		start = end
	}
}
