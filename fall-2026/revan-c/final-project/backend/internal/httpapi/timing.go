package httpapi

// Static estimates from MIT DCI Money Map, revision 9d8894b, public/data/{crypto,
// corridor-overrides}.json. Do not add independent estimates into a promised arrival time.
type routeTiming struct {
	Summary string `json:"summary"`
	Funding string `json:"funding"`
	Network string `json:"network,omitempty"`
	Payout  string `json:"payout,omitempty"`
}

var settlement = map[string]string{
	"bitso/MXN": "10–45 min", "bitso/ARS": "15 min–2 hours",
	"coindcx/INR": "5–30 min", "btcturk/TRY": "10 min–2 hours",
	"coins_pro/PHP": "1–5 min", "mercado_bitcoin/BRL": "5–30 sec",
	"indodax/IDR": "Instant to 1 day", "luno/NGN": "6–12 hours",
	"quidax/NGN": "30–60 min",
}

func estimateTiming(funding, asset, chain, venue, currency string) routeTiming {
	t := routeTiming{Payout: settlement[venue+"/"+currency]}
	switch chain {
	case "base", "solana":
		t.Network = "Under 1 min"
	case "polygon":
		t.Network = "About 10 sec"
	case "ethereum":
		if asset == "USDT" {
			t.Network = "About 29 min"
		} else if asset == "USDC" {
			t.Network = "About 3 min"
		}
	}
	switch funding {
	case "ach":
		t.Funding = "1–3 days"
		t.Summary = "1–3 days (ACH)"
	case "card":
		t.Funding = "Instant"
		// Only use a published headline for matching routes. Other labels identify the payout leg.
		switch {
		case venue == "bitso" && currency == "MXN" && ((asset == "USDC" && chain == "base") || (asset == "USDT" && chain == "polygon")):
			t.Summary = "Under 1 hour"
		case venue == "quidax" && currency == "NGN" && (chain == "solana" || chain == "polygon"):
			t.Summary = "About 1 hour"
		case t.Payout != "":
			t.Summary = t.Payout + " payout"
		default:
			t.Summary = "Instant funding"
		}
	}
	return t
}
