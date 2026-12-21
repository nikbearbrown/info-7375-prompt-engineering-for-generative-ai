package engine

import (
	"reflect"
	"testing"
	"time"
)

// Golden values were computed outside Go (Python decimal, 60 digits,
// rounded half away from zero) from docs/m4b-plan.md §4, not with this
// package. All prices are synthetic.

var rnow = time.Date(2026, 12, 17, 1, 0, 0, 0, time.UTC)

func sp(s string) *string { return &s }

func rref(ccy, rate string) *Reference {
	return &Reference{ID: 901, Source: "exchangerate_fun", Base: "USD", Quote: ccy, Rate: rate, ObservedAt: rnow.Add(-10 * time.Minute)}
}

func rbid(id int64, provider, asset, ccy, best string, depth *string) Bid {
	return Bid{ID: id, Provider: provider, Asset: asset, Currency: ccy, BestBid: best, Depth: depth, ObservedAt: rnow.Add(-20 * time.Minute)}
}

var (
	onUSDCach  = OnrampFee{ID: 1, Venue: "coinbase", Asset: "USDC", FundingMethod: "ach", FeePct: "0", SpreadPct: "0", UnitPriceUSD: "1.0000", CheckedOn: sp("2026-06")}
	onUSDTach  = OnrampFee{ID: 3, Venue: "coinbase", Asset: "USDT", FundingMethod: "ach", FeePct: "1.84", SpreadPct: "1.00", UnitPriceUSD: "1.0000", CheckedOn: sp("2026-06")}
	onUSDTcard = OnrampFee{ID: 4, Venue: "coinbase", Asset: "USDT", FundingMethod: "card", FeePct: "4.19", SpreadPct: "1.00", UnitPriceUSD: "1.0000", CheckedOn: sp("2026-06")}

	sendRows = []SendFee{
		{ID: 11, Asset: "USDC", Chain: "base", Rule: "free", CheckedOn: sp("2026-10-05")},
		{ID: 12, Asset: "USDC", Chain: "polygon", Rule: "free", CheckedOn: sp("2026-10-05")},
		{ID: 15, Asset: "USDC", Chain: "ethereum", Rule: "gas_markup", GasMarkup: sp("1.00"), CheckedOn: sp("2026-10-05")},
		{ID: 16, Asset: "USDT", Chain: "polygon", Rule: "flat_usd", FlatFeeUSD: sp("0.02"), CheckedOn: sp("2026-10-05")},
		{ID: 17, Asset: "USDT", Chain: "ethereum", Rule: "gas_markup", GasMarkup: sp("1.33"), CheckedOn: sp("2026-10-05")},
		{ID: 18, Asset: "USDT", Chain: "tron", Rule: "not_supported", CheckedOn: sp("2026-10-05")},
	}
	gasRows = []GasFee{
		{ID: 31, Chain: "ethereum", NativeSymbol: "ETH", FeeNative: "0.00025", ObservedAt: rnow.Add(-25 * time.Minute)},
		{ID: 32, Chain: "arbitrum", NativeSymbol: "ETH", FeeNative: "0.000002", ObservedAt: rnow.Add(-25 * time.Minute)},
	}
	ethBRL = &Bid{ID: 41, Provider: "mercado_bitcoin", Asset: "ETH", Currency: "BRL", BestBid: "7793", ObservedAt: rnow.Add(-20 * time.Minute)}
	brlRef = &Reference{ID: 42, Source: "exchangerate_fun", Base: "USD", Quote: "BRL", Rate: "5.40", ObservedAt: rnow.Add(-10 * time.Minute)}
)

func rinput(ccy, amount, f string, on []OnrampFee, bids []Bid, chains []RampChain, off []OfframpFee) RouteInput {
	return RouteInput{
		Amount: amount, Currency: ccy, Reference: rref(ccy, f),
		Onramp: on, Send: sendRows, Offramp: off, Chains: chains, Bids: bids, Gas: gasRows,
		EthBRL: ethBRL, BRLRef: brlRef,
		Now: rnow, StaleAfter: 2 * time.Hour, RefWindow: 2 * time.Hour,
	}
}

