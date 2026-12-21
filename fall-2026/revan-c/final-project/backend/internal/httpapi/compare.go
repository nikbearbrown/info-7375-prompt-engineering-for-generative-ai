package httpapi

import (
	"context"
	"encoding/json"
	"errors"
	"io"
	"mime"
	"net/http"
	"regexp"
	"strings"
	"time"

	"github.com/revan1010/reminx/backend/internal/engine"
	"github.com/revan1010/reminx/backend/internal/store"
)

const (
	// refWindow: the reference rate must be at most this far from the quote time.
	refWindow = 2 * time.Hour
	// maxCompareBody is the largest request body for POST /v1/compare.
	maxCompareBody = 4 << 10
	// maxCandidates: more candidate quotes than this is refused (ask for filters).
	maxCandidates = 500
	// maxCategories: the most pay_in or pay_out categories in one request.
	maxCategories = 10
)

var reCategory = regexp.MustCompile(`^[a-z_]{1,40}$`)

var compareNotes = []string{
	"Results are ranked by effective_rate: the recipient amount for each unit the sender pays.",
	"implied_cost is a benchmark estimate against the reference rate. It is not the fee that the provider shows.",
	"Quotes are indicative. They are not guaranteed prices.",
}

type compareRequest struct {
	Corridor      string   `json:"corridor"`
	Amount        string   `json:"amount"`
	Provider      string   `json:"provider"`
	PayIn         []string `json:"pay_in"`
	PayOut        []string `json:"pay_out"`
	IncludeStale  bool     `json:"include_stale"`
	IncludeRoutes bool     `json:"include_routes"`
	IncludeBanks  bool     `json:"include_banks"`
}

type referenceJSON struct {
	ID                int64      `json:"id"`
	Source            string     `json:"source"`
	Base              string     `json:"base"`
	Quote             string     `json:"quote"`
	Rate              string     `json:"rate"`
	IsFallback        bool       `json:"is_fallback"`
	ProviderTimestamp *time.Time `json:"provider_timestamp"`
	ObservedAt        time.Time  `json:"observed_at"`
	RunID             string     `json:"run_id"`
}

type compareResultJSON struct {
	Rank               int       `json:"rank"`
	QuoteID            int64     `json:"quote_id"`
	EffectiveRate      string    `json:"effective_rate"`
	BenchmarkRecipient string    `json:"benchmark_recipient"`
	ImpliedCostPct     string    `json:"implied_cost_pct"`
	ImpliedCost        string    `json:"implied_cost"`
	Flags              []string  `json:"flags"`
	Quote              quoteJSON `json:"quote"`
}

type excludedJSON struct {
	QuoteID  int64  `json:"quote_id"`
	Provider string `json:"provider"`
	Variant  string `json:"variant"`
	Reason   string `json:"reason"`
}

type compareResponse struct {
	CheckedAt            time.Time           `json:"checked_at"`
	Corridor             string              `json:"corridor"`
	Amount               string              `json:"amount"`
	StaleAfterHours      float64             `json:"stale_after_hours"`
	ReferenceWindowHours float64             `json:"reference_window_hours"`
	Reference            *referenceJSON      `json:"reference"`
	Results              []compareResultJSON `json:"results"`
	Excluded             []excludedJSON      `json:"excluded"`
	Notes                []string            `json:"notes"`
	Routes               *routesJSON         `json:"routes,omitempty"` // only with include_routes
	Banks                *banksJSON          `json:"banks,omitempty"`  // only with include_banks
}

