package engine

// Stablecoin routes (M4b, docs/m4b-plan.md §4). A route sends B USD in three
// legs:
//
//	(1) on-ramp   Q1 = (B − B × fee%) / (unit price × (1 + spread%))
//	(2) transfer  Q2 = Q1 − send fee (USD; 1 coin counts as 1 USD)
//	(3) off-ramp  sold = Q2 × best bid × (1 − trade%)^trades × (1 − extra%)
//	              R    = sold − withdrawals × withdrawal fee − stamp duty
//
// Percentages in the fee tables are percent values (0.78 means 0.78 %).
// Then the M4a formulas give the effective rate and the implied cost.
// Routes are estimates: every result has the flag "estimated".
//
// Like Compare, this is pure logic with exact rationals.

import (
	"fmt"
	"math/big"
	"sort"
	"strings"
	"time"
)

// OnrampFee is one row of onramp_fees.
type OnrampFee struct {
	ID            int64
	Venue         string
	Asset         string // USDC, USDT
	FundingMethod string // ach, card
	FeePct        string
	SpreadPct     string
	UnitPriceUSD  string
	CheckedOn     *string
}

// SendFee is one row of send_fees.
type SendFee struct {
	ID         int64
	Asset      string
	Chain      string
	Rule       string // free, flat_usd, gas_markup, not_supported
	FlatFeeUSD *string
	GasMarkup  *string
	CheckedOn  *string
}

// OfframpFee is one row of offramp_fees. A nil Asset applies to both assets.
type OfframpFee struct {
	ID                int64
	Provider          string
	Asset             *string
	Currency          string
	TradePct          string
	TradeCount        int
	ExtraPct          string
	WithdrawalFee     string
	WithdrawalMaxEach *string
	StampDuty         *string
	StampDutyFrom     *string
	MinWithdrawal     *string
	CheckedOn         *string
}

// Bid is the newest exchange_bids row for one exchange, asset and currency.
// A nil Depth means the exchange gave no depth for that observation.
type Bid struct {
	ID         int64
	Provider   string
	Asset      string // USDC, USDT, ETH
	Currency   string
	BestBid    string // Currency units per 1 Asset
	Depth      *string
	ObservedAt time.Time
}

// RampChain says that the off-ramp accepts the asset on the chain.
type RampChain struct {
	Provider string
	Asset    string
	Chain    string
}

// GasFee is the newest token-transfer cost on one chain, in native units.
type GasFee struct {
	ID           int64
	Chain        string
	NativeSymbol string
	FeeNative    string
	ObservedAt   time.Time
}

// RouteInput is one route request: one corridor (USD → Currency), one amount.
type RouteInput struct {
	Amount    string // B, in USD
	Currency  string // destination currency
	Reference *Reference

	Onramp  []OnrampFee
	Send    []SendFee
	Offramp []OfframpFee
	Chains  []RampChain
	Bids    []Bid    // stablecoin bids in Currency
	Gas     []GasFee // newest per chain
	EthBRL  *Bid     // Mercado Bitcoin ETH-BRL, for ETH/USD
	BRLRef  *Reference

	Now          time.Time
	StaleAfter   time.Duration
	RefWindow    time.Duration
	IncludeStale bool
}

// RouteLeg is one leg of a route. Numbers are decimal strings.
type RouteLeg struct {
	Leg         string // onramp, transfer, offramp
	Venue       string
	Chain       string // transfer leg only
	InAmount    string
	InCurrency  string
	OutAmount   string
	OutCurrency string
	Fee         string
	FeeCurrency string
	Rate        string   // offramp leg: best bid
	Evidence    []string // table:id
	CheckedOn   *string
}

// RouteAlternative is a valid route on another chain for the same
// funding method, asset and off-ramp.
type RouteAlternative struct {
	RouteID         string
	Chain           string
	RecipientAmount string
	EffectiveRate   string
}

// RouteResult is one ranked route (the cheapest chain of its group).
type RouteResult struct {
	Rank               int
	DirectRank         int // rank among direct results; set by PlaceAmongDirect
	RouteID            string
	FundingMethod      string
	Asset              string
	Chain              string
	Offramp            string
	SenderTotal        string
	RecipientAmount    string
	EffectiveRate      string
	BenchmarkRecipient string
	ImpliedCostPct     string
	ImpliedCost        string
	FeesCheckedOn      *string // oldest known checked_on of the fee rows used
	Flags              []string
	Legs               []RouteLeg
	Alternatives       []RouteAlternative

	rate *big.Rat
}