var bitsoMXN = OfframpFee{ID: 51, Provider: "bitso", Currency: "MXN", TradePct: "0.78", TradeCount: 1, ExtraPct: "0", WithdrawalFee: "0"}

func TestRouteFreeChainWinsAndGasAlternative(t *testing.T) {
	in := rinput("MXN", "100", "18.60", []OnrampFee{onUSDCach},
		[]Bid{rbid(61, "bitso", "USDC", "MXN", "18.50", sp("50000"))},
		[]RampChain{{"bitso", "USDC", "ethereum"}, {"bitso", "USDC", "base"}},
		[]OfframpFee{bitsoMXN})
	out := Routes(in)
	if len(out.Routes) != 1 || len(out.Excluded) != 0 || out.NoRouteReason != "" {
		t.Fatalf("got %+v", out)
	}
	got := out.Routes[0]
	if got.RouteID != "ach:usdc:base:bitso" || got.Rank != 1 || got.Chain != "base" {
		t.Errorf("route %s rank %d chain %s", got.RouteID, got.Rank, got.Chain)
	}
	if got.RecipientAmount != "1835.57000000" || got.EffectiveRate != "18.35570000" || got.BenchmarkRecipient != "1860.00000000" ||
		got.ImpliedCostPct != "1.3134" || got.ImpliedCost != "1.31344086" {
		t.Errorf("metrics %+v", got)
	}
	// Bitso MXN has no check date.
	wantFlags := []string{FlagEstimated, FlagTopOfBook, FlagFeeDateUnknown}
	if !reflect.DeepEqual(got.Flags, wantFlags) {
		t.Errorf("flags %v", got.Flags)
	}
	if got.FeesCheckedOn == nil || *got.FeesCheckedOn != "2026-06" {
		t.Errorf("fees checked on %v", got.FeesCheckedOn)
	}
	wantAlt := []RouteAlternative{{RouteID: "ach:usdc:ethereum:bitso", Chain: "ethereum", RecipientAmount: "1828.94750138", EffectiveRate: "18.28947501"}}
	if !reflect.DeepEqual(got.Alternatives, wantAlt) {
		t.Errorf("alternatives %+v", got.Alternatives)
	}
	if got.Legs[2].Fee != "14.43000000" || got.Legs[2].Rate != "18.50000000" || got.Legs[1].Fee != "0.00000000" {
		t.Errorf("legs %+v", got.Legs)
	}
}

func TestRouteCardFlatFeeTwoWithdrawals(t *testing.T) {
	coins := OfframpFee{ID: 54, Provider: "coins_pro", Currency: "PHP", TradePct: "0.15", TradeCount: 1, ExtraPct: "0",
		WithdrawalFee: "5", WithdrawalMaxEach: sp("50000"), CheckedOn: sp("2026-09-29")}
	in := rinput("PHP", "1000", "58.00", []OnrampFee{onUSDTcard},
		[]Bid{rbid(64, "coins_pro", "USDT", "PHP", "57.10", sp("100000"))},
		[]RampChain{{"coins_pro", "USDT", "polygon"}}, []OfframpFee{coins})
	out := Routes(in)
	if len(out.Routes) != 1 {
		t.Fatalf("got %+v", out)
	}
	got := out.Routes[0]
	want := RouteLeg{Leg: "onramp", Venue: "coinbase", InAmount: "1000.00000000", InCurrency: "USD", OutAmount: "948.61386139",
		OutCurrency: "USDT", Fee: "41.90000000", FeeCurrency: "USD", Evidence: []string{"onramp_fees:4"}, CheckedOn: sp("2026-06")}
	if !reflect.DeepEqual(got.Legs[0], want) {
		t.Errorf("onramp leg\n got %+v\nwant %+v", got.Legs[0], want)
	}
	if got.Legs[1].Fee != "0.02000000" || got.Legs[1].OutAmount != "948.59386139" || !reflect.DeepEqual(got.Legs[1].Evidence, []string{"send_fees:16"}) {
		t.Errorf("transfer leg %+v", got.Legs[1])
	}
	if got.RecipientAmount != "54073.46242092" || got.Legs[2].Fee != "91.24706423" || got.ImpliedCostPct != "6.7699" || got.ImpliedCost != "67.69892378" {
		t.Errorf("metrics %+v", got)
	}
}

