package httpapi

import (
	"encoding/json"
	"reflect"
	"regexp"
	"strings"
	"testing"
	"time"
)

func TestCompareBanks(t *testing.T) {
	pool, h := realAPI(t)
	d := &cmpDB{t: t, pool: pool}
	d.quote(cmpRow{provider: "wise", variant: "w:dd", senderTotal: sp("100"), recipient: "9079.95"}) // 90.7995
	ref := d.rate("90", fixedNow.Add(-5*time.Minute))

	t.Run("default has no banks", func(t *testing.T) {
		rec := postCompare(t, h, `{"corridor":"US-IN","amount":"100","include_routes":true}`)
		if rec.Code != 200 || strings.Contains(rec.Body.String(), `"banks"`) {
			t.Fatalf("%d %s", rec.Code, rec.Body.String())
		}
	})

	t.Run("banks ranked with breakdown and direct rank", func(t *testing.T) {
		rec := postCompare(t, h, `{"corridor":"US-IN","amount":"100","include_banks":true}`)
		if rec.Code != 200 {
			t.Fatalf("%d %s", rec.Code, rec.Body.String())
		}
		resp := decode[compareResponse](t, rec.Body.Bytes())
		if len(resp.Results) != 1 || resp.Banks == nil || resp.Routes != nil {
			t.Fatalf("got %s", rec.Body.String())
		}
		bs := resp.Banks
		if bs.NoBankReason != nil || len(bs.Excluded) != 0 || len(bs.Notes) == 0 || len(bs.Results) != 5 {
			t.Fatalf("banks %+v", bs)
		}
		// Golden values: Python decimal on the Money Map rows of traditional.json (A = 100, F = 90).
		want := []struct{ id, r, eff, pct, rmin, rmax string }{
			{"wells_fargo_expresssend_in", "8617.50000000", "86.17500000", "4.2500", "8595.00000000", "8640.00000000"},
			{"citi_standard_in", "7848.00000000", "78.48000000", "12.8000", "7380.00000000", "8190.00000000"},
			{"chase_wire_in", "7560.00000000", "75.60000000", "16.0000", "7110.00000000", "7920.00000000"},
			{"wells_fargo_wire_in", "7443.00000000", "74.43000000", "17.3000", "6975.00000000", "7785.00000000"},
			{"bank_of_america_wire_in", "6660.00000000", "66.60000000", "26.0000", "5310.00000000", "7470.00000000"},
		}
		for i, w := range want {
			g := bs.Results[i]
			got := []string{g.BankID, g.RecipientAmount, g.EffectiveRate, g.ImpliedCostPct, g.RecipientMin, g.RecipientMax}
			exp := []string{w.id, w.r, w.eff, w.pct, w.rmin, w.rmax}
			if g.Rank != i+1 || !reflect.DeepEqual(got, exp) {
				t.Errorf("rank %d: got %v, want %v", i+1, got, exp)
			}
			// Wise (90.7995) is better than every bank.
			if g.DirectRank != 2 {
				t.Errorf("%s direct rank %d", g.BankID, g.DirectRank)
			}
		}

		boa := bs.Results[4]
		if !reflect.DeepEqual(boa.Flags, []string{"estimated", "spread_estimated", "outlier", "fee_date_unknown"}) {
			t.Errorf("boa flags %v", boa.Flags)
		}
		if boa.TotalCost != (feeRangeJSON{"17.00000000", "26.00000000", "41.00000000"}) || boa.Bank != "bank_of_america" || boa.Product != "wire" {
			t.Errorf("boa %+v", boa)
		}
		kinds := []string{}
		for _, l := range boa.Breakdown {
			kinds = append(kinds, l.Kind)
		}
		if !reflect.DeepEqual(kinds, []string{"send", "receive", "swift", "fx_spread"}) || boa.Breakdown[3].Pct == nil ||
			boa.Breakdown[3].Pct.Typical != "3.0000" || boa.Breakdown[2].Pct != nil || boa.Breakdown[2].Cost.Typical != "15.00000000" {
			t.Errorf("breakdown %+v", boa.Breakdown)
		}
		if len(boa.Evidence) != 2 || !strings.HasPrefix(boa.Evidence[0], "bank_fees:") || boa.Evidence[1] != "fx_reference_rates:"+itoa(ref) {
			t.Errorf("evidence %v", boa.Evidence)
		}
		chase := bs.Results[2]
		if len(chase.Evidence) != 3 || !strings.HasPrefix(chase.Evidence[1], "bank_send_fee_tiers:") || chase.Breakdown[0].Cost.Typical != "5.00000000" {
			t.Errorf("chase tier %+v", chase)
		}
		if boa.Source == "" || boa.Speed == nil || boa.FXNote == nil || boa.FeesCheckedOn != nil {
			t.Errorf("boa text fields %+v", boa)
		}
	})

	t.Run("routes and banks together", func(t *testing.T) {
		rec := postCompare(t, h, `{"corridor":"US-IN","amount":"100","include_routes":true,"include_banks":true}`)
		resp := decode[compareResponse](t, rec.Body.Bytes())
		if rec.Code != 200 || resp.Routes == nil || resp.Banks == nil || len(resp.Banks.Results) != 5 {
			t.Fatalf("%d %s", rec.Code, rec.Body.String())
		}
	})

	t.Run("amount limits are excluded", func(t *testing.T) {
		// $10: below the ExpressSend minimum ($25); BoA fees are larger than $10.
		rec := postCompare(t, h, `{"corridor":"US-IN","amount":"10","include_banks":true}`)
		resp := decode[compareResponse](t, rec.Body.Bytes())
		if rec.Code != 200 || resp.Banks == nil {
			t.Fatalf("%d %s", rec.Code, rec.Body.String())
		}
		reasons := map[string]string{}
		for _, ex := range resp.Banks.Excluded {
			reasons[ex.BankID] = ex.Reason
		}
		if reasons["wells_fargo_expresssend_in"] != "below_minimum" || reasons["bank_of_america_wire_in"] != "fees_exceed_amount" {
			t.Errorf("excluded %+v", resp.Banks.Excluded)
		}
	})

	t.Run("no reference rate for the corridor", func(t *testing.T) {
		// US-DO has bank rows but no DOP reference rate in this test database.
		rec := postCompare(t, h, `{"corridor":"US-DO","amount":"100","include_banks":true}`)
		resp := decode[compareResponse](t, rec.Body.Bytes())
		if rec.Code != 200 || resp.Banks == nil || resp.Banks.NoBankReason == nil || *resp.Banks.NoBankReason != "no_reference_rate" {
			t.Errorf("%d %s", rec.Code, rec.Body.String())
		}
	})

	t.Run("bad include_banks type", func(t *testing.T) {
		rec := postCompare(t, h, `{"corridor":"US-IN","amount":"100","include_banks":1}`)
		if rec.Code != 400 || decodeError(t, rec).Code != "invalid_body" {
			t.Errorf("%d %s", rec.Code, rec.Body.String())
		}
	})
}

// TestOpenAPIBankFields checks that the bank schemas list every JSON field the API sends.
func TestOpenAPIBankFields(t *testing.T) {
	spec := readSpec(t)
	for name, v := range map[string]any{"Banks": banksJSON{}, "Bank": bankJSON{}, "BankFeeLine": bankFeeLineJSON{}, "FeeRange": feeRangeJSON{}, "BankExcluded": bankExcludedJSON{}} {
		m := regexp.MustCompile(`(?s)\n    ` + name + `:\n      type: object\n.*?      required: \[(.*?)\]`).FindStringSubmatch(spec)
		if m == nil {
			t.Fatalf("%s schema not found", name)
		}
		required := map[string]bool{}
		for _, f := range strings.Split(m[1], ",") {
			required[strings.TrimSpace(f)] = true
		}
		b, _ := json.Marshal(v)
		var fields map[string]any
		_ = json.Unmarshal(b, &fields)
		for f := range fields {
			if !required[f] {
				t.Errorf("%s field %q is not in openapi.yaml", name, f)
			}
			delete(required, f)
		}
		for f := range required {
			t.Errorf("openapi.yaml lists %s.%q, but the API does not send it", name, f)
		}
	}
}
