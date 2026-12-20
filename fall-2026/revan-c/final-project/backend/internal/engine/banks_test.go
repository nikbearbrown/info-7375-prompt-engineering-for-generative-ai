package engine

import (
	"reflect"
	"testing"
	"time"
)

// Golden values were computed outside Go (Python decimal, 60 digits, rounded
// half away from zero) from the Money Map formula in docs/m4c-plan.md §2, not
// with this package. Fee rows are the real Money Map rows (traditional.json);
// reference rates are synthetic.

func fr(min, typ, max string) FeeRange { return FeeRange{min, typ, max} }
func frp(min, typ, max string) *FeeRange {
	f := fr(min, typ, max)
	return &f
}

var (
	bankBoaMX = BankFee{ID: 1, MethodID: "bank_of_america_wire_mx", Bank: "bank_of_america", Product: "wire", Name: "Bank of America",
		PayoutCurrency: "MXN", SendFee: frp("0", "0", "0"), ReceiveFee: fr("15", "20", "30"), SpreadPct: fr("2", "3", "4"), Source: "s"}
	bankChaseMX = BankFee{ID: 2, MethodID: "chase_wire_mx", Bank: "chase", Product: "wire", Name: "Chase", PayoutCurrency: "MXN",
		// Tiers given out of order on purpose: the engine sorts them.
		Tiers:      []BankTier{{ID: 22, MaxAmount: "10000", Fee: fr("0", "0", "0")}, {ID: 21, MaxAmount: "4999", Fee: fr("5", "5", "5")}},
		ReceiveFee: fr("15", "20", "30"), SpreadPct: fr("3", "4", "5"), Source: "s"}
	bankWfesMX = BankFee{ID: 3, MethodID: "wells_fargo_expresssend_mx", Bank: "wells_fargo", Product: "expresssend", Name: "Wells Fargo · ExpressSend",
		PayoutCurrency: "MXN", SendFee: frp("6", "6", "6"), ReceiveFee: fr("0", "0", "0"), SpreadPct: fr("1.02", "1.02", "1.73"),
		MinAmount: sp("25"), MaxAmount: sp("5000"), Speed: sp("Minutes–2 days"), Source: "s"}
	bankCitiMX = BankFee{ID: 4, MethodID: "citi_standard_mx", Bank: "citi", Product: "standard", Name: "Citi Standard Account",
		PayoutCurrency: "MXN", SendFee: frp("0", "0", "0"), ReceiveFee: fr("0", "0", "0"), SpreadPct: fr("1.5", "2.0", "3.0"), Source: "s"}
	bankBoaIN = BankFee{ID: 5, MethodID: "bank_of_america_wire_in", Bank: "bank_of_america", Product: "wire", Name: "Bank of America",
		PayoutCurrency: "INR", SendFee: frp("0", "0", "0"), ReceiveFee: fr("5", "8", "12"), SwiftFee: frp("10", "15", "25"),
		SpreadPct: fr("2", "3", "4"), Source: "s"}
	bankBoaNG = BankFee{ID: 6, MethodID: "bank_of_america_wire_ng", Bank: "bank_of_america", Product: "wire", Name: "Bank of America",
		PayoutCurrency: "NGN", SendFee: frp("45", "45", "45"), ReceiveFee: fr("0", "0", "0"), SpreadPct: fr("4", "5", "7"), Source: "s"}
	bankBoaDO = BankFee{ID: 7, MethodID: "bank_of_america_wire_do", Bank: "bank_of_america", Product: "wire", Name: "Bank of America",
		PayoutCurrency: "USD", SendFee: frp("45", "45", "45"), ReceiveFee: fr("16", "16", "16"), SpreadPct: fr("3", "4", "5"), Source: "s"}
)

func bankIn(amount, ccy, rate string, banks ...BankFee) BankInput {
	return BankInput{Amount: amount, Currency: ccy, Reference: rref(ccy, rate), Banks: banks, Now: rnow, RefWindow: 2 * time.Hour}
}