func TestRouteGasMarkupParallelMarket(t *testing.T) {
	dcx := OfframpFee{ID: 56, Provider: "coindcx", Currency: "INR", TradePct: "0.50", TradeCount: 1, ExtraPct: "1.09",
		WithdrawalFee: "0", MinWithdrawal: sp("100"), CheckedOn: sp("2026-03-03")}
	in := rinput("INR", "100", "90", []OnrampFee{onUSDTach},
		[]Bid{rbid(66, "coindcx", "USDT", "INR", "95.5", sp("100000"))},
		[]RampChain{{"coindcx", "USDT", "ethereum"}}, []OfframpFee{dcx})
	out := Routes(in)
	if len(out.Routes) != 1 {
		t.Fatalf("got %+v", out)
	}
	got := out.Routes[0]
	if got.Legs[1].Fee != "0.47984676" || got.Legs[0].OutAmount != "97.18811881" || got.Legs[1].OutAmount != "96.70827205" {
		t.Errorf("legs %+v", got.Legs)
	}
	wantEv := []string{"send_fees:17", "network_fee_observations:31", "exchange_bids:41", "fx_reference_rates:42"}
	if !reflect.DeepEqual(got.Legs[1].Evidence, wantEv) {
		t.Errorf("evidence %v", got.Legs[1].Evidence)
	}
	if got.RecipientAmount != "9089.29664771" || got.EffectiveRate != "90.89296648" || got.ImpliedCostPct != "-0.9922" || got.ImpliedCost != "-0.99218497" {
		t.Errorf("metrics %+v", got)
	}
	wantFlags := []string{FlagEstimated, FlagTopOfBook, FlagNegativeCost, FlagParallelMarket}
	if !reflect.DeepEqual(got.Flags, wantFlags) {
		t.Errorf("flags %v", got.Flags)
	}
	if *got.FeesCheckedOn != "2026-03-03" {
		t.Errorf("fees checked on %v", *got.FeesCheckedOn)
	}
}

func TestRouteTwoTradesStampDutyNoDepth(t *testing.T) {
	quidax := OfframpFee{ID: 59, Provider: "quidax", Asset: sp("USDC"), Currency: "NGN", TradePct: "0.10", TradeCount: 2, ExtraPct: "0",
		WithdrawalFee: "200", StampDuty: sp("50"), StampDutyFrom: sp("10000"), CheckedOn: sp("2026-10-02")}
	other := OfframpFee{ID: 60, Provider: "quidax", Asset: sp("USDT"), Currency: "NGN", TradePct: "0.10", TradeCount: 1, ExtraPct: "0", WithdrawalFee: "200"}
	in := rinput("NGN", "100", "1550", []OnrampFee{onUSDCach},
		[]Bid{rbid(69, "quidax", "USDC", "NGN", "1450", nil)},
		[]RampChain{{"quidax", "USDC", "polygon"}}, []OfframpFee{other, quidax})
	out := Routes(in)
	if len(out.Routes) != 1 {
		t.Fatalf("got %+v", out)
	}
	got := out.Routes[0]
	if got.RecipientAmount != "144460.14500000" || got.Legs[2].Fee != "539.85500000" || got.ImpliedCostPct != "6.7999" || got.ImpliedCost != "6.79990645" {
		t.Errorf("metrics %+v", got)
	}
	wantFlags := []string{FlagEstimated, FlagDepthUnknown, FlagTopOfBook, FlagParallelMarket}
	if !reflect.DeepEqual(got.Flags, wantFlags) {
		t.Errorf("flags %v", got.Flags)
	}
	if !reflect.DeepEqual(got.Legs[2].Evidence, []string{"exchange_bids:69", "offramp_fees:59"}) {
		t.Errorf("evidence %v", got.Legs[2].Evidence)
	}
}

