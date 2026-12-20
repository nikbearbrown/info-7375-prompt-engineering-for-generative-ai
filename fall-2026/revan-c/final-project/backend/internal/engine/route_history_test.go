package engine

import (
	"testing"
	"time"
)

func TestHourlyRoutesReplaysExactChainAndSkipsMissingBids(t *testing.T) {
	bid := rbid(61, "bitso", "USDC", "MXN", "18.50", sp("50000"))
	earlier := bid
	earlier.ID = 60
	earlier.BestBid = "10"
	later := bid
	later.ObservedAt = bid.ObservedAt.Add(3 * time.Hour)
	primary := *rref("MXN", "18.60")
	fallback := primary
	fallback.ObservedAt = primary.ObservedAt.Add(time.Minute)
	fallback.IsFallback = true
	fallback.Rate = "17"
	next := primary
	next.ObservedAt = primary.ObservedAt.Add(3 * time.Hour)
	h := RouteObservations{
		Settings: RouteInput{Currency: "MXN", Onramp: []OnrampFee{onUSDCach}, Send: sendRows, Offramp: []OfframpFee{bitsoMXN},
			Chains: []RampChain{{"bitso", "USDC", "ethereum"}, {"bitso", "USDC", "base"}}},
		Bids: []Bid{*ethBRL, earlier, bid, later}, Gas: gasRows, Rates: []Reference{*brlRef, primary, fallback, next},
	}
	var rows []RouteResult
	h.HourlyRoutes("100", rnow.Add(-time.Hour), rnow.Add(3*time.Hour), 2*time.Hour, 2*time.Hour, func(_ time.Time, out RouteOutput) {
		rows = append(rows, out.Routes...)
	})
	if len(rows) != 2 {
		t.Fatalf("expected two hours with bids, got %d", len(rows))
	}
	first := rows[0]
	if first.RecipientAmount != "1835.57000000" || first.BenchmarkRecipient != "1860.00000000" {
		t.Fatalf("incorrect bid or reference: %+v", first)
	}
	if len(first.Alternatives) != 1 || first.Alternatives[0].RouteID != "ach:usdc:ethereum:bitso" {
		t.Fatalf("missing Ethereum alternative: %+v", first)
	}
	if len(rows[1].Alternatives) > 0 || rows[1].RouteID != "ach:usdc:base:bitso" {
		t.Fatalf("stale gas should only remove Ethereum: %+v", rows[1])
	}
}