func TestBanksRankMexico1000(t *testing.T) {
	out := Banks(bankIn("1000", "MXN", "17.25", bankBoaMX, bankChaseMX, bankWfesMX, bankCitiMX))
	if out.NoBankReason != "" || len(out.Excluded) != 0 || len(out.Banks) != 4 {
		t.Fatalf("got %+v", out)
	}
	want := []struct {
		id, cost0, cost1, cost2, r, rmin, rmax, eff, pct, impl string
	}{
		{"wells_fargo_expresssend_mx", "16.20000000", "16.20000000", "23.30000000", "16970.55000000", "16848.07500000", "16970.55000000", "16.97055000", "1.6200", "16.20000000"},
		{"citi_standard_mx", "15.00000000", "20.00000000", "30.00000000", "16905.00000000", "16732.50000000", "16991.25000000", "16.90500000", "2.0000", "20.00000000"},
		{"bank_of_america_wire_mx", "35.00000000", "50.00000000", "70.00000000", "16387.50000000", "16042.50000000", "16646.25000000", "16.38750000", "5.0000", "50.00000000"},
		{"chase_wire_mx", "50.00000000", "65.00000000", "85.00000000", "16128.75000000", "15783.75000000", "16387.50000000", "16.12875000", "6.5000", "65.00000000"},
	}
	for i, w := range want {
		g := out.Banks[i]
		if g.Rank != i+1 || g.BankID != w.id {
			t.Fatalf("rank %d: got %d %s, want %s", i+1, g.Rank, g.BankID, w.id)
		}
		got := []string{g.TotalCost.Min, g.TotalCost.Typ, g.TotalCost.Max, g.RecipientAmount, g.RecipientMin, g.RecipientMax, g.EffectiveRate, g.ImpliedCostPct, g.ImpliedCost}
		exp := []string{w.cost0, w.cost1, w.cost2, w.r, w.rmin, w.rmax, w.eff, w.pct, w.impl}
		if !reflect.DeepEqual(got, exp) {
			t.Errorf("%s:\n got  %v\n want %v", w.id, got, exp)
		}
		if g.BenchmarkRecipient != "17250.00000000" || g.SenderTotal != "1000.00000000" {
			t.Errorf("%s: bench %s sender %s", w.id, g.BenchmarkRecipient, g.SenderTotal)
		}
		if !reflect.DeepEqual(g.Flags, []string{FlagEstimated, FlagSpreadEstimated, FlagFeeDateUnknown}) {
			t.Errorf("%s flags: %v", w.id, g.Flags)
		}
	}
	// Breakdown of Bank of America: send 0, receive 15/20/30, spread 20/30/40 at 2/3/4 %.
	boa := out.Banks[2]
	wantLines := []BankFeeLine{
		{Kind: "send", Cost: fr("0.00000000", "0.00000000", "0.00000000")},
		{Kind: "receive", Cost: fr("15.00000000", "20.00000000", "30.00000000")},
		{Kind: "fx_spread", Cost: fr("20.00000000", "30.00000000", "40.00000000"), Pct: frp("2.0000", "3.0000", "4.0000")},
	}
	if !reflect.DeepEqual(boa.Breakdown, wantLines) {
		t.Errorf("breakdown: %+v", boa.Breakdown)
	}
	if !reflect.DeepEqual(boa.Evidence, []string{"bank_fees:1", "fx_reference_rates:901"}) {
		t.Errorf("evidence: %v", boa.Evidence)
	}
	if out.Banks[0].Speed == nil || *out.Banks[0].Speed != "Minutes–2 days" {
		t.Errorf("speed: %v", out.Banks[0].Speed)
	}
}