func TestRouteExclusions(t *testing.T) {
	stale := rbid(72, "bitso", "USDT", "MXN", "18.40", sp("50000"))
	stale.ObservedAt = rnow.Add(-3 * time.Hour)
	in := rinput("MXN", "100", "18.60", []OnrampFee{onUSDCach, onUSDTach},
		[]Bid{
			rbid(71, "bitso", "USDC", "MXN", "18.50", sp("50")), // depth 50 < 100 USDC
			stale, // USDT bid 3 h old
			rbid(73, "nochain", "USDC", "MXN", "18.50", sp("50000")), // no chain rows
			rbid(74, "tronx", "USDT", "MXN", "18.50", sp("50000")),   // only tron: not supported
			rbid(75, "solx", "USDC", "MXN", "18.50", sp("50000")),    // solana: no send rule, no ETH gas
		},
		[]RampChain{{"bitso", "USDC", "base"}, {"bitso", "USDT", "polygon"}, {"tronx", "USDT", "tron"}, {"solx", "USDC", "solana"}},
		[]OfframpFee{bitsoMXN})
	out := Routes(in)
	if len(out.Routes) != 0 {
		t.Fatalf("routes %+v", out.Routes)
	}
	want := []RouteExcluded{
		{"ach:usdc:base:bitso", ReasonInsufficientLiquidity},
		{"ach:usdc:*:nochain", ReasonChainNotSupported},
		{"ach:usdc:solana:solx", ReasonMissingLegData},
		{"ach:usdt:polygon:bitso", ReasonStaleLeg},
		{"ach:usdt:tron:tronx", ReasonChainNotSupported},
	}
	if !reflect.DeepEqual(out.Excluded, want) {
		t.Errorf("\n got %+v\nwant %+v", out.Excluded, want)
	}
}

func TestRouteIncludeStaleFlags(t *testing.T) {
	stale := rbid(72, "bitso", "USDC", "MXN", "18.50", sp("50000"))
	stale.ObservedAt = rnow.Add(-3 * time.Hour)
	in := rinput("MXN", "100", "18.60", []OnrampFee{onUSDCach}, []Bid{stale}, []RampChain{{"bitso", "USDC", "base"}}, []OfframpFee{bitsoMXN})
	in.Reference.ObservedAt = rnow.Add(-170 * time.Minute)
	in.IncludeStale = true
	out := Routes(in)
	if len(out.Routes) != 1 || !reflect.DeepEqual(out.Routes[0].Flags, []string{FlagEstimated, FlagTopOfBook, FlagStale, FlagFeeDateUnknown}) {
		t.Errorf("got %+v", out)
	}
}

func TestRouteBelowMinimumAndUnknownFees(t *testing.T) {
	indodax := OfframpFee{ID: 55, Provider: "indodax", Currency: "IDR", TradePct: "0.20", TradeCount: 1, ExtraPct: "0.21555",
		WithdrawalFee: "10000", MinWithdrawal: sp("100000"), CheckedOn: sp("2026-10-01")}
	// 1 USD ≈ 16,000 IDR < Rp 100,000 minimum.
	in := rinput("IDR", "1", "16500", []OnrampFee{onUSDCach},
		[]Bid{rbid(65, "indodax", "USDC", "IDR", "16000", sp("100000"))},
		[]RampChain{{"indodax", "USDC", "base"}}, []OfframpFee{indodax})
	out := Routes(in)
	if len(out.Routes) != 0 || !reflect.DeepEqual(out.Excluded, []RouteExcluded{{"ach:usdc:base:indodax", ReasonBelowMinimum}}) {
		t.Errorf("min: %+v", out)
	}

	// No off-ramp fee row, no send rule on an ETH chain: computed with flags.
	in = rinput("TRY", "100", "35", []OnrampFee{onUSDCach},
		[]Bid{rbid(67, "btcturk", "USDC", "TRY", "34", sp("100000"))},
		[]RampChain{{"btcturk", "USDC", "arbitrum"}}, nil)
	out = Routes(in)
	if len(out.Routes) != 1 {
		t.Fatalf("unknown: %+v", out)
	}
	got := out.Routes[0]
	wantFlags := []string{FlagEstimated, FlagFeeModelUnknown, FlagTopOfBook, FlagFeeUnknown}
	if !reflect.DeepEqual(got.Flags, wantFlags) {
		t.Errorf("flags %v", got.Flags)
	}
	if !reflect.DeepEqual(got.Legs[1].Evidence, []string{"network_fee_observations:32", "exchange_bids:41", "fx_reference_rates:42"}) {
		t.Errorf("evidence %v", got.Legs[1].Evidence)
	}
}