// RouteExcluded is a route the engine did not compute, with the reason.
type RouteExcluded struct {
	RouteID string
	Reason  string
}

// RouteOutput is the route result. NoRouteReason is set when no route can
// exist at all (for example no off-ramp for the currency).
type RouteOutput struct {
	Routes        []RouteResult
	Excluded      []RouteExcluded
	NoRouteReason string
}

// Route exclusion reasons.
const (
	ReasonNoOfframp             = "no_offramp"
	ReasonChainNotSupported     = "chain_not_supported"
	ReasonMissingLegData        = "missing_leg_data"
	ReasonStaleLeg              = "stale_leg"
	ReasonInsufficientLiquidity = "insufficient_liquidity"
	ReasonBelowMinimum          = "below_minimum"
)

// Route flags.
const (
	FlagEstimated       = "estimated"
	FlagTopOfBook       = "top_of_book"
	FlagDepthUnknown    = "depth_unknown"
	FlagFeeUnknown      = "fee_unknown"
	FlagFeeModelUnknown = "fee_model_unknown"
	FlagFeeDateUnknown  = "fee_date_unknown"
	FlagParallelMarket  = "parallel_market"
)

// parallelMarkets: the local crypto price is above the official rate
// (M1 step 6 log).
var parallelMarkets = map[string]bool{"ARS": true, "INR": true, "NGN": true}

// RouteID is funding:asset:chain:offramp, for example "ach:usdc:base:bitso".
func RouteID(funding, asset, chain, offramp string) string {
	return strings.ToLower(fmt.Sprintf("%s:%s:%s:%s", funding, asset, chain, offramp))
}

var (
	one     = big.NewRat(1, 1)
	hundred = big.NewRat(100, 1)
)

// Routes computes all routes, keeps the cheapest chain per funding method,
// asset and off-ramp, and ranks them by effective rate (highest first).
// Ties: higher recipient amount, then route ID.
func Routes(in RouteInput) RouteOutput {
	out := RouteOutput{Routes: []RouteResult{}, Excluded: []RouteExcluded{}}

	b, ok := parsePositive(in.Amount)
	if !ok {
		out.NoRouteReason = ReasonInvalidAmount
		return out
	}
	var bids []Bid
	for _, bd := range in.Bids {
		if strings.EqualFold(bd.Currency, in.Currency) && bd.Asset != "ETH" {
			bids = append(bids, bd)
		}
	}
	if len(bids) == 0 {
		out.NoRouteReason = ReasonNoOfframp
		return out
	}

	var f *big.Rat
	if in.Reference != nil && strings.EqualFold(in.Reference.Base, "USD") && strings.EqualFold(in.Reference.Quote, in.Currency) {
		f, _ = parsePositive(in.Reference.Rate)
	}

	type groupKey struct{ funding, asset, offramp string }
	groups := map[groupKey][]RouteResult{}
	var order []groupKey

	for _, on := range in.Onramp {
		for _, bd := range bids {
			if bd.Asset != on.Asset {
				continue
			}
			chains := chainsFor(in.Chains, bd.Provider, bd.Asset)
			if len(chains) == 0 {
				out.Excluded = append(out.Excluded, RouteExcluded{RouteID(on.FundingMethod, on.Asset, "*", bd.Provider), ReasonChainNotSupported})
				continue
			}
			for _, chain := range chains {
				id := RouteID(on.FundingMethod, on.Asset, chain, bd.Provider)
				res, reason := computeRoute(in, b, f, on, bd, chain)
				if reason != "" {
					out.Excluded = append(out.Excluded, RouteExcluded{id, reason})
					continue
				}
				res.RouteID = id
				k := groupKey{on.FundingMethod, on.Asset, bd.Provider}
				if _, seen := groups[k]; !seen {
					order = append(order, k)
				}
				groups[k] = append(groups[k], res)
			}
		}
	}

	var list []RouteResult
	for _, k := range order {
		g := groups[k]
		sort.SliceStable(g, func(i, j int) bool { return routeLess(g[i], g[j]) })
		best := g[0]
		best.Alternatives = []RouteAlternative{}
		for _, alt := range g[1:] {
			best.Alternatives = append(best.Alternatives, RouteAlternative{
				RouteID: alt.RouteID, Chain: alt.Chain, RecipientAmount: alt.RecipientAmount, EffectiveRate: alt.EffectiveRate,
			})
		}
		list = append(list, best)
	}
	sort.SliceStable(list, func(i, j int) bool { return routeLess(list[i], list[j]) })
	for i := range list {
		list[i].Rank = i + 1
	}
	out.Routes = append(out.Routes, list...)
	return out
}

