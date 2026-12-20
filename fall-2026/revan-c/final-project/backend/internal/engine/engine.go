// Package engine compares remittance quotes for one corridor and one amount.
//
// It is pure logic: no database, no clock, no network. All money math uses
// exact rationals (math/big) and is rounded only for output (design §9,
// docs/m4-plan.md).
//
// For each quote, with B = sender total, R = recipient amount and
// F = reference rate (destination units per source unit):
//
//	effective rate      = R / B
//	benchmark recipient = B × F
//	implied cost %      = 100 × (1 − R / (B × F))
//	implied cost        = B − R / F   (in the source currency)
//
// The implied cost is a benchmark estimate, not the fee the provider shows.
package engine

import (
	"fmt"
	"math/big"
	"sort"
	"strings"
	"time"
)

// Quote is the input the engine needs from one stored quote.
// Money values are decimal strings. A nil SenderTotal means unknown.
type Quote struct {
	ID              int64
	Provider        string
	SendCurrency    string
	ReceiveCurrency string
	SenderTotal     *string
	RecipientAmount string
	QualityStatus   string
	ObservedAt      time.Time
}

// Reference is one reference FX rate: Quote units per 1 Base unit.
type Reference struct {
	ID         int64
	Source     string
	Base       string
	Quote      string
	Rate       string
	ObservedAt time.Time
	IsFallback bool
}

// Input is one comparison request.
type Input struct {
	Quotes       []Quote
	Reference    *Reference // nil: no reference rate found
	Now          time.Time
	StaleAfter   time.Duration // a quote older than this is stale
	RefWindow    time.Duration // max |quote time − reference time|
	IncludeStale bool
}

// Result is one ranked, comparable quote. Numbers are decimal strings.
type Result struct {
	Rank               int
	QuoteID            int64
	SenderTotal        string
	RecipientAmount    string
	EffectiveRate      string
	BenchmarkRecipient string
	ImpliedCostPct     string
	ImpliedCost        string // in the source currency
	Flags              []string
}

// Excluded is a quote the engine did not rank, with the reason.
type Excluded struct {
	QuoteID int64
	Reason  string
}

// Output is the comparison result: ranked quotes and excluded quotes.
type Output struct {
	Results  []Result
	Excluded []Excluded
}

// Exclusion reasons.
const (
	ReasonCurrencyMismatch    = "currency_mismatch"
	ReasonQualityNotOK        = "quality_not_ok"
	ReasonStale               = "stale"
	ReasonSenderTotalUnknown  = "sender_total_unknown"
	ReasonInvalidAmount       = "invalid_amount"
	ReasonNoReference         = "no_reference_rate"
	ReasonReferenceOutOfRange = "reference_out_of_window"
)

// Result flags.
const (
	FlagStale             = "stale"
	FlagNegativeCost      = "negative_cost"
	FlagOutlier           = "outlier"
	FlagReferenceFallback = "reference_fallback"
)

// Output precision (decimal places).
const (
	ratePlaces    = 8
	amountPlaces  = 8
	percentPlaces = 4
)

// outlierPct: an implied cost above +20 % or below −20 % is flagged, not clamped.
var outlierPct = big.NewRat(20, 1)

// Compare ranks the comparable quotes by effective rate (highest first).
// Ties: higher recipient amount first, then lower quote ID. The order of
// Excluded follows the order of the input quotes.
func Compare(in Input) Output {
	out := Output{Results: []Result{}, Excluded: []Excluded{}}

	var f *big.Rat
	if in.Reference != nil {
		if r, ok := parsePositive(in.Reference.Rate); ok {
			f = r
		}
	}

	type ranked struct {
		res  Result
		rate *big.Rat
		recv *big.Rat
	}
	var list []ranked

	for _, q := range in.Quotes {
		exclude := func(reason string) { out.Excluded = append(out.Excluded, Excluded{QuoteID: q.ID, Reason: reason}) }

		if in.Reference != nil && (!strings.EqualFold(q.SendCurrency, in.Reference.Base) || !strings.EqualFold(q.ReceiveCurrency, in.Reference.Quote)) {
			exclude(ReasonCurrencyMismatch)
			continue
		}
		if q.QualityStatus != "ok" {
			exclude(ReasonQualityNotOK)
			continue
		}
		stale := in.StaleAfter > 0 && in.Now.Sub(q.ObservedAt) > in.StaleAfter
		if stale && !in.IncludeStale {
			exclude(ReasonStale)
			continue
		}
		if q.SenderTotal == nil {
			exclude(ReasonSenderTotalUnknown)
			continue
		}
		b, okB := parsePositive(*q.SenderTotal)
		r, okR := parsePositive(q.RecipientAmount)
		if !okB || !okR {
			exclude(ReasonInvalidAmount)
			continue
		}
		if in.Reference == nil || f == nil {
			exclude(ReasonNoReference)
			continue
		}
		if absDuration(q.ObservedAt.Sub(in.Reference.ObservedAt)) > in.RefWindow {
			exclude(ReasonReferenceOutOfRange)
			continue
		}

		effRate := new(big.Rat).Quo(r, b)
		bench := new(big.Rat).Mul(b, f)
		// cost % = 100 × (1 − R / (B × F))
		costPct := new(big.Rat).Sub(big.NewRat(1, 1), new(big.Rat).Quo(r, bench))
		costPct.Mul(costPct, big.NewRat(100, 1))
		// cost = B − R / F
		cost := new(big.Rat).Sub(b, new(big.Rat).Quo(r, f))

		flags := []string{}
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

		list = append(list, ranked{
			res: Result{
				QuoteID:            q.ID,
				SenderTotal:        b.FloatString(amountPlaces),
				RecipientAmount:    r.FloatString(amountPlaces),
				EffectiveRate:      effRate.FloatString(ratePlaces),
				BenchmarkRecipient: bench.FloatString(amountPlaces),
				ImpliedCostPct:     costPct.FloatString(percentPlaces),
				ImpliedCost:        cost.FloatString(amountPlaces),
				Flags:              flags,
			},
			rate: effRate,
			recv: r,
		})
	}

	sort.SliceStable(list, func(i, j int) bool {
		if c := list[i].rate.Cmp(list[j].rate); c != 0 {
			return c > 0
		}
		if c := list[i].recv.Cmp(list[j].recv); c != 0 {
			return c > 0
		}
		return list[i].res.QuoteID < list[j].res.QuoteID
	})
	for i := range list {
		list[i].res.Rank = i + 1
		out.Results = append(out.Results, list[i].res)
	}
	return out
}

// ParseDecimal reads a plain decimal string such as "100.00" or "-1.5".
// It refuses fractions ("1/3"), exponents ("1e5") and empty text.
func ParseDecimal(s string) (*big.Rat, error) {
	s = strings.TrimSpace(s)
	if s == "" || strings.ContainsAny(s, "/eE") {
		return nil, fmt.Errorf("not a plain decimal: %q", s)
	}
	r, ok := new(big.Rat).SetString(s)
	if !ok {
		return nil, fmt.Errorf("not a plain decimal: %q", s)
	}
	return r, nil
}

func parsePositive(s string) (*big.Rat, bool) {
	r, err := ParseDecimal(s)
	if err != nil || r.Sign() <= 0 {
		return nil, false
	}
	return r, true
}

func absDuration(d time.Duration) time.Duration {
	if d < 0 {
		return -d
	}
	return d
}
