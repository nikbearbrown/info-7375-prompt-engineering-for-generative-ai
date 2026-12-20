package engine

// Bank fee schedules (M4c, docs/m4c-plan.md). The method is the Money Map
// dashboard method (src/utils/costCalculator.ts), with exact rationals.
// For amount A (USD, = B) and each of min, typical and max:
//
//	send fee   = the flat send fee, or the first tier with A <= MaxAmount
//	             (else the last tier)
//	cost       = send + receive + SWIFT (when set) + A × spread% / 100
//	net (USD)  = A − cost   (net min uses cost max, net max uses cost min)
//	recipient  = net × F    (F = reference rate, USD → destination)
//
// Then the M4a metrics on the typical value. Not available, in this order:
// payout not in the destination currency, A > MaxAmount, A < MinAmount,
// typical net <= 0. Results are estimates (fees from published schedules,
// spread estimated: banks do not publish it).

import (
	"fmt"
	"math/big"
	"sort"
	"strings"
	"time"
)

// FeeRange is a min, typical and max value (decimal strings).
type FeeRange struct {
	Min, Typ, Max string
}

// BankTier is a send fee that applies up to MaxAmount (USD).
type BankTier struct {
	ID        int64
	MaxAmount string
	Fee       FeeRange
}

// BankFee is one bank product for one corridor (table bank_fees).
type BankFee struct {
	ID             int64
	MethodID       string // Money Map id, e.g. "chase_wire_mx"
	Bank           string
	Product        string
	Name           string
	PayoutCurrency string
	SendFee        *FeeRange  // nil when Tiers is set
	Tiers          []BankTier // sorted by MaxAmount by the engine
	ReceiveFee     FeeRange
	SwiftFee       *FeeRange // nil: no SWIFT fee
	SpreadPct      FeeRange
	MinAmount      *string
	MaxAmount      *string
	Speed          *string
	FXNote         *string
	Source         string
	CheckedOn      *string
}

// BankInput is one bank request: one corridor (USD → Currency), one amount.
type BankInput struct {
	Amount       string // A = B, in USD
	Currency     string // destination currency
	Reference    *Reference
	Banks        []BankFee
	Now          time.Time
	RefWindow    time.Duration // max age of the reference rate
	IncludeStale bool
}

// BankFeeLine is one part of the cost, in USD.
type BankFeeLine struct {
	Kind string   // send, receive, swift, fx_spread
	Cost FeeRange // USD
	Pct  *FeeRange
}

// BankResult is one ranked bank estimate.
type BankResult struct {
	Rank               int
	DirectRank         int // rank among direct results; set by PlaceBanksAmongDirect
	BankID             string
	Bank               string
	Product            string
	Name               string
	SenderTotal        string
	RecipientAmount    string // typical
	RecipientMin       string
	RecipientMax       string
	EffectiveRate      string
	BenchmarkRecipient string
	ImpliedCostPct     string
	ImpliedCost        string
	TotalCost          FeeRange // USD
	Breakdown          []BankFeeLine
	Speed              *string
	FXNote             *string
	Source             string
	FeesCheckedOn      *string
	Flags              []string
	Evidence           []string // table:id

	rate *big.Rat
	recv *big.Rat
}

// BankExcluded is a bank entry the engine did not rank, with the reason.
type BankExcluded struct {
	BankID string
	Reason string
}

// BankOutput is the bank result. NoBankReason is set when no bank estimate
// can exist at all (invalid amount, no reference rate, no entries).
type BankOutput struct {
	Banks        []BankResult
	Excluded     []BankExcluded
	NoBankReason string
}

// Bank exclusion reasons (ReasonBelowMinimum, ReasonNoReference,
// ReasonReferenceOutOfRange and ReasonInvalidAmount are shared).
const (
	ReasonAboveMaximum     = "above_maximum"
	ReasonFeesExceedAmount = "fees_exceed_amount"
	ReasonUSDPayout        = "usd_payout"
	ReasonNoBanks          = "no_banks"
)

// Bank flags (FlagEstimated, FlagFeeDateUnknown and the M4a flags are shared).
const (
	FlagSpreadEstimated = "spread_estimated"
)

