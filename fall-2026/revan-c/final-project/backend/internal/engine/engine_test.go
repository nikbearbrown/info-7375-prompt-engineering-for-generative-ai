package engine

import (
	"reflect"
	"testing"
	"time"
)

// Golden values were computed outside Go (Python decimal, 60 digits,
// rounded half away from zero), not with this package.

var now = time.Date(2026, 12, 16, 20, 30, 0, 0, time.UTC)

func str(s string) *string { return &s }

func ref(rate string) *Reference {
	return &Reference{ID: 900, Source: "exchangerate_fun", Base: "USD", Quote: "INR", Rate: rate, ObservedAt: now.Add(-10 * time.Minute)}
}

func quote(id int64, b *string, r string) Quote {
	return Quote{ID: id, Provider: "p", SendCurrency: "USD", ReceiveCurrency: "INR", SenderTotal: b, RecipientAmount: r, QualityStatus: "ok", ObservedAt: now.Add(-20 * time.Minute)}
}

func input(r *Reference, qs ...Quote) Input {
	return Input{Quotes: qs, Reference: r, Now: now, StaleAfter: 2 * time.Hour, RefWindow: 2 * time.Hour}
}

func TestGoldenCases(t *testing.T) {
	cases := []struct {
		name string
		b, r string
		want Result
	}{
		{"no fee, market rate", "100", "9000",
			Result{SenderTotal: "100.00000000", RecipientAmount: "9000.00000000", EffectiveRate: "90.00000000", BenchmarkRecipient: "9000.00000000", ImpliedCostPct: "0.0000", ImpliedCost: "0.00000000", Flags: []string{}}},
		{"fixed fee on top (100 + 2.99)", "102.99", "9000",
			Result{SenderTotal: "102.99000000", RecipientAmount: "9000.00000000", EffectiveRate: "87.38712496", BenchmarkRecipient: "9269.10000000", ImpliedCostPct: "2.9032", ImpliedCost: "2.99000000", Flags: []string{}}},
		{"fee inside the total (1.50 of 100)", "100", "8865",
			Result{SenderTotal: "100.00000000", RecipientAmount: "8865.00000000", EffectiveRate: "88.65000000", BenchmarkRecipient: "9000.00000000", ImpliedCostPct: "1.5000", ImpliedCost: "1.50000000", Flags: []string{}}},
		{"FX spread only (88.2 vs 90)", "100", "8820",
			Result{SenderTotal: "100.00000000", RecipientAmount: "8820.00000000", EffectiveRate: "88.20000000", BenchmarkRecipient: "9000.00000000", ImpliedCostPct: "2.0000", ImpliedCost: "2.00000000", Flags: []string{}}},
		{"negative cost is kept", "100", "9090",
			Result{SenderTotal: "100.00000000", RecipientAmount: "9090.00000000", EffectiveRate: "90.90000000", BenchmarkRecipient: "9000.00000000", ImpliedCostPct: "-1.0000", ImpliedCost: "-1.00000000", Flags: []string{FlagNegativeCost}}},
		{"outlier is flagged, not clamped", "100", "7000",
			Result{SenderTotal: "100.00000000", RecipientAmount: "7000.00000000", EffectiveRate: "70.00000000", BenchmarkRecipient: "9000.00000000", ImpliedCostPct: "22.2222", ImpliedCost: "22.22222222", Flags: []string{FlagOutlier}}},
	}
	for _, c := range cases {
		t.Run(c.name, func(t *testing.T) {
			out := Compare(input(ref("90"), quote(1, str(c.b), c.r)))
			if len(out.Excluded) != 0 || len(out.Results) != 1 {
				t.Fatalf("got %+v", out)
			}
			c.want.Rank, c.want.QuoteID = 1, 1
			if !reflect.DeepEqual(out.Results[0], c.want) {
				t.Errorf("\n got %+v\nwant %+v", out.Results[0], c.want)
			}
		})
	}
}

func TestDesignExample(t *testing.T) {
	// Design §9: B = 100 USD, F = 83, R = 8100 → about 2.41 %.
	out := Compare(input(ref("83"), quote(1, str("100"), "8100")))
	got := out.Results[0]
	if got.ImpliedCostPct != "2.4096" || got.ImpliedCost != "2.40963855" || got.EffectiveRate != "81.00000000" {
		t.Errorf("got %+v", got)
	}
}

