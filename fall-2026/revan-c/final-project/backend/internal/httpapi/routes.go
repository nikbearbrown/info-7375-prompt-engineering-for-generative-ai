package httpapi

import (
	"time"

	"github.com/revan1010/reminx/backend/internal/engine"
	"github.com/revan1010/reminx/backend/internal/store"
)

var routeNotes = []string{
	"Timing is estimated from MIT DCI Money Map. Funding, network and local payout are separate steps. Times are not guaranteed.",
	"Routes are estimates built from exchange prices and published fees. They are not executable prices.",
	"A route buys USDC or USDT on Coinbase, sends it on a chain, and sells it on a local exchange.",
	"top_of_book: the best bid is used; a large order can get a worse price.",
	"fees_checked_on: the oldest date on which a fee used in the route was checked.",
}

type routesJSON struct {
	Results       []routeJSON         `json:"results"`
	Excluded      []routeExcludedJSON `json:"excluded"`
	NoRouteReason *string             `json:"no_route_reason"`
	Notes         []string            `json:"notes"`
}

type routeJSON struct {
	Timing             routeTiming            `json:"timing"`
	Rank               int                    `json:"rank"`
	DirectRank         int                    `json:"direct_rank"`
	RouteID            string                 `json:"route_id"`
	FundingMethod      string                 `json:"funding_method"`
	Asset              string                 `json:"asset"`
	Chain              string                 `json:"chain"`
	Offramp            string                 `json:"offramp"`
	SenderTotal        string                 `json:"sender_total"`
	RecipientAmount    string                 `json:"recipient_amount"`
	EffectiveRate      string                 `json:"effective_rate"`
	BenchmarkRecipient string                 `json:"benchmark_recipient"`
	ImpliedCostPct     string                 `json:"implied_cost_pct"`
	ImpliedCost        string                 `json:"implied_cost"`
	FeesCheckedOn      *string                `json:"fees_checked_on"`
	Flags              []string               `json:"flags"`
	Legs               []routeLegJSON         `json:"legs"`
	Alternatives       []routeAlternativeJSON `json:"alternatives"`
}

type routeLegJSON struct {
	Leg         string   `json:"leg"`
	Venue       string   `json:"venue"`
	Chain       *string  `json:"chain"`
	InAmount    string   `json:"in_amount"`
	InCurrency  string   `json:"in_currency"`
	OutAmount   string   `json:"out_amount"`
	OutCurrency string   `json:"out_currency"`
	Fee         string   `json:"fee"`
	FeeCurrency string   `json:"fee_currency"`
	Rate        *string  `json:"rate"`
	Evidence    []string `json:"evidence"`
	CheckedOn   *string  `json:"checked_on"`
}

type routeAlternativeJSON struct {
	RouteID         string `json:"route_id"`
	Chain           string `json:"chain"`
	RecipientAmount string `json:"recipient_amount"`
	EffectiveRate   string `json:"effective_rate"`
}

type routeExcludedJSON struct {
	RouteID string `json:"route_id"`
	Reason  string `json:"reason"`
}

// buildRoutes runs the route engine and formats its output.
func buildRoutes(req compareRequest, now time.Time, d *store.RouteData, ref *engine.Reference, brl *store.FXRate, direct []engine.Result) *routesJSON {
	in := engine.RouteInput{
		Amount: req.Amount, Currency: d.DestinationCurrency, Reference: ref,
		Onramp: d.Onramp, Send: d.Send, Offramp: d.Offramp, Chains: d.Chains, Bids: d.Bids, Gas: d.Gas, EthBRL: d.EthBRL,
		Now: now, StaleAfter: staleAfter, RefWindow: refWindow, IncludeStale: req.IncludeStale,
	}
	if brl != nil {
		in.BRLRef = &engine.Reference{ID: brl.ID, Source: brl.Source, Base: brl.Base, Quote: brl.Quote, Rate: brl.Rate,
			ObservedAt: brl.ObservedAt, IsFallback: brl.IsFallback}
	}
	out := engine.Routes(in)
	engine.PlaceAmongDirect(out.Routes, direct)

	res := &routesJSON{Results: []routeJSON{}, Excluded: []routeExcludedJSON{}, Notes: routeNotes}
	if out.NoRouteReason != "" {
		reason := out.NoRouteReason
		res.NoRouteReason = &reason
	}
	for _, rt := range out.Routes {
		j := routeJSON{
			Timing: estimateTiming(rt.FundingMethod, rt.Asset, rt.Chain, rt.Offramp, d.DestinationCurrency),
			Rank:   rt.Rank, DirectRank: rt.DirectRank, RouteID: rt.RouteID,
			FundingMethod: rt.FundingMethod, Asset: rt.Asset, Chain: rt.Chain, Offramp: rt.Offramp,
			SenderTotal: rt.SenderTotal, RecipientAmount: rt.RecipientAmount, EffectiveRate: rt.EffectiveRate,
			BenchmarkRecipient: rt.BenchmarkRecipient, ImpliedCostPct: rt.ImpliedCostPct, ImpliedCost: rt.ImpliedCost,
			FeesCheckedOn: rt.FeesCheckedOn, Flags: rt.Flags, Legs: []routeLegJSON{}, Alternatives: []routeAlternativeJSON{},
		}
		for _, l := range rt.Legs {
			j.Legs = append(j.Legs, routeLegJSON{
				Leg: l.Leg, Venue: l.Venue, Chain: nilIfBlank(l.Chain),
				InAmount: l.InAmount, InCurrency: l.InCurrency, OutAmount: l.OutAmount, OutCurrency: l.OutCurrency,
				Fee: l.Fee, FeeCurrency: l.FeeCurrency, Rate: nilIfBlank(l.Rate), Evidence: l.Evidence, CheckedOn: l.CheckedOn,
			})
		}
		for _, a := range rt.Alternatives {
			j.Alternatives = append(j.Alternatives, routeAlternativeJSON(a))
		}
		res.Results = append(res.Results, j)
	}
	for _, ex := range out.Excluded {
		res.Excluded = append(res.Excluded, routeExcludedJSON(ex))
	}
	return res
}

func nilIfBlank(s string) *string {
	if s == "" {
		return nil
	}
	return &s
}