// Banks computes the bank estimates and ranks them by effective rate
// (highest first). Ties: higher recipient amount, then bank ID. Excluded
// follows the input order.
func Banks(in BankInput) BankOutput {
	out := BankOutput{Banks: []BankResult{}, Excluded: []BankExcluded{}}

	a, ok := parsePositive(in.Amount)
	if !ok {
		out.NoBankReason = ReasonInvalidAmount
		return out
	}
	if len(in.Banks) == 0 {
		out.NoBankReason = ReasonNoBanks
		return out
	}
	var f *big.Rat
	if in.Reference != nil && strings.EqualFold(in.Reference.Base, "USD") && strings.EqualFold(in.Reference.Quote, in.Currency) {
		f, _ = parsePositive(in.Reference.Rate)
	}
	if f == nil {
		out.NoBankReason = ReasonNoReference
		return out
	}
	stale := in.RefWindow > 0 && absDuration(in.Now.Sub(in.Reference.ObservedAt)) > in.RefWindow
	if stale && !in.IncludeStale {
		out.NoBankReason = ReasonReferenceOutOfRange
		return out
	}

	var list []BankResult
	for _, bk := range in.Banks {
		res, reason := computeBank(in, a, f, bk, stale)
		if reason != "" {
			out.Excluded = append(out.Excluded, BankExcluded{bk.MethodID, reason})
			continue
		}
		list = append(list, res)
	}
	sort.SliceStable(list, func(i, j int) bool {
		if c := list[i].rate.Cmp(list[j].rate); c != 0 {
			return c > 0
		}
		if c := list[i].recv.Cmp(list[j].recv); c != 0 {
			return c > 0
		}
		return list[i].BankID < list[j].BankID
	})
	for i := range list {
		list[i].Rank = i + 1
	}
	out.Banks = append(out.Banks, list...)
	return out
}

// PlaceBanksAmongDirect sets DirectRank: the rank each bank estimate would
// have among the ranked direct results (after direct results with the same rate).
func PlaceBanksAmongDirect(banks []BankResult, direct []Result) {
	rates := directRates(direct)
	for i := range banks {
		if r, err := ParseDecimal(banks[i].EffectiveRate); err == nil {
			banks[i].DirectRank = rankAmong(r, rates)
		}
	}
}

func directRates(direct []Result) []*big.Rat {
	rates := make([]*big.Rat, 0, len(direct))
	for _, d := range direct {
		if r, err := ParseDecimal(d.EffectiveRate); err == nil {
			rates = append(rates, r)
		}
	}
	return rates
}

func rankAmong(r *big.Rat, rates []*big.Rat) int {
	rank := 1
	for _, x := range rates {
		if x.Cmp(r) >= 0 {
			rank++
		}
	}
	return rank
}

// rng is a parsed FeeRange.
type rng [3]*big.Rat // min, typ, max

func parseRange(fr FeeRange) (rng, bool) {
	var out rng
	for i, s := range []string{fr.Min, fr.Typ, fr.Max} {
		v, ok := parseNonNeg(s)
		if !ok {
			return out, false
		}
		out[i] = v
	}
	if out[0].Cmp(out[1]) > 0 || out[1].Cmp(out[2]) > 0 {
		return out, false
	}
	return out, true
}

func (r rng) str() FeeRange {
	return FeeRange{r[0].FloatString(amountPlaces), r[1].FloatString(amountPlaces), r[2].FloatString(amountPlaces)}
}