// compare serves POST /v1/compare: ranked, comparable quotes for one corridor and amount.
func (a *api) compare(w http.ResponseWriter, r *http.Request) {
	req, status, code, msg := readCompareRequest(w, r)
	if status != 0 {
		writeError(w, r, status, code, msg)
		return
	}
	now := a.now().UTC()

	ctx, cancel := context.WithTimeout(r.Context(), queryTimeout)
	defer cancel()
	rows, err := a.db.CompareQuotes(ctx, store.CompareFilter{
		Corridor:         req.Corridor,
		Amount:           req.Amount,
		Provider:         req.Provider,
		PayInCategories:  req.PayIn,
		PayOutCategories: req.PayOut,
		Since:            now.Add(-latestWindow),
		Limit:            maxCandidates + 1,
	})
	if errors.Is(err, store.ErrUnknownCorridor) {
		writeError(w, r, http.StatusNotFound, "unknown_corridor", "corridor not found; see /v1/corridors")
		return
	}
	if err != nil {
		a.dbError(w, r, err)
		return
	}
	if len(rows) > maxCandidates {
		writeError(w, r, http.StatusUnprocessableEntity, "too_many_quotes", "too many quotes to compare; add a provider, pay_in or pay_out filter")
		return
	}

	resp := compareResponse{
		CheckedAt: now, Corridor: req.Corridor, Amount: req.Amount,
		StaleAfterHours: staleAfter.Hours(), ReferenceWindowHours: refWindow.Hours(),
		Results: []compareResultJSON{}, Excluded: []excludedJSON{}, Notes: compareNotes,
	}

	// Routes and banks need the corridor currencies even when there is no quote.
	var routeData *store.RouteData
	var bankData *store.BankData
	var base, quote string
	if req.IncludeRoutes {
		routeData, err = a.db.RouteData(ctx, req.Corridor, now.Add(-latestWindow))
		if err != nil {
			a.dbError(w, r, err)
			return
		}
		base, quote = routeData.SourceCurrency, routeData.DestinationCurrency
	}
	if req.IncludeBanks {
		bankData, err = a.db.BankData(ctx, req.Corridor)
		if err != nil {
			a.dbError(w, r, err)
			return
		}
		base, quote = bankData.SourceCurrency, bankData.DestinationCurrency
	}
	if base == "" && len(rows) > 0 {
		// All quotes of one corridor have the same currencies.
		base, quote = rows[0].SendCurrency, rows[0].ReceiveCurrency
	}
	if base == "" {
		writeJSON(w, http.StatusOK, resp)
		return
	}

	ref, err := a.db.LatestReference(ctx, base, quote, refWindow)
	if err != nil {
		a.dbError(w, r, err)
		return
	}

	in := engine.Input{Now: now, StaleAfter: staleAfter, RefWindow: refWindow, IncludeStale: req.IncludeStale}
	byID := make(map[int64]store.Quote, len(rows))
	for _, q := range rows {
		byID[q.ID] = q
		in.Quotes = append(in.Quotes, engine.Quote{
			ID: q.ID, Provider: q.ProviderSlug, SendCurrency: q.SendCurrency, ReceiveCurrency: q.ReceiveCurrency,
			SenderTotal: q.SenderTotal, RecipientAmount: q.RecipientAmount, QualityStatus: q.QualityStatus, ObservedAt: q.ObservedAt,
		})
	}
	if ref != nil {
		in.Reference = &engine.Reference{
			ID: ref.ID, Source: ref.Source, Base: ref.Base, Quote: ref.Quote, Rate: ref.Rate,
			ObservedAt: ref.ObservedAt, IsFallback: ref.IsFallback,
		}
		resp.Reference = &referenceJSON{
			ID: ref.ID, Source: ref.Source, Base: ref.Base, Quote: ref.Quote, Rate: ref.Rate, IsFallback: ref.IsFallback,
			ProviderTimestamp: utcPtr(ref.ProviderTimestamp), ObservedAt: ref.ObservedAt.UTC(), RunID: ref.RunID,
		}
	}

	out := engine.Compare(in)
	for _, res := range out.Results {
		resp.Results = append(resp.Results, compareResultJSON{
			Rank: res.Rank, QuoteID: res.QuoteID,
			EffectiveRate: res.EffectiveRate, BenchmarkRecipient: res.BenchmarkRecipient,
			ImpliedCostPct: res.ImpliedCostPct, ImpliedCost: res.ImpliedCost,
			Flags: res.Flags, Quote: toQuoteJSON(byID[res.QuoteID], now),
		})
	}
	for _, ex := range out.Excluded {
		q := byID[ex.QuoteID]
		resp.Excluded = append(resp.Excluded, excludedJSON{QuoteID: ex.QuoteID, Provider: q.ProviderSlug, Variant: q.VariantKey, Reason: ex.Reason})
	}

	if routeData != nil {
		var brl *store.FXRate
		if strings.EqualFold(quote, "BRL") {
			brl = ref
		} else if brl, err = a.db.LatestReference(ctx, "USD", "BRL", refWindow); err != nil {
			a.dbError(w, r, err)
			return
		}
		resp.Routes = buildRoutes(req, now, routeData, in.Reference, brl, out.Results)
	}
	if bankData != nil {
		resp.Banks = buildBanks(req, now, bankData, in.Reference, out.Results)
	}
	writeJSON(w, http.StatusOK, resp)
}

