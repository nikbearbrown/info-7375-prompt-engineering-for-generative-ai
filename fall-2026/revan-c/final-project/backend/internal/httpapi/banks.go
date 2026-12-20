package httpapi

import (
	"time"

	"github.com/revan1010/reminx/backend/internal/engine"
	"github.com/revan1010/reminx/backend/internal/store"
)

var bankNotes = []string{
	"Bank results are estimates from published bank fee schedules and an estimated FX spread on the reference rate. They are not quotes from the bank.",
	"Banks do not publish their FX spread. The spread is an estimate (spread_estimated); it is usually the largest part of the cost.",
	"recipient_min and recipient_max use the highest and the lowest fees and spread of the range.",
	"Fee data comes from the Money Map dashboard; the check date is unknown (fee_date_unknown).",
}

type banksJSON struct {
	Results      []bankJSON         `json:"results"`
	Excluded     []bankExcludedJSON `json:"excluded"`
	NoBankReason *string            `json:"no_bank_reason"`
	Notes        []string           `json:"notes"`
}

type feeRangeJSON struct {
	Min     string `json:"min"`
	Typical string `json:"typical"`
	Max     string `json:"max"`
}

type bankFeeLineJSON struct {
	Kind string        `json:"kind"`
	Cost feeRangeJSON  `json:"cost"` // USD
	Pct  *feeRangeJSON `json:"pct"`  // fx_spread only
}

type bankJSON struct {
	Rank               int               `json:"rank"`
	DirectRank         int               `json:"direct_rank"`
	BankID             string            `json:"bank_id"`
	Bank               string            `json:"bank"`
	Product            string            `json:"product"`
	Name               string            `json:"name"`
	SenderTotal        string            `json:"sender_total"`
	RecipientAmount    string            `json:"recipient_amount"`
	RecipientMin       string            `json:"recipient_min"`
	RecipientMax       string            `json:"recipient_max"`
	EffectiveRate      string            `json:"effective_rate"`
	BenchmarkRecipient string            `json:"benchmark_recipient"`
	ImpliedCostPct     string            `json:"implied_cost_pct"`
	ImpliedCost        string            `json:"implied_cost"`
	TotalCost          feeRangeJSON      `json:"total_cost"` // USD
	Breakdown          []bankFeeLineJSON `json:"breakdown"`
	Speed              *string           `json:"speed"`
	FXNote             *string           `json:"fx_note"`
	Source             string            `json:"source"`
	FeesCheckedOn      *string           `json:"fees_checked_on"`
	Flags              []string          `json:"flags"`
	Evidence           []string          `json:"evidence"`
}

type bankExcludedJSON struct {
	BankID string `json:"bank_id"`
	Reason string `json:"reason"`
}

func toFeeRangeJSON(f engine.FeeRange) feeRangeJSON {
	return feeRangeJSON{Min: f.Min, Typical: f.Typ, Max: f.Max}
}

// buildBanks runs the bank engine and formats its output.
func buildBanks(req compareRequest, now time.Time, d *store.BankData, ref *engine.Reference, direct []engine.Result) *banksJSON {
	out := engine.Banks(engine.BankInput{
		Amount: req.Amount, Currency: d.DestinationCurrency, Reference: ref, Banks: d.Banks,
		Now: now, RefWindow: refWindow, IncludeStale: req.IncludeStale,
	})
	engine.PlaceBanksAmongDirect(out.Banks, direct)

	res := &banksJSON{Results: []bankJSON{}, Excluded: []bankExcludedJSON{}, Notes: bankNotes}
	if out.NoBankReason != "" {
		reason := out.NoBankReason
		res.NoBankReason = &reason
	}
	for _, b := range out.Banks {
		j := bankJSON{
			Rank: b.Rank, DirectRank: b.DirectRank, BankID: b.BankID, Bank: b.Bank, Product: b.Product, Name: b.Name,
			SenderTotal: b.SenderTotal, RecipientAmount: b.RecipientAmount, RecipientMin: b.RecipientMin, RecipientMax: b.RecipientMax,
			EffectiveRate: b.EffectiveRate, BenchmarkRecipient: b.BenchmarkRecipient,
			ImpliedCostPct: b.ImpliedCostPct, ImpliedCost: b.ImpliedCost, TotalCost: toFeeRangeJSON(b.TotalCost),
			Breakdown: []bankFeeLineJSON{}, Speed: b.Speed, FXNote: b.FXNote, Source: b.Source,
			FeesCheckedOn: b.FeesCheckedOn, Flags: b.Flags, Evidence: b.Evidence,
		}
		for _, l := range b.Breakdown {
			line := bankFeeLineJSON{Kind: l.Kind, Cost: toFeeRangeJSON(l.Cost)}
			if l.Pct != nil {
				p := toFeeRangeJSON(*l.Pct)
				line.Pct = &p
			}
			j.Breakdown = append(j.Breakdown, line)
		}
		res.Results = append(res.Results, j)
	}
	for _, ex := range out.Excluded {
		res.Excluded = append(res.Excluded, bankExcludedJSON(ex))
	}
	return res
}