func computeBank(in BankInput, a, f *big.Rat, bk BankFee, stale bool) (BankResult, string) {
	if !strings.EqualFold(bk.PayoutCurrency, in.Currency) {
		return BankResult{}, ReasonUSDPayout
	}
	if bk.MaxAmount != nil {
		if max, ok := parsePositive(*bk.MaxAmount); ok && a.Cmp(max) > 0 {
			return BankResult{}, ReasonAboveMaximum
		}
	}
	if bk.MinAmount != nil {
		if min, ok := parsePositive(*bk.MinAmount); ok && a.Cmp(min) < 0 {
			return BankResult{}, ReasonBelowMinimum
		}
	}

	evidence := []string{fmt.Sprintf("bank_fees:%d", bk.ID)}

	// Send fee: flat, or by tier.
	var send rng
	switch {
	case bk.SendFee != nil:
		s, ok := parseRange(*bk.SendFee)
		if !ok {
			return BankResult{}, ReasonMissingLegData
		}
		send = s
	case len(bk.Tiers) > 0:
		tiers := append([]BankTier(nil), bk.Tiers...)
		sort.SliceStable(tiers, func(i, j int) bool {
			x, _ := ParseDecimal(tiers[i].MaxAmount)
			y, _ := ParseDecimal(tiers[j].MaxAmount)
			return x != nil && y != nil && x.Cmp(y) < 0
		})
		pick := tiers[len(tiers)-1]
		for _, t := range tiers {
			if max, ok := parsePositive(t.MaxAmount); ok && a.Cmp(max) <= 0 {
				pick = t
				break
			}
		}
		s, ok := parseRange(pick.Fee)
		if !ok {
			return BankResult{}, ReasonMissingLegData
		}
		send = s
		evidence = append(evidence, fmt.Sprintf("bank_send_fee_tiers:%d", pick.ID))
	default:
		return BankResult{}, ReasonMissingLegData
	}

	recv, ok := parseRange(bk.ReceiveFee)
	if !ok {
		return BankResult{}, ReasonMissingLegData
	}
	spreadPct, ok := parseRange(bk.SpreadPct)
	if !ok {
		return BankResult{}, ReasonMissingLegData
	}
	var spread rng
	for i := range spread {
		spread[i] = mul(a, pct(spreadPct[i]))
	}

	lines := []BankFeeLine{
		{Kind: "send", Cost: send.str()},
		{Kind: "receive", Cost: recv.str()},
	}
	var total rng
	for i := range total {
		total[i] = add(add(send[i], recv[i]), spread[i])
	}
	if bk.SwiftFee != nil {
		swift, ok := parseRange(*bk.SwiftFee)
		if !ok {
			return BankResult{}, ReasonMissingLegData
		}
		for i := range total {
			total[i] = add(total[i], swift[i])
		}
		lines = append(lines, BankFeeLine{Kind: "swift", Cost: swift.str()})
	}
	sp := FeeRange{spreadPct[0].FloatString(percentPlaces), spreadPct[1].FloatString(percentPlaces), spreadPct[2].FloatString(percentPlaces)}
	lines = append(lines, BankFeeLine{Kind: "fx_spread", Cost: spread.str(), Pct: &sp})

	netTyp := sub(a, total[1])
	if netTyp.Sign() <= 0 {
		return BankResult{}, ReasonFeesExceedAmount
	}
	r := mul(netTyp, f)
	rMin := mul(sub(a, total[2]), f)
	rMax := mul(sub(a, total[0]), f)

	// M4a metrics.
	effRate := quo(r, a)
	bench := mul(a, f)
	costPct := mul(sub(one, quo(r, bench)), hundred)
	cost := sub(a, quo(r, f))

	flags := []string{FlagEstimated, FlagSpreadEstimated}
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
	if bk.CheckedOn == nil {
		flags = append(flags, FlagFeeDateUnknown)
	}
	evidence = append(evidence, fmt.Sprintf("fx_reference_rates:%d", in.Reference.ID))

	return BankResult{
		BankID:             bk.MethodID,
		Bank:               bk.Bank,
		Product:            bk.Product,
		Name:               bk.Name,
		SenderTotal:        a.FloatString(amountPlaces),
		RecipientAmount:    r.FloatString(amountPlaces),
		RecipientMin:       rMin.FloatString(amountPlaces),
		RecipientMax:       rMax.FloatString(amountPlaces),
		EffectiveRate:      effRate.FloatString(ratePlaces),
		BenchmarkRecipient: bench.FloatString(amountPlaces),
		ImpliedCostPct:     costPct.FloatString(percentPlaces),
		ImpliedCost:        cost.FloatString(amountPlaces),
		TotalCost:          total.str(),
		Breakdown:          lines,
		Speed:              bk.Speed,
		FXNote:             bk.FXNote,
		Source:             bk.Source,
		FeesCheckedOn:      bk.CheckedOn,
		Flags:              flags,
		Evidence:           evidence,
		rate:               effRate,
		recv:               r,
	}, ""
}
