package store

import (
	"context"
	"errors"
	"testing"

	"github.com/revan1010/reminx/backend/internal/engine"
	"github.com/revan1010/reminx/backend/internal/testdb"
)

func TestBankData(t *testing.T) {
	pool := testdb.New(t)
	st := New(pool)
	ctx := context.Background()

	mx, err := st.BankData(ctx, "US-MX")
	if err != nil {
		t.Fatal(err)
	}
	if mx.SourceCurrency != "USD" || mx.DestinationCurrency != "MXN" {
		t.Errorf("currencies %s %s", mx.SourceCurrency, mx.DestinationCurrency)
	}
	ids := []string{}
	byID := map[string]engine.BankFee{}
	for _, b := range mx.Banks {
		ids = append(ids, b.MethodID)
		byID[b.MethodID] = b
	}
	want := []string{"bank_of_america_wire_mx", "chase_wire_mx", "citi_standard_mx", "wells_fargo_expresssend_mx", "wells_fargo_wire_mx"}
	if len(ids) != len(want) {
		t.Fatalf("MX banks %v", ids)
	}
	for i := range want {
		if ids[i] != want[i] {
			t.Fatalf("MX banks %v, want %v", ids, want)
		}
	}

	chase := byID["chase_wire_mx"]
	if chase.SendFee != nil || len(chase.Tiers) != 2 || chase.Tiers[0].MaxAmount != "4999.0000" || chase.Tiers[0].Fee.Typ != "5.0000" ||
		chase.Tiers[1].MaxAmount != "10000.0000" || chase.Tiers[1].Fee.Typ != "0.0000" || chase.Tiers[0].ID == 0 {
		t.Errorf("chase %+v", chase)
	}
	wf := byID["wells_fargo_expresssend_mx"]
	if wf.SendFee == nil || wf.SendFee.Typ != "6.0000" || len(wf.Tiers) != 0 || wf.MinAmount == nil || *wf.MinAmount != "25.0000" ||
		wf.MaxAmount == nil || *wf.MaxAmount != "5000.0000" || wf.SpreadPct != (engine.FeeRange{Min: "1.0200", Typ: "1.0200", Max: "1.7300"}) ||
		wf.SwiftFee != nil || wf.CheckedOn != nil || wf.PayoutCurrency != "MXN" || wf.Bank != "wells_fargo" || wf.Product != "expresssend" {
		t.Errorf("wells fargo %+v", wf)
	}
	boa := byID["bank_of_america_wire_mx"]
	if boa.ReceiveFee != (engine.FeeRange{Min: "15.0000", Typ: "20.0000", Max: "30.0000"}) || boa.Source == "" || boa.Speed == nil || boa.FXNote == nil {
		t.Errorf("boa %+v", boa)
	}

	in, err := st.BankData(ctx, "US-IN")
	if err != nil {
		t.Fatal(err)
	}
	var swift *engine.FeeRange
	for _, b := range in.Banks {
		if b.MethodID == "bank_of_america_wire_in" {
			swift = b.SwiftFee
		}
	}
	if swift == nil || *swift != (engine.FeeRange{Min: "10.0000", Typ: "15.0000", Max: "25.0000"}) {
		t.Errorf("swift %+v", swift)
	}

	do, err := st.BankData(ctx, "US-DO")
	if err != nil {
		t.Fatal(err)
	}
	usd := 0
	for _, b := range do.Banks {
		if b.PayoutCurrency == "USD" {
			usd++
		}
	}
	if len(do.Banks) != 5 || usd != 4 {
		t.Errorf("DO banks %d, USD payouts %d", len(do.Banks), usd)
	}

	if _, err := st.BankData(ctx, "US-XX"); !errors.Is(err, ErrUnknownCorridor) {
		t.Errorf("unknown corridor: %v", err)
	}
}