func TestExclusions(t *testing.T) {
	bad := quote(2, str("100"), "9000")
	bad.QualityStatus = "suspect"
	stale := quote(3, str("100"), "9000")
	stale.ObservedAt = now.Add(-3 * time.Hour)
	mxn := quote(4, str("100"), "9000")
	mxn.ReceiveCurrency = "MXN"

	out := Compare(input(ref("90"),
		quote(1, str("100"), "9000"),
		bad,
		stale,
		mxn,
		quote(5, nil, "9000"),
		quote(6, str("100"), "0"),
		quote(7, str("-1"), "9000"),
		quote(8, str("1/3"), "9000"),
	))
	wantEx := []Excluded{
		{2, ReasonQualityNotOK},
		{3, ReasonStale},
		{4, ReasonCurrencyMismatch},
		{5, ReasonSenderTotalUnknown},
		{6, ReasonInvalidAmount},
		{7, ReasonInvalidAmount},
		{8, ReasonInvalidAmount},
	}
	if !reflect.DeepEqual(out.Excluded, wantEx) {
		t.Errorf("excluded\n got %+v\nwant %+v", out.Excluded, wantEx)
	}
	if len(out.Results) != 1 || out.Results[0].QuoteID != 1 {
		t.Errorf("results %+v", out.Results)
	}
}

func TestIncludeStale(t *testing.T) {
	q := quote(1, str("100"), "9000")
	q.ObservedAt = now.Add(-3 * time.Hour)
	r := ref("90")
	r.ObservedAt = q.ObservedAt // inside the reference window
	in := input(r, q)
	in.IncludeStale = true
	out := Compare(in)
	if len(out.Results) != 1 || !reflect.DeepEqual(out.Results[0].Flags, []string{FlagStale}) {
		t.Errorf("got %+v", out)
	}
}

func TestReferenceProblems(t *testing.T) {
	t.Run("no reference", func(t *testing.T) {
		out := Compare(input(nil, quote(1, str("100"), "9000"), quote(2, str("100"), "8900")))
		want := []Excluded{{1, ReasonNoReference}, {2, ReasonNoReference}}
		if len(out.Results) != 0 || !reflect.DeepEqual(out.Excluded, want) {
			t.Errorf("got %+v", out)
		}
	})
	t.Run("reference outside the window", func(t *testing.T) {
		r := ref("90")
		r.ObservedAt = now.Add(-3 * time.Hour)
		out := Compare(input(r, quote(1, str("100"), "9000")))
		if len(out.Results) != 0 || !reflect.DeepEqual(out.Excluded, []Excluded{{1, ReasonReferenceOutOfRange}}) {
			t.Errorf("got %+v", out)
		}
	})
	t.Run("invalid reference rate", func(t *testing.T) {
		out := Compare(input(ref("0"), quote(1, str("100"), "9000")))
		if len(out.Results) != 0 || !reflect.DeepEqual(out.Excluded, []Excluded{{1, ReasonNoReference}}) {
			t.Errorf("got %+v", out)
		}
	})
	t.Run("fallback reference is labelled", func(t *testing.T) {
		r := ref("90")
		r.IsFallback = true
		out := Compare(input(r, quote(1, str("100"), "8820")))
		if len(out.Results) != 1 || !reflect.DeepEqual(out.Results[0].Flags, []string{FlagReferenceFallback}) {
			t.Errorf("got %+v", out)
		}
	})
}

func TestRanking(t *testing.T) {
	// Production-like case (US-IN, 100 USD, 2026-12-16 20:01 UTC):
	// Wise direct debit 100 → 9079.95; WU bank → UPI 101.99 → 9163.
	// WU gives more INR in total, but Wise gives more INR per dollar paid.
	out := Compare(input(ref("92.2665"),
		quote(4635, str("101.99"), "9163"),
		quote(4276, str("100"), "9079.95"),
		quote(10, str("200"), "18000"), // effective rate 90, same as id 11
		quote(11, str("100"), "9000"),
		quote(12, str("100"), "9000"), // full tie with id 11: lower id first
	))
	var ids []int64
	for i, r := range out.Results {
		if r.Rank != i+1 {
			t.Errorf("rank %d at position %d", r.Rank, i)
		}
		ids = append(ids, r.QuoteID)
	}
	want := []int64{4276, 10, 11, 12, 4635}
	if !reflect.DeepEqual(ids, want) {
		t.Errorf("order %v, want %v", ids, want)
	}
	if out.Results[0].EffectiveRate != "90.79950000" || out.Results[4].EffectiveRate != "89.84214139" {
		t.Errorf("effective rates %s, %s", out.Results[0].EffectiveRate, out.Results[4].EffectiveRate)
	}
}

func TestCompareIsDeterministic(t *testing.T) {
	in := input(ref("90"), quote(3, str("100"), "8900"), quote(1, str("100"), "8950"), quote(2, str("100"), "8900"))
	first := Compare(in)
	for i := 0; i < 20; i++ {
		if !reflect.DeepEqual(Compare(in), first) {
			t.Fatal("different output for the same input")
		}
	}
}

func TestParseDecimal(t *testing.T) {
	for _, s := range []string{"100", "100.00000000", "-1.5", " 7 "} {
		if _, err := ParseDecimal(s); err != nil {
			t.Errorf("%q: %v", s, err)
		}
	}
	for _, s := range []string{"", "1/3", "1e5", "abc", "NaN", "Inf"} {
		if _, err := ParseDecimal(s); err == nil {
			t.Errorf("%q: want an error", s)
		}
	}
}