func TestRouteNoOfframpNoReferenceBadAmount(t *testing.T) {
	in := rinput("DOP", "100", "60", []OnrampFee{onUSDCach}, nil, nil, nil)
	if out := Routes(in); out.NoRouteReason != ReasonNoOfframp || len(out.Routes) != 0 {
		t.Errorf("no offramp: %+v", out)
	}
	in = rinput("MXN", "100", "18.60", []OnrampFee{onUSDCach}, []Bid{rbid(61, "bitso", "USDC", "MXN", "18.50", sp("50000"))},
		[]RampChain{{"bitso", "USDC", "base"}}, []OfframpFee{bitsoMXN})
	in.Reference = nil
	if out := Routes(in); !reflect.DeepEqual(out.Excluded, []RouteExcluded{{"ach:usdc:base:bitso", ReasonNoReference}}) {
		t.Errorf("no reference: %+v", out)
	}
	in = rinput("MXN", "100", "18.60", nil, nil, nil, nil)
	in.Reference.Quote = "BRL" // wrong currency counts as no reference
	in.Bids = []Bid{rbid(61, "bitso", "USDC", "MXN", "18.50", sp("50000"))}
	in.Onramp = []OnrampFee{onUSDCach}
	in.Chains = []RampChain{{"bitso", "USDC", "base"}}
	if out := Routes(in); !reflect.DeepEqual(out.Excluded, []RouteExcluded{{"ach:usdc:base:bitso", ReasonNoReference}}) {
		t.Errorf("wrong reference currency: %+v", out)
	}
	in.Amount = "0"
	if out := Routes(in); out.NoRouteReason != ReasonInvalidAmount {
		t.Errorf("bad amount: %+v", out)
	}
}

func TestRouteRankingAndDirectRank(t *testing.T) {
	in := rinput("MXN", "100", "18.60", []OnrampFee{onUSDCach, onUSDTach},
		[]Bid{rbid(61, "bitso", "USDC", "MXN", "18.50", sp("50000")), rbid(62, "bitso", "USDT", "MXN", "18.50", sp("50000"))},
		[]RampChain{{"bitso", "USDC", "base"}, {"bitso", "USDT", "polygon"}}, []OfframpFee{bitsoMXN})
	out := Routes(in)
	if len(out.Routes) != 2 || out.Routes[0].RouteID != "ach:usdc:base:bitso" || out.Routes[1].RouteID != "ach:usdt:polygon:bitso" ||
		out.Routes[1].Rank != 2 {
		t.Fatalf("order %+v", out.Routes)
	}
	direct := []Result{{EffectiveRate: "18.40000000"}, {EffectiveRate: "18.35570000"}, {EffectiveRate: "17.00000000"}}
	PlaceAmongDirect(out.Routes, direct)
	// USDC route 18.3557: after 18.40 and the equal 18.3557 → 3. USDT route is lower than 18.3557, above 17 → 3.
	if out.Routes[0].DirectRank != 3 || out.Routes[1].DirectRank != 3 {
		t.Errorf("direct ranks %d %d", out.Routes[0].DirectRank, out.Routes[1].DirectRank)
	}
}
