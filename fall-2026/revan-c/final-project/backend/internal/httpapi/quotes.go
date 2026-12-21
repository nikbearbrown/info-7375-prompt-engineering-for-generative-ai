package httpapi

import (
	"context"
	"errors"
	"net/http"
	"strings"
	"time"

	"github.com/revan1010/reminx/backend/internal/store"
)

// latestWindow: a quote older than this is not a "latest" quote.
const latestWindow = 7 * 24 * time.Hour

type money = *string

type feeJSON struct {
	Amount    money  `json:"amount"`
	Currency  money  `json:"currency"`
	Provider  money  `json:"provider"`
	PayIn     money  `json:"pay_in"`
	Discount  money  `json:"discount"`
	Inclusion string `json:"inclusion"`
}

type methodJSON struct {
	Code     string `json:"code"`
	Category string `json:"category"`
}

type deliveryJSON struct {
	MinMinutes *int32  `json:"min_minutes"`
	MaxMinutes *int32  `json:"max_minutes"`
	SpeedLabel *string `json:"speed_label"`
}

type sourceJSON struct {
	Endpoint      string `json:"endpoint"`
	Ref           string `json:"ref"`
	ParserVersion string `json:"parser_version"`
	RunID         string `json:"run_id"`
}

// quoteJSON is one quote in the API. Money values are decimal strings; null means unknown.
type quoteJSON struct {
	ID                int64        `json:"id"`
	Provider          string       `json:"provider"`
	ProviderName      string       `json:"provider_name"`
	Corridor          string       `json:"corridor"`
	Variant           string       `json:"variant"`
	RequestedAmount   string       `json:"requested_amount"`
	AmountBasis       string       `json:"amount_basis"`
	SendCurrency      string       `json:"send_currency"`
	ReceiveCurrency   string       `json:"receive_currency"`
	SenderTotal       money        `json:"sender_total"`
	Principal         money        `json:"principal"`
	RecipientAmount   string       `json:"recipient_amount"`
	Rate              money        `json:"rate"`
	Fee               feeJSON      `json:"fee"`
	PayIn             methodJSON   `json:"pay_in"`
	PayOut            methodJSON   `json:"pay_out"`
	PayoutService     *string      `json:"payout_service"`
	Delivery          deliveryJSON `json:"delivery"`
	QuoteType         string       `json:"quote_type"`
	QualityStatus     string       `json:"quality_status"`
	ObservedAt        time.Time    `json:"observed_at"`
	ProviderCreatedAt *time.Time   `json:"provider_created_at"`
	ExpiresAt         *time.Time   `json:"expires_at"`
	Stale             bool         `json:"stale"`
	Source            sourceJSON   `json:"source"`
}

type quotePage struct {
	CheckedAt       time.Time   `json:"checked_at"`
	StaleAfterHours float64     `json:"stale_after_hours"`
	Data            []quoteJSON `json:"data"`
	NextCursor      *string     `json:"next_cursor"`
}

func toQuoteJSON(q store.Quote, now time.Time) quoteJSON {
	return quoteJSON{
		ID: q.ID, Provider: q.ProviderSlug, ProviderName: q.ProviderName, Corridor: q.CorridorCode, Variant: q.VariantKey,
		RequestedAmount: q.RequestedAmount, AmountBasis: q.AmountBasis,
		SendCurrency: q.SendCurrency, ReceiveCurrency: q.ReceiveCurrency,
		SenderTotal: q.SenderTotal, Principal: q.Principal, RecipientAmount: q.RecipientAmount, Rate: q.Rate,
		Fee: feeJSON{
			Amount: q.FeeAmount, Currency: q.FeeCurrency, Provider: q.FeeProvider,
			PayIn: q.FeePayIn, Discount: q.FeeDiscount, Inclusion: q.FeeInclusion,
		},
		PayIn:         methodJSON{Code: q.PayInCode, Category: q.PayInCategory},
		PayOut:        methodJSON{Code: q.PayOutCode, Category: q.PayOutCategory},
		PayoutService: q.PayoutService,
		Delivery:      deliveryJSON{MinMinutes: q.DeliveryMinMinutes, MaxMinutes: q.DeliveryMaxMinutes, SpeedLabel: q.SpeedLabel},
		QuoteType:     q.QuoteType, QualityStatus: q.QualityStatus,
		ObservedAt:        q.ObservedAt.UTC(),
		ProviderCreatedAt: utcPtr(q.ProviderCreatedAt),
		ExpiresAt:         utcPtr(q.ExpiresAt),
		Stale:             now.Sub(q.ObservedAt) > staleAfter,
		Source: sourceJSON{
			Endpoint: q.SourceEndpoint, Ref: q.SourceRef, ParserVersion: q.ParserVersion, RunID: q.RunID,
		},
	}
}

// quotes serves GET /v1/quotes: the latest quote per provider, amount and variant in one corridor.
func (a *api) quotes(w http.ResponseWriter, r *http.Request) {
	q := newQuery(r.URL.RawQuery, "corridor", "amount", "basis", "provider", "pay_in", "pay_out", "limit", "cursor")
	now := a.now().UTC()
	f := store.LatestFilter{
		Corridor: q.match("corridor", true, reCorridor, strings.ToUpper, "use a code like US-IN"),
		Amount:   q.match("amount", false, reAmount, nil, "use a positive decimal like 100 or 100.50"),
		Basis:    q.oneOf("basis", "sender_total", "send_principal"),
		Provider: q.match("provider", false, reSlug, strings.ToLower, "use a provider slug like wise"),
		PayIn:    q.match("pay_in", false, reCode, strings.ToUpper, "use a method code like BANK_TRANSFER"),
		PayOut:   q.match("pay_out", false, reCode, strings.ToUpper, "use a method code like BANK_TRANSFER"),
		Since:    now.Add(-latestWindow),
		Limit:    q.limit(),
	}
	var cur store.QuoteCursor
	if q.cursor(&cur) {
		if !reSlug.MatchString(cur.Provider) || !reAmount.MatchString(cur.Amount) || cur.Variant == "" || len(cur.Variant) > 200 {
			q.fail(badParam("parameter \"cursor\" is not valid"))
		}
		f.After = &cur
	}
	if f.Amount != "" && strings.Trim(f.Amount, "0.") == "" {
		q.fail(badParam("parameter \"amount\" must be greater than 0"))
	}
	if q.err != nil {
		writeError(w, r, http.StatusBadRequest, "invalid_parameter", q.err.Error())
		return
	}

	pageSize := f.Limit
	f.Limit = pageSize + 1 // one more row tells if there is a next page

	ctx, cancel := context.WithTimeout(r.Context(), queryTimeout)
	defer cancel()
	rows, err := a.db.LatestQuotes(ctx, f)
	if errors.Is(err, store.ErrUnknownCorridor) {
		writeError(w, r, http.StatusNotFound, "unknown_corridor", "corridor not found; see /v1/corridors")
		return
	}
	if err != nil {
		a.dbError(w, r, err)
		return
	}

	page := quotePage{CheckedAt: now, StaleAfterHours: staleAfter.Hours(), Data: []quoteJSON{}}
	if len(rows) > pageSize {
		rows = rows[:pageSize]
		last := rows[len(rows)-1]
		next := encodeCursor(store.QuoteCursor{Provider: last.ProviderSlug, Amount: last.RequestedAmount, Variant: last.VariantKey})
		page.NextCursor = &next
	}
	for _, row := range rows {
		page.Data = append(page.Data, toQuoteJSON(row, now))
	}
	writeJSON(w, http.StatusOK, page)
}