// PlaceAmongDirect sets DirectRank: the rank each route would have among
// the ranked direct results (after direct results with the same rate).
func PlaceAmongDirect(routes []RouteResult, direct []Result) {
	rates := directRates(direct)
	for i := range routes {
		if rr, err := ParseDecimal(routes[i].EffectiveRate); err == nil {
			routes[i].DirectRank = rankAmong(rr, rates)
		}
	}
}

func routeLess(a, b RouteResult) bool {
	if c := a.rate.Cmp(b.rate); c != 0 {
		return c > 0
	}
	ra, _ := ParseDecimal(a.RecipientAmount)
	rb, _ := ParseDecimal(b.RecipientAmount)
	if ra != nil && rb != nil {
		if c := ra.Cmp(rb); c != 0 {
			return c > 0
		}
	}
	return a.RouteID < b.RouteID
}

func chainsFor(rows []RampChain, provider, asset string) []string {
	var cs []string
	for _, c := range rows {
		if c.Provider == provider && c.Asset == asset {
			cs = append(cs, c.Chain)
		}
	}
	return cs
}

func computeRoute(in RouteInput, b, f *big.Rat, on OnrampFee, bd Bid, chain string) (RouteResult, string) {
	flags := []string{FlagEstimated}
	stale := false
	isStale := func(t time.Time) bool { return in.StaleAfter > 0 && in.Now.Sub(t) > in.StaleAfter }
	var dates []*string

	// Freshness and reference checks for the off-ramp price.
	if isStale(bd.ObservedAt) {
		if !in.IncludeStale {
			return RouteResult{}, ReasonStaleLeg
		}
		stale = true
	}
	if f == nil {
		return RouteResult{}, ReasonNoReference
	}
	if absDuration(bd.ObservedAt.Sub(in.Reference.ObservedAt)) > in.RefWindow {
		return RouteResult{}, ReasonReferenceOutOfRange
	}

	// (1) On-ramp.
	feePct, ok1 := parseNonNeg(on.FeePct)
	spreadPct, ok2 := parseNonNeg(on.SpreadPct)
	unit, ok3 := parsePositive(on.UnitPriceUSD)
	if !ok1 || !ok2 || !ok3 {
		return RouteResult{}, ReasonMissingLegData
	}
	fee1 := mul(b, pct(feePct))
	price1 := mul(unit, add(one, pct(spreadPct)))
	q1 := quo(sub(b, fee1), price1)
	dates = append(dates, on.CheckedOn)

	// (2) Transfer.
	sendUSD := new(big.Rat)
	transferEvidence := []string{}
	var sendRule *SendFee
	for i := range in.Send {
		if in.Send[i].Asset == on.Asset && in.Send[i].Chain == chain {
			sendRule = &in.Send[i]
			break
		}
	}
	var sendChecked *string
	gasMarkup := (*big.Rat)(nil)
	switch {
	case sendRule == nil:
		flags = append(flags, FlagFeeModelUnknown)
		gasMarkup = one
	case sendRule.Rule == "not_supported":
		return RouteResult{}, ReasonChainNotSupported
	case sendRule.Rule == "free":
	case sendRule.Rule == "flat_usd":
		if sendRule.FlatFeeUSD == nil {
			return RouteResult{}, ReasonMissingLegData
		}
		v, ok := parseNonNeg(*sendRule.FlatFeeUSD)
		if !ok {
			return RouteResult{}, ReasonMissingLegData
		}
		sendUSD = v
	case sendRule.Rule == "gas_markup":
		if sendRule.GasMarkup == nil {
			return RouteResult{}, ReasonMissingLegData
		}
		v, ok := parsePositive(*sendRule.GasMarkup)
		if !ok {
			return RouteResult{}, ReasonMissingLegData
		}
		gasMarkup = v
	default:
		return RouteResult{}, ReasonMissingLegData
	}
	if sendRule != nil {
		transferEvidence = append(transferEvidence, fmt.Sprintf("send_fees:%d", sendRule.ID))
		sendChecked = sendRule.CheckedOn
		dates = append(dates, sendRule.CheckedOn)
	}
	if gasMarkup != nil {
		// gas (native) × ETH/USD × markup. Only ETH-native chains have a USD price.
		var gas *GasFee
		for i := range in.Gas {
			if in.Gas[i].Chain == chain {
				gas = &in.Gas[i]
				break
			}
		}
		if gas == nil || gas.NativeSymbol != "ETH" || in.EthBRL == nil || in.BRLRef == nil ||
			!strings.EqualFold(in.BRLRef.Base, "USD") || !strings.EqualFold(in.BRLRef.Quote, "BRL") {
			return RouteResult{}, ReasonMissingLegData
		}
		gasNative, okG := parsePositive(gas.FeeNative)
		ethBRL, okE := parsePositive(in.EthBRL.BestBid)
		brl, okB := parsePositive(in.BRLRef.Rate)
		if !okG || !okE || !okB {
			return RouteResult{}, ReasonMissingLegData
		}
		for _, t := range []time.Time{gas.ObservedAt, in.EthBRL.ObservedAt, in.BRLRef.ObservedAt} {
			if isStale(t) {
				if !in.IncludeStale {
					return RouteResult{}, ReasonStaleLeg
				}
				stale = true
			}
		}
		ethUSD := quo(ethBRL, brl)
		sendUSD = mul(mul(gasNative, ethUSD), gasMarkup)
		transferEvidence = append(transferEvidence,
			fmt.Sprintf("network_fee_observations:%d", gas.ID),
			fmt.Sprintf("exchange_bids:%d", in.EthBRL.ID),
			fmt.Sprintf("fx_reference_rates:%d", in.BRLRef.ID))
	}
	q2 := sub(q1, sendUSD)
	if q2.Sign() <= 0 {
		return RouteResult{}, ReasonBelowMinimum
	}

	// (3) Off-ramp.
	bid, okBid := parsePositive(bd.BestBid)
	if !okBid {
		return RouteResult{}, ReasonMissingLegData
	}
	if bd.Depth == nil {
		flags = append(flags, FlagDepthUnknown)
	} else if depth, ok := parsePositive(*bd.Depth); !ok || q2.Cmp(depth) > 0 {
		return RouteResult{}, ReasonInsufficientLiquidity
	}
	flags = append(flags, FlagTopOfBook)

	off := findOfframp(in.Offramp, bd.Provider, bd.Asset, in.Currency)
	gross := mul(q2, bid)
	sold := new(big.Rat).Set(gross)
	r := new(big.Rat).Set(gross)
	offEvidence := []string{fmt.Sprintf("exchange_bids:%d", bd.ID)}
	var offChecked *string
	if off == nil {
		flags = append(flags, FlagFeeUnknown)
	} else {
		tradePct, okT := parseNonNeg(off.TradePct)
		extraPct, okX := parseNonNeg(off.ExtraPct)
		wfee, okW := parseNonNeg(off.WithdrawalFee)
		if !okT || !okX || !okW || off.TradeCount < 1 {
			return RouteResult{}, ReasonMissingLegData
		}
		keep := sub(one, pct(tradePct))
		for i := 0; i < off.TradeCount; i++ {
			sold = mul(sold, keep)
		}
		sold = mul(sold, sub(one, pct(extraPct)))

		if off.MinWithdrawal != nil {
			if min, ok := parsePositive(*off.MinWithdrawal); ok && sold.Cmp(min) < 0 {
				return RouteResult{}, ReasonBelowMinimum
			}
		}
		withdrawals := one
		if off.WithdrawalMaxEach != nil {
			if max, ok := parsePositive(*off.WithdrawalMaxEach); ok {
				withdrawals = ceilRat(quo(sold, max))
			}
		}
		r = sub(sold, mul(withdrawals, wfee))
		if off.StampDuty != nil && off.StampDutyFrom != nil {
			duty, okD := parseNonNeg(*off.StampDuty)
			from, okF := parseNonNeg(*off.StampDutyFrom)
			if okD && okF && sold.Cmp(from) >= 0 {
				r = sub(r, duty)
			}
		}
		offEvidence = append(offEvidence, fmt.Sprintf("offramp_fees:%d", off.ID))
		offChecked = off.CheckedOn
		dates = append(dates, off.CheckedOn)
	}
	if r.Sign() <= 0 {
		return RouteResult{}, ReasonBelowMinimum
	}

	// M4a metrics.
	effRate := quo(r, b)
	bench := mul(b, f)
	costPct := mul(sub(one, quo(r, bench)), hundred)
	cost := sub(b, quo(r, f))

	if stale {
		flags = append(flags, FlagStale)
	}
	if costPct.Sign() < 0 {
		flags = append(flags, FlagNegativeCost)
	}
	if new(big.Rat).Abs(costPct).Cmp(outlierPct) > 0 {
		flags = append(flags, FlagOutlier)
	}
	if in.Reference.IsFallback {
		flags = append(flags, FlagReferenceFallback)
	}
	if parallelMarkets[strings.ToUpper(in.Currency)] {
		flags = append(flags, FlagParallelMarket)
	}
	oldest, dateUnknown := oldestDate(dates)
	if dateUnknown {
		flags = append(flags, FlagFeeDateUnknown)
	}

	asset := on.Asset
	return RouteResult{
		FundingMethod:      on.FundingMethod,
		Asset:              asset,
		Chain:              chain,
		Offramp:            bd.Provider,
		SenderTotal:        b.FloatString(amountPlaces),
		RecipientAmount:    r.FloatString(amountPlaces),
		EffectiveRate:      effRate.FloatString(ratePlaces),
		BenchmarkRecipient: bench.FloatString(amountPlaces),
		ImpliedCostPct:     costPct.FloatString(percentPlaces),
		ImpliedCost:        cost.FloatString(amountPlaces),
		FeesCheckedOn:      oldest,
		Flags:              flags,
		Legs: []RouteLeg{
			{Leg: "onramp", Venue: on.Venue, InAmount: b.FloatString(amountPlaces), InCurrency: "USD",
				OutAmount: q1.FloatString(amountPlaces), OutCurrency: asset, Fee: fee1.FloatString(amountPlaces), FeeCurrency: "USD",
				Evidence: []string{fmt.Sprintf("onramp_fees:%d", on.ID)}, CheckedOn: on.CheckedOn},
			{Leg: "transfer", Venue: on.Venue, Chain: chain, InAmount: q1.FloatString(amountPlaces), InCurrency: asset,
				OutAmount: q2.FloatString(amountPlaces), OutCurrency: asset, Fee: sendUSD.FloatString(amountPlaces), FeeCurrency: "USD",
				Evidence: transferEvidence, CheckedOn: sendChecked},
			{Leg: "offramp", Venue: bd.Provider, InAmount: q2.FloatString(amountPlaces), InCurrency: asset,
				OutAmount: r.FloatString(amountPlaces), OutCurrency: strings.ToUpper(in.Currency), Fee: sub(gross, r).FloatString(amountPlaces),
				FeeCurrency: strings.ToUpper(in.Currency), Rate: bid.FloatString(ratePlaces), Evidence: offEvidence, CheckedOn: offChecked},
		},
		rate: effRate,
	}, ""
}