func TestBanksChaseTiers(t *testing.T) {
	cases := []struct {
		amount, tier, cost1, r, eff, pct string
	}{
		{"4999", "bank_send_fee_tiers:21", "224.96000000", "82352.19000000", "16.47373275", "4.5001"},
		{"5000", "bank_send_fee_tiers:22", "220.00000000", "82455.00000000", "16.49100000", "4.4000"},
		// Above the last tier: Money Map uses the last tier.
		{"10001", "bank_send_fee_tiers:22", "420.04000000", "165271.56000000", "16.52550345", "4.2000"},
	}
	for _, c := range cases {
		out := Banks(bankIn(c.amount, "MXN", "17.25", bankChaseMX))
		if len(out.Banks) != 1 {
			t.Fatalf("%s: %+v", c.amount, out)
		}
		g := out.Banks[0]
		if g.Evidence[1] != c.tier || g.TotalCost.Typ != c.cost1 || g.RecipientAmount != c.r || g.EffectiveRate != c.eff || g.ImpliedCostPct != c.pct {
			t.Errorf("%s: got %s %s %s %s %s", c.amount, g.Evidence[1], g.TotalCost.Typ, g.RecipientAmount, g.EffectiveRate, g.ImpliedCostPct)
		}
	}
}

func TestBanksSwiftFee(t *testing.T) {
	out := Banks(bankIn("500", "INR", "83.5", bankBoaIN))
	g := out.Banks[0]
	got := []string{g.TotalCost.Min, g.TotalCost.Typ, g.TotalCost.Max, g.RecipientAmount, g.RecipientMin, g.RecipientMax, g.EffectiveRate, g.ImpliedCostPct}
	want := []string{"25.00000000", "38.00000000", "57.00000000", "38577.00000000", "36990.50000000", "39662.50000000", "77.15400000", "7.6000"}
	if !reflect.DeepEqual(got, want) {
		t.Errorf("got %v\nwant %v", got, want)
	}
	if len(g.Breakdown) != 4 || g.Breakdown[2].Kind != "swift" || g.Breakdown[2].Cost != fr("10.00000000", "15.00000000", "25.00000000") {
		t.Errorf("breakdown: %+v", g.Breakdown)
	}
}

func TestBanksLimitsAndExclusions(t *testing.T) {
	cases := []struct {
		name   string
		in     BankInput
		reason string
	}{
		{"below ExpressSend minimum", bankIn("10", "MXN", "17.25", bankWfesMX), ReasonBelowMinimum},
		{"above ExpressSend maximum", bankIn("6000", "MXN", "17.25", bankWfesMX), ReasonAboveMaximum},
		{"fees larger than the amount", bankIn("40", "NGN", "1530", bankBoaNG), ReasonFeesExceedAmount},
		{"USD payout in a DOP corridor", bankIn("1000", "DOP", "58.9", bankBoaDO), ReasonUSDPayout},
	}
	for _, c := range cases {
		out := Banks(c.in)
		if len(out.Banks) != 0 || len(out.Excluded) != 1 || out.Excluded[0].Reason != c.reason {
			t.Errorf("%s: got %+v", c.name, out)
		}
	}
	// At the ExpressSend maximum the row is still available.
	out := Banks(bankIn("5000", "MXN", "17.25", bankWfesMX))
	if len(out.Banks) != 1 || out.Banks[0].RecipientAmount != "85266.75000000" || out.Banks[0].ImpliedCostPct != "1.1400" {
		t.Errorf("at maximum: %+v", out)
	}
	// High cost is flagged as an outlier, not dropped (Money Map shows it).
	out = Banks(bankIn("100", "NGN", "1530", bankBoaNG))
	if len(out.Banks) != 1 || out.Banks[0].ImpliedCostPct != "50.0000" || out.Banks[0].RecipientAmount != "76500.00000000" {
		t.Fatalf("NG 100: %+v", out)
	}
	if !reflect.DeepEqual(out.Banks[0].Flags, []string{FlagEstimated, FlagSpreadEstimated, FlagOutlier, FlagFeeDateUnknown}) {
		t.Errorf("NG 100 flags: %v", out.Banks[0].Flags)
	}
}