// readCompareRequest reads and checks the JSON body. On a client error it
// returns the HTTP status, error code and a safe message (status 0 = ok).
func readCompareRequest(w http.ResponseWriter, r *http.Request) (compareRequest, int, string, string) {
	var req compareRequest
	if r.URL.RawQuery != "" {
		return req, http.StatusBadRequest, "invalid_parameter", "this endpoint takes no query parameters; send a JSON body"
	}
	mt, _, err := mime.ParseMediaType(r.Header.Get("Content-Type"))
	if err != nil || mt != "application/json" {
		return req, http.StatusUnsupportedMediaType, "unsupported_media_type", "send the body as application/json"
	}

	dec := json.NewDecoder(http.MaxBytesReader(w, r.Body, maxCompareBody))
	dec.DisallowUnknownFields()
	if err := dec.Decode(&req); err != nil {
		var tooBig *http.MaxBytesError
		if errors.As(err, &tooBig) {
			return req, http.StatusRequestEntityTooLarge, "body_too_large", "the request body is too large"
		}
		return req, http.StatusBadRequest, "invalid_body", "the body is not a valid compare request (check field names and types)"
	}
	if _, err := dec.Token(); !errors.Is(err, io.EOF) {
		return req, http.StatusBadRequest, "invalid_body", "the body must hold exactly one JSON object"
	}

	bad := func(msg string) (compareRequest, int, string, string) {
		return req, http.StatusBadRequest, "invalid_body", msg
	}
	req.Corridor = strings.ToUpper(strings.TrimSpace(req.Corridor))
	req.Amount = strings.TrimSpace(req.Amount)
	req.Provider = strings.ToLower(strings.TrimSpace(req.Provider))
	switch {
	case req.Corridor == "":
		return bad(`field "corridor" is required`)
	case !reCorridor.MatchString(req.Corridor):
		return bad(`field "corridor" is not valid: use a code like US-IN`)
	case req.Amount == "":
		return bad(`field "amount" is required (a decimal string like "100")`)
	case !reAmount.MatchString(req.Amount):
		return bad(`field "amount" is not valid: use a positive decimal string like "100" or "100.50"`)
	case strings.Trim(req.Amount, "0.") == "":
		return bad(`field "amount" must be greater than 0`)
	case req.Provider != "" && !reSlug.MatchString(req.Provider):
		return bad(`field "provider" is not valid: use a provider slug like wise`)
	}
	for _, f := range []struct {
		name string
		list *[]string
	}{{"pay_in", &req.PayIn}, {"pay_out", &req.PayOut}} {
		if len(*f.list) > maxCategories {
			return bad(`field "` + f.name + `" has too many categories`)
		}
		for i, c := range *f.list {
			c = strings.ToLower(strings.TrimSpace(c))
			if !reCategory.MatchString(c) {
				return bad(`field "` + f.name + `" has a category that is not valid: use names like bank_account`)
			}
			(*f.list)[i] = c
		}
	}
	return req, 0, "", ""
}
