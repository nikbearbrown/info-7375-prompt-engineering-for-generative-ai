package httpapi

import "testing"

func TestTiming(t *testing.T) {
	for _, tc := range []struct{ method, asset, chain, venue, currency, summary, network, payout string }{
		{"ach", "USDC", "base", "bitso", "MXN", "1–3 days (ACH)", "Under 1 min", "10–45 min"},
		{"ach", "USDT", "ethereum", "coindcx", "INR", "1–3 days (ACH)", "About 29 min", "5–30 min"},
		{"card", "USDC", "base", "bitso", "MXN", "Under 1 hour", "Under 1 min", "10–45 min"},
		{"card", "USDT", "ethereum", "luno", "NGN", "6–12 hours payout", "About 29 min", "6–12 hours"},
		{"card", "USDC", "solana", "quidax", "NGN", "About 1 hour", "Under 1 min", "30–60 min"},
		{"card", "USDC", "arbitrum", "bitso", "ARS", "15 min–2 hours payout", "", "15 min–2 hours"},
		{"card", "USDC", "base", "indodax", "IDR", "Instant to 1 day payout", "Under 1 min", "Instant to 1 day"},
	} {
		got := estimateTiming(tc.method, tc.asset, tc.chain, tc.venue, tc.currency)
		if got.Summary != tc.summary || got.Network != tc.network || got.Payout != tc.payout {
			t.Errorf("%+v: %+v", tc, got)
		}
	}
}