func TestBanksNoBankReasons(t *testing.T) {
	if got := Banks(bankIn("0", "MXN", "17.25", bankCitiMX)).NoBankReason; got != ReasonInvalidAmount {
		t.Errorf("amount 0: %q", got)
	}
	if got := Banks(bankIn("100", "MXN", "17.25")).NoBankReason; got != ReasonNoBanks {
		t.Errorf("no rows: %q", got)
	}
	in := bankIn("100", "MXN", "17.25", bankCitiMX)
	in.Reference = nil
	if got := Banks(in).NoBankReason; got != ReasonNoReference {
		t.Errorf("no reference: %q", got)
	}
	in = bankIn("100", "MXN", "17.25", bankCitiMX)
	in.Reference = rref("INR", "83.5")
	if got := Banks(in).NoBankReason; got != ReasonNoReference {
		t.Errorf("wrong reference currency: %q", got)
	}
	in = bankIn("100", "MXN", "17.25", bankCitiMX)
	in.Reference.ObservedAt = rnow.Add(-3 * time.Hour)
	if got := Banks(in).NoBankReason; got != ReasonReferenceOutOfRange {
		t.Errorf("old reference: %q", got)
	}
	in.IncludeStale = true
	out := Banks(in)
	if len(out.Banks) != 1 || !reflect.DeepEqual(out.Banks[0].Flags, []string{FlagEstimated, FlagSpreadEstimated, FlagStale, FlagFeeDateUnknown}) {
		t.Errorf("include stale: %+v", out)
	}
	in.Reference.IsFallback = true
	if f := Banks(in).Banks[0].Flags; !reflect.DeepEqual(f, []string{FlagEstimated, FlagSpreadEstimated, FlagStale, FlagReferenceFallback, FlagFeeDateUnknown}) {
		t.Errorf("fallback flags: %v", f)
	}
	// A checked date removes fee_date_unknown and is passed through.
	c := bankCitiMX
	c.CheckedOn = sp("2026-12-20")
	g := Banks(bankIn("100", "MXN", "17.25", c)).Banks[0]
	if g.FeesCheckedOn == nil || *g.FeesCheckedOn != "2026-12-20" || !reflect.DeepEqual(g.Flags, []string{FlagEstimated, FlagSpreadEstimated}) {
		t.Errorf("checked date: %+v", g)
	}
}

func TestBanksBadRowIsExcluded(t *testing.T) {
	bad := bankCitiMX
	bad.MethodID = "bad"
	bad.SpreadPct = fr("3", "2", "1") // min > max
	none := bankCitiMX
	none.MethodID = "none"
	none.SendFee = nil // no flat fee and no tiers
	out := Banks(bankIn("100", "MXN", "17.25", bad, none, bankCitiMX))
	if len(out.Banks) != 1 || !reflect.DeepEqual(out.Excluded, []BankExcluded{{"bad", ReasonMissingLegData}, {"none", ReasonMissingLegData}}) {
		t.Errorf("got %+v", out)
	}
}

func TestPlaceBanksAmongDirect(t *testing.T) {
	direct := []Result{{Rank: 1, EffectiveRate: "17.10000000"}, {Rank: 2, EffectiveRate: "16.90500000"}, {Rank: 3, EffectiveRate: "16.50000000"}}
	out := Banks(bankIn("1000", "MXN", "17.25", bankWfesMX, bankCitiMX, bankChaseMX))
	PlaceBanksAmongDirect(out.Banks, direct)
	got := map[string]int{}
	for _, b := range out.Banks {
		got[b.BankID] = b.DirectRank
	}
	// Citi has the same rate as direct rank 2, so it comes after it (rank 3).
	want := map[string]int{"wells_fargo_expresssend_mx": 2, "citi_standard_mx": 3, "chase_wire_mx": 4}
	if !reflect.DeepEqual(got, want) {
		t.Errorf("got %v, want %v", got, want)
	}
}