// findOfframp prefers the row for the exact asset, then the row for both.
func findOfframp(rows []OfframpFee, provider, asset, currency string) *OfframpFee {
	var any *OfframpFee
	for i := range rows {
		o := &rows[i]
		if o.Provider != provider || !strings.EqualFold(o.Currency, currency) {
			continue
		}
		if o.Asset != nil && *o.Asset == asset {
			return o
		}
		if o.Asset == nil && any == nil {
			any = o
		}
	}
	return any
}

// oldestDate returns the oldest known date ("YYYY-MM" sorts before
// "YYYY-MM-DD" of the same month) and whether any date is unknown.
func oldestDate(ds []*string) (*string, bool) {
	var oldest *string
	unknown := false
	for _, d := range ds {
		if d == nil {
			unknown = true
			continue
		}
		if oldest == nil || *d < *oldest {
			v := *d
			oldest = &v
		}
	}
	return oldest, unknown
}

func parseNonNeg(s string) (*big.Rat, bool) {
	r, err := ParseDecimal(s)
	if err != nil || r.Sign() < 0 {
		return nil, false
	}
	return r, true
}

func ceilRat(x *big.Rat) *big.Rat {
	q, m := new(big.Int).QuoRem(x.Num(), x.Denom(), new(big.Int))
	if m.Sign() > 0 {
		q.Add(q, big.NewInt(1))
	}
	if q.Sign() < 1 {
		q.SetInt64(1)
	}
	return new(big.Rat).SetInt(q)
}

func pct(p *big.Rat) *big.Rat    { return new(big.Rat).Quo(p, hundred) }
func add(a, b *big.Rat) *big.Rat { return new(big.Rat).Add(a, b) }
func sub(a, b *big.Rat) *big.Rat { return new(big.Rat).Sub(a, b) }
func mul(a, b *big.Rat) *big.Rat { return new(big.Rat).Mul(a, b) }
func quo(a, b *big.Rat) *big.Rat { return new(big.Rat).Quo(a, b) }
